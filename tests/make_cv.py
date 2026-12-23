"""Génère des CV fictifs en PDF pour les tests et la démonstration."""
import io

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

CV = ["Salma Idrissi", "Étudiante en intelligence artificielle", "salma.idrissi@example.com  +212 600 000 000", "",
      "FORMATION", "2025 - 2027 DUT Informatique décisionnelle, École Supérieure de Technologie",
      "2025 Baccalauréat Sciences Mathématiques", "",
      "EXPÉRIENCE PROFESSIONNELLE", "2026 Stage d'observation, service informatique, Tétouan",
      "• Automatisé un rapport hebdomadaire avec Python et Excel", "• Assisté 25 utilisateurs au quotidien", "",
      "PROJETS ACADÉMIQUES", "2026 Analyse de ventes",
      "• Analysé 12000 lignes avec Pandas et SQL, visualisation sous Power BI",
      "2025 Site de gestion de bibliothèque", "• Développé une application en HTML, CSS et JavaScript", "",
      "COMPÉTENCES", "Python, SQL, Pandas, Machine Learning, Git, HTML, CSS, JavaScript, Power BI, Excel",
      "Travail en équipe, autonomie, communication", "",
      "LANGUES", "Arabe : maternelle, Français : C1, Anglais : B2"]


def cv_pdf(lines=CV) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for line in lines:
        c.setFont("Helvetica-Bold" if line.isupper() else "Helvetica", 11)
        c.drawString(60, y, line)
        y -= 20
    c.save()
    return buf.getvalue()


def two_columns() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    c.setFont("Helvetica", 10)
    left = ["Yassine Alami", "yassine@example.com", "COMPÉTENCES", "Python", "Java", "Docker", "LANGUES", "Français : C1", "Anglais : B2"]
    right = ["FORMATION", "2025 Licence informatique, Université fictive", "PROJETS", "2025 Application de suivi en Java et Spring Boot",
             "2026 Détection de spam avec scikit-learn", "EXPÉRIENCE", "2026 Stage développeur, société fictive"]
    for x, col in ((40, left), (260, right)):
        for i, line in enumerate(col):
            c.drawString(x, 780 - 22 * i, line)
    c.save()
    return buf.getvalue()


if __name__ == "__main__":
    from pathlib import Path

    out = Path(__file__).resolve().parent.parent / "docs" / "cv_demo.pdf"
    out.write_bytes(cv_pdf())
    print(out)
