"""Référentiel de compétences et extraction par dictionnaire (français et anglais).

Cette étape est une recherche par motifs, pas du Deep Learning.
Format : nom affiché | catégorie | alias séparés par des virgules | compétences voisines
Un alias préfixé par « = » est sensible à la casse (R, C, Go...).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from preprocessing.text import normalize

_TABLE = """
Python|Programmation|python|R,Java
Java|Programmation|java|C#,Kotlin
JavaScript|Programmation|javascript,java script,=JS|TypeScript
TypeScript|Programmation|typescript|JavaScript
C|Programmation|=C programming,=C language,langage c,=C/C++,embedded c|C++
C++|Programmation|c++,cpp|C,C#
C#|Programmation|c#,c sharp|Java,C++
PHP|Programmation|php|Laravel
Go|Programmation|golang|Java
Ruby|Programmation|ruby,ruby on rails|Python
Kotlin|Programmation|kotlin|Java
Swift|Programmation|swift,swiftui|Kotlin
R|Programmation|=R programming,=R Studio,rstudio,=R,langage r|Python
MATLAB|Programmation|matlab,simulink|Python
VBA|Programmation|vba|Excel
Bash|Programmation|bash,shell scripting,shell script|Linux
HTML|Web|html,html5|CSS
CSS|Web|css,css3,sass|HTML,Tailwind CSS
Tailwind CSS|Web|tailwind|CSS,Bootstrap
Bootstrap|Web|bootstrap|CSS
React|Web|react,react.js,reactjs|JavaScript,Angular,Vue.js
Angular|Web|angular,angularjs|TypeScript,React
Vue.js|Web|vue.js,vuejs|JavaScript,React
Node.js|Web|node.js,nodejs,node js,express.js|JavaScript
Django|Web|django|Python,Flask
Flask|Web|flask|Python,Django
Spring Boot|Web|spring boot,spring framework|Java
Laravel|Web|laravel,symfony|PHP
.NET|Web|.net,asp.net,dotnet|C#
API REST|Web|rest api,rest apis,restful,api rest,apis rest,web services|Node.js
WordPress|Web|wordpress|HTML
Développement mobile|Web|android,ios development,mobile development,flutter,react native,developpement mobile|Kotlin,Swift
SQL|Données|sql,mysql,postgresql,postgres,t-sql,pl/sql,sql server,oracle database|MongoDB
MongoDB|Données|mongodb,nosql|SQL
Excel|Données|=Excel,ms excel,microsoft excel,tableur,spreadsheets|Google Sheets
Google Sheets|Données|google sheets|Excel
Power BI|Données|power bi,powerbi|Tableau,Excel
Tableau|Données|=Tableau|Power BI
Pandas|Données|pandas,numpy|Python
Analyse de données|Données|data analysis,data analytics,analyse de donnees,analyze data,analyzing data|Excel,SQL
Visualisation de données|Données|data visualization,data visualisation,visualisation de donnees,dashboards,tableaux de bord|Power BI,Tableau
Statistiques|Données|statistics,statistical analysis,statistiques,statistical|Analyse de données
ETL|Données|=ETL,data pipelines,data pipeline,data warehouse,data engineering|SQL
Big Data|Données|big data,spark,pyspark,hadoop,databricks,snowflake|SQL,ETL
SAS|Données|=SAS|R
SPSS|Données|spss,stata|R,Statistiques
Machine Learning|IA|machine learning,apprentissage automatique,scikit-learn,sklearn|Python,Statistiques
Deep Learning|IA|deep learning,neural networks,apprentissage profond|Machine Learning
PyTorch|IA|pytorch|TensorFlow,Deep Learning
TensorFlow|IA|tensorflow,keras|PyTorch,Deep Learning
NLP|IA|nlp,natural language processing,traitement du langage naturel,traitement automatique des langues|Machine Learning
Computer Vision|IA|computer vision,vision par ordinateur,opencv,image processing|Deep Learning
IA générative|IA|generative ai,llm,llms,large language models,ia generative,prompt engineering|NLP
Git|Outils & Cloud|git,github,gitlab,version control|
Docker|Outils & Cloud|docker,containerization|Kubernetes
Kubernetes|Outils & Cloud|kubernetes,k8s|Docker
AWS|Outils & Cloud|aws,amazon web services|Azure,Google Cloud
Azure|Outils & Cloud|azure|AWS,Google Cloud
Google Cloud|Outils & Cloud|google cloud,gcp|AWS,Azure
CI/CD|Outils & Cloud|ci/cd,jenkins,continuous integration,devops,terraform|Docker,Git
Linux|Outils & Cloud|linux,unix,ubuntu|Bash
Tests logiciels|Outils & Cloud|software testing,test automation,selenium,unit testing,unit tests,quality assurance testing,tests unitaires,junit|
Agile / Scrum|Outils & Cloud|agile,scrum,kanban|Gestion de projet
Jira|Outils & Cloud|jira,confluence|Agile / Scrum
Réseaux|Réseaux & Sécurité|networking protocols,tcp/ip,cisco,ccna,computer networks,reseaux informatiques,network administration,lan/wan,routing and switching|Linux
Cybersécurité|Réseaux & Sécurité|cybersecurity,cyber security,information security,cybersecurite,network security,penetration testing,siem|Réseaux
Support informatique|Réseaux & Sécurité|help desk,helpdesk,technical support,it support,support informatique,active directory|Réseaux
Figma|Design|figma,adobe xd,sketch app|UX/UI
UX/UI|Design|ux/ui,ui/ux,=UX,=UI,user experience,user interface,wireframes,wireframing,prototyping,experience utilisateur|Figma
Photoshop|Design|photoshop|Illustrator
Illustrator|Design|adobe illustrator,=Illustrator|Photoshop
InDesign|Design|indesign|Illustrator
Suite Adobe|Design|adobe creative suite,adobe creative cloud,creative cloud,creative suite,suite adobe|Photoshop,Illustrator
Montage vidéo|Design|video editing,premiere pro,after effects,final cut,montage video|Suite Adobe
Canva|Design|canva|Photoshop
Graphisme|Design|graphic design,design graphique,graphisme|Illustrator,Photoshop
AutoCAD|Ingénierie|autocad,auto cad|SolidWorks
SolidWorks|Ingénierie|solidworks,solid works,catia,creo|AutoCAD
CAO 3D|Ingénierie|3d modeling,3d modelling,=CAD,=CAO|SolidWorks,AutoCAD
Revit|Ingénierie|revit,=BIM|AutoCAD
Automatisme|Ingénierie|=PLC,=PLCs,=SCADA,robotics,automatisme,labview|C
Électronique|Ingénierie|circuit design,=PCB,electronics,electronique,oscilloscope|Automatisme
Lean / Six Sigma|Ingénierie|six sigma,lean manufacturing,5s,continuous improvement,amelioration continue|Gestion de projet
Contrôle qualité|Ingénierie|quality control,controle qualite,iso 9001|Lean / Six Sigma
Réseaux sociaux|Marketing|social media,reseaux sociaux,instagram,tiktok,community management|Création de contenu
SEO|Marketing|=SEO,search engine optimization,referencement naturel|Google Analytics
Google Analytics|Marketing|google analytics|SEO
Création de contenu|Marketing|content creation,creating content,create content,creation de contenu,blog posts|Rédaction
Marketing digital|Marketing|digital marketing,marketing digital,google ads,paid media,email marketing,mailchimp|SEO,Réseaux sociaux
Étude de marché|Marketing|market research,etude de marche,etudes de marche,competitive analysis|Analyse de données
Rédaction|Marketing|copywriting,redaction web,journalism,copy editing,redactionnel|Création de contenu
Relations publiques|Marketing|public relations,press releases,relations publiques,media relations|Rédaction
Événementiel|Marketing|event planning,event management,evenementiel,event coordination|
CRM|Commerce|=CRM,salesforce,hubspot|Vente
Vente|Commerce|sales experience,cold calling,lead generation,prospecting,techniques de vente,prospection|CRM,Négociation
Négociation|Commerce|negotiation,negotiating,negociation|Vente
Relation client|Commerce|customer service,customer relations,relation client,service client,client relations|Communication
Comptabilité|Finance|accounting,comptabilite,bookkeeping,general ledger,=GAAP,accounts payable|Excel
Analyse financière|Finance|financial analysis,analyse financiere,financial statements|Excel,Comptabilité
Modélisation financière|Finance|financial modeling,financial modelling,modelisation financiere,valuation|Analyse financière,Excel
Audit|Finance|=audit,auditing,internal audit,audits|Comptabilité
Fiscalité|Finance|tax returns,tax preparation,taxation,fiscalite|Comptabilité
Budget|Finance|budgeting,forecasting,budgets,budgetisation|Analyse financière
QuickBooks|Finance|quickbooks,=Sage|Comptabilité
SAP|Finance|=SAP,=ERP,oracle erp,netsuite|Excel
Recrutement|RH & Droit|recruiting,recruitment,talent acquisition,recrutement,sourcing candidates|
Gestion RH|RH & Droit|human resources,ressources humaines,onboarding,employee relations,=HRIS|Recrutement
Recherche juridique|RH & Droit|legal research,legal writing,westlaw,recherche juridique|Rédaction
Conformité|RH & Droit|regulatory compliance,compliance,conformite|Recherche juridique
Logistique|Opérations|logistics,supply chain,logistique,inventory management,gestion des stocks|SAP
Achats|Opérations|procurement,purchasing,achats|Négociation,Logistique
Gestion de projet|Opérations|project management,gestion de projet,gestion de projets,project coordination,ms project|Agile / Scrum
Recherche en laboratoire|Sciences & Santé|laboratory,lab techniques,laboratoire,pcr,cell culture|Statistiques
Soins aux patients|Sciences & Santé|patient care,soins aux patients,clinical experience|
Microsoft Office|Bureautique|microsoft office,ms office,office suite,microsoft 365,office 365,bureautique,pack office|Excel
PowerPoint|Bureautique|powerpoint,power point,google slides|Microsoft Office
Word|Bureautique|microsoft word,ms word,=Word|Microsoft Office
Communication|Savoir-être|communication skills,written and verbal,verbal and written,communication,interpersonal skills|
Travail en équipe|Savoir-être|teamwork,team player,collaborative,travail en equipe,esprit d'equipe,collaboration|
Organisation|Savoir-être|organizational skills,organization skills,organized,time management,attention to detail,organisation,gestion du temps,rigueur|
Autonomie|Savoir-être|self-starter,self-motivated,work independently,autonomie,autonome|
Résolution de problèmes|Savoir-être|problem solving,problem-solving,critical thinking,resolution de problemes,analytical skills,esprit d'analyse|
Leadership|Savoir-être|leadership|
Créativité|Savoir-être|creativity,creative thinking,creativite,creatif|
Adaptabilité|Savoir-être|adaptability,flexible,adaptabilite,fast-paced|
Curiosité|Savoir-être|eager to learn,willingness to learn,curious,curiosite,curieux|
"""

SOFT = "Savoir-être"


@dataclass(frozen=True)
class Skill:
    name: str
    category: str
    aliases: tuple[str, ...]
    related: tuple[str, ...]

    @property
    def is_soft(self) -> bool:
        return self.category == SOFT


def _parse() -> dict[str, Skill]:
    skills = {}
    for line in _TABLE.strip().splitlines():
        name, cat, aliases, related = line.split("|")
        skills[name] = Skill(name, cat, tuple(a for a in aliases.split(",") if a),
                             tuple(r for r in related.split(",") if r))
    return skills


SKILLS: dict[str, Skill] = _parse()
ALL_NAMES = list(SKILLS)
CATEGORIES = list(dict.fromkeys(s.category for s in SKILLS.values()))


def _wrap(alias: str) -> str:
    # Limites compatibles avec « c++ », « .net » et « node.js »
    return r"(?<![\w+#.])" + re.escape(alias) + r"(?![\w+#])"


@lru_cache(maxsize=1)
def _patterns():
    insensitive: dict[str, str] = {}
    sensitive: dict[str, str] = {}
    for s in SKILLS.values():
        for a in s.aliases:
            if a.startswith("="):
                sensitive[a[1:]] = s.name
            else:
                insensitive[normalize(a)] = s.name

    def compile_(table):
        # Les alias longs d'abord : « react native » avant « react »
        return re.compile("|".join(_wrap(a) for a in sorted(table, key=len, reverse=True)))

    return compile_(insensitive), insensitive, compile_(sensitive), sensitive


def count_skills(text: str) -> dict[str, int]:
    """Nombre de mentions de chaque compétence dans un texte."""
    if not text:
        return {}
    pi, ti, ps, ts = _patterns()
    counts: dict[str, int] = {}
    for m in pi.finditer(normalize(text)):
        name = ti[m.group(0)]
        counts[name] = counts.get(name, 0) + 1
    for m in ps.finditer(text):
        word = m.group(0)
        # « R&D » et « R. Dupont » ne désignent pas le langage R
        if word == "R" and re.match(r"\s*[&.'’]", text[m.end(): m.end() + 2]):
            continue
        name = ts[word]
        counts[name] = counts.get(name, 0) + 1
    return counts


def extract_skills(text: str) -> list[str]:
    counts = count_skills(text)
    return sorted(counts, key=lambda s: (-counts[s], ALL_NAMES.index(s)))


def canonical(name: str) -> str | None:
    """Nom officiel d'une compétence saisie librement."""
    for s in SKILLS:
        if normalize(s) == normalize(name.strip()):
            return s
    found = extract_skills(name)
    return found[0] if found else None
