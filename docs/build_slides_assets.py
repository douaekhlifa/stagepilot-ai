"""Produit les images de la présentation : fonds, carte sémantique de la couverture, icônes, captures recadrées, QR code.

Usage : python docs/build_slides_assets.py <dossier lucide-static/icons>
Dépendances de fabrication seulement : playwright (Chrome) et qrcode.
"""
import json
import sys
from pathlib import Path

import numpy as np
import qrcode
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs/images/slides"
QUERY = "stage en analyse de données"
ICONS = ("database scan-text brain-circuit tags waypoints target message-square-text list-checks shield building-2 "
         "graduation-cap scale messages-square languages text-search eye-off split map-pin briefcase trending-up "
         "file-text sparkles clipboard-check triangle-alert heart sliders-horizontal book-open gauge layers "
         "globe binary user-round-search search rocket circle-check arrow-right hash users").split()
BASE = """radial-gradient(900px 620px at 92% -8%, rgba(96,72,255,.34), transparent 70%),
radial-gradient(800px 560px at -6% 108%, rgba(46,96,255,.22), transparent 70%),
linear-gradient(135deg,#070B26 0%,#0B1036 55%,#0C0F3A 100%)"""
COVER = """radial-gradient(900px 760px at 74% 46%, rgba(112,70,255,.42), transparent 72%),
radial-gradient(760px 520px at 100% 100%, rgba(40,110,255,.34), transparent 70%),
radial-gradient(620px 460px at 0% 0%, rgba(60,70,220,.22), transparent 70%),
linear-gradient(120deg,#060922 0%,#0A0F33 60%,#100F42 100%)"""


def semantic_map() -> dict:
    """Projection t-SNE des vraies offres du catalogue et d'une question, encodées par E5."""
    from sklearn.manifold import TSNE

    from recommendation.embeddings import encode
    from recommendation.engine import _cosine, catalog, vectors
    df, cos = catalog(), _cosine(QUERY)
    points = TSNE(metric="cosine", perplexity=35, init="pca", random_state=42).fit_transform(
        np.vstack([vectors(), encode([QUERY])[0]]))
    names = sorted(df.domain.unique())
    return {"p": points.tolist(), "d": [names.index(x) for x in df.domain], "top": np.argsort(-cos)[:10].tolist(),
            "t": df.title.tolist(), "q": QUERY}


PAGE = """<body style="margin:0;width:1920px;height:1080px;overflow:hidden;background:%s"><canvas id=c width=1920 height=1080></canvas><script>{
const M=%s,g=document.getElementById('c').getContext('2d');
if(M){const C=['#6D7DFF','#9B7BFF','#4F8BFF','#8468FF','#7A5CFF','#8FB0FF','#9A78FF','#5E6BFF','#A58BFF','#7F9BFF','#A06BFF','#6FA0FF'];
const X=p=>1395+p[0]*-10.2,Y=p=>520+p[1]*8.9;g.globalCompositeOperation='lighter';
const P=M.p.map(p=>[X(p),Y(p)]),n=M.d.length;g.lineWidth=.8;
for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){const d=Math.hypot(P[i][0]-P[j][0],P[i][1]-P[j][1]);if(d<21){g.strokeStyle=`rgba(140,130,255,${.26*(1-d/21)+.03})`;g.beginPath();g.moveTo(...P[i]);g.lineTo(...P[j]);g.stroke()}}
for(let i=0;i<n;i++){const [x,y]=P[i],r=2+((i*7919)%%10)/6;g.fillStyle=C[M.d[i]]+'30';g.beginPath();g.arc(x,y,r*2.8,0,7);g.fill();g.fillStyle=C[M.d[i]]+'C8';g.beginPath();g.arc(x,y,r,0,7);g.fill()}
const q=P[n];
for(const i of M.top){const [x,y]=P[i];const l=g.createLinearGradient(q[0],q[1],x,y);l.addColorStop(0,'rgba(255,255,255,.95)');l.addColorStop(1,'rgba(170,140,255,.75)');g.strokeStyle=l;g.lineWidth=2;g.beginPath();g.moveTo(...q);g.quadraticCurveTo((q[0]+x)/2,(q[1]+y)/2-26,x,y);g.stroke();
for(const [r,a] of [[20,'18'],[12,'40'],[5.5,'FF']]){g.fillStyle='#CFC2FF'+a;g.beginPath();g.arc(x,y,r,0,7);g.fill()}}
for(const [r,a] of [[70,.06],[46,.10],[26,.22],[11,1]]){g.fillStyle=`rgba(255,255,255,${a})`;g.beginPath();g.arc(...q,r,0,7);g.fill()}
document.title=JSON.stringify([q,...M.top.map(i=>[...P[i],M.t[i]])])}
}</script></body>"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        for name, css, data in (("fond", BASE, None), ("couverture", COVER, semantic_map())):
            page.set_content(PAGE % (css.replace("\n", " "), json.dumps(data)))
            page.wait_for_timeout(500)
            page.screenshot(path="/tmp/fond.png")
            print(name, page.title())
            a = np.asarray(Image.open("/tmp/fond.png").convert("RGB"))
            grain = np.random.default_rng(42).integers(-1, 2, a.shape[:2] + (1,), dtype=np.int16)  # évite les paliers des dégradés
            Image.fromarray(np.clip(a + grain, 0, 255).astype(np.uint8)).save(OUT / f"{name}.jpg", quality=92)
        small = browser.new_page(viewport={"width": 192, "height": 192})
        for icon in ICONS:
            svg = (Path(sys.argv[1]) / f"{icon}.svg").read_text()
            for suffix, color in (("", "#FFFFFF"), ("_v", "#A78BFA")):
                small.set_content(f"<style>body{{margin:0;background:transparent;color:{color}}}svg{{width:192px;height:192px;"
                                  f"stroke-width:1.75}}</style>{svg}")
                small.screenshot(path=OUT / f"i_{icon}{suffix}.png", omit_background=True)
        browser.close()
    src = ROOT / "docs/images"
    Image.open(src / "slide_analyse.png").crop((60, 250, 1590, 1046)).save(OUT / "demo_compatibilite.png")
    Image.open(src / "slide_assistant.png").crop((100, 120, 1550, 696)).save(OUT / "demo_assistant.png")
    qr = qrcode.QRCode(border=2, box_size=16)
    qr.add_data("https://douaekhlifa-stagepilot-ai-appmain-e7gm20.streamlit.app")
    qr.make_image(fill_color="#0B1036", back_color="white").save(OUT / "qr_application.png")


if __name__ == "__main__":
    main()
