"""Identité visuelle : jetons, feuille de style et réglages Plotly."""
from __future__ import annotations

import streamlit as st

NAVY, VIOLET, LAVENDER, PAPER, WHITE = "#101828", "#7557F6", "#EEEAFE", "#F8F8FC", "#FFFFFF"
MUTED, LINE, TEAL, AMBER, RED = "#5B6478", "#E4E4EE", "#0E9F8E", "#B45309", "#B42318"

CSS = """
<style>
:root{--navy:#101828;--violet:#7557F6;--violet-ink:#5638D8;--lav:#EEEAFE;--paper:#F8F8FC;--muted:#5B6478;--line:#E4E4EE;
--teal:#0B7A6D;--amber:#B45309;--red:#B42318;--display:"Bricolage Grotesque","Instrument Sans",sans-serif}
.block-container{max-width:1180px;padding-top:2.6rem;padding-bottom:4rem}
h1,h2,h3{letter-spacing:-.02em;text-wrap:balance}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]{border-radius:6px}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"]{background:var(--violet)}
[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] *{color:#fff!important}
button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid var(--violet)!important;outline-offset:2px}
[class*="st-key-card-"]{background:#fff}
.stProgress [data-testid="stProgressBarTrack"]{background-color:#E3E3EE}

.sp-head{margin:0 0 1.4rem}
.sp-head h1{font:600 2.15rem/1.1 var(--display);margin:0 0 .4rem;padding:0;color:var(--navy)}
.sp-head p{margin:0;color:var(--muted);max-width:64ch;font-size:1rem;line-height:1.5}
.sp-h2{font:600 1.22rem/1.25 var(--display);color:var(--navy);margin:1.2rem 0 .15rem}
.sp-sub{color:var(--muted);font-size:.9rem;margin:0 0 .5rem;line-height:1.45;max-width:70ch}

.sp-stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));border-block:1px solid var(--line);margin:.2rem 0 1rem}
.sp-stat{padding:1rem 1.2rem 1rem 0}
.sp-stat+.sp-stat{border-left:1px solid var(--line);padding-left:1.2rem}
.sp-stat b{display:block;font:600 1.9rem/1.1 var(--display);color:var(--navy)}
.sp-stat span{color:var(--muted);font-size:.86rem;line-height:1.35;display:block;margin-top:.25rem}

.sp-offer{display:grid;grid-template-columns:minmax(0,1fr) 210px;gap:1.6rem;align-items:start}
.sp-offer h3{font:600 1.1rem/1.3 var(--display);margin:0 0 .15rem;padding:0;color:var(--navy);overflow-wrap:anywhere}
.sp-co{color:var(--navy);font-size:.93rem;font-weight:500}
.sp-meta{color:var(--muted);font-size:.86rem;margin:.3rem 0 .55rem;display:flex;flex-wrap:wrap;gap:.2rem 1rem}
.sp-desc{color:#3A4256;font-size:.9rem;line-height:1.5;margin:0 0 .6rem;max-width:72ch}
.sp-chips{display:flex;flex-wrap:wrap;gap:.35rem}
.sp-chip{font-size:.8rem;line-height:1;padding:.34rem .5rem;border-radius:4px;border:1px solid var(--line);color:#3A4256;background:#fff;white-space:nowrap}
.sp-chip.ok{background:var(--lav);border-color:var(--lav);color:#3F27AE}
.sp-chip.near{border-style:dashed;border-color:#B9ABF9;color:#3F27AE}
.sp-side{text-align:left}
.sp-big{font:600 2.2rem/1 var(--display);color:var(--navy);font-variant-numeric:tabular-nums}
.sp-big small{font-size:1.1rem;font-weight:500;margin-left:.1rem}
.sp-cap{color:var(--muted);font-size:.8rem;margin:.25rem 0 .5rem}

.sp-mini{display:flex;gap:2px;height:8px}
.sp-mini i{display:block;background:#E3DEFB;position:relative;overflow:hidden}
.sp-mini i:first-child{border-radius:4px 0 0 4px}.sp-mini i:last-child{border-radius:0 4px 4px 0}
.sp-mini i u{position:absolute;inset:0 auto 0 0;background:var(--violet)}

.sp-hero{container-type:inline-size;background:var(--navy);color:#fff;border-radius:10px;padding:2rem 2.1rem 1.8rem}
.sp-hero .top{display:flex;justify-content:space-between;gap:2rem;align-items:flex-end;flex-wrap:wrap}
.sp-hero h2{font:600 1.55rem/1.2 var(--display);margin:0;padding:0;color:#fff;max-width:26ch}
.sp-hero .co{color:#B7BDCC;font-size:.95rem;margin-top:.4rem}
.sp-hero .num{font:600 5rem/.85 var(--display);color:#fff;font-variant-numeric:tabular-nums}
.sp-hero .num small{font-size:2rem;font-weight:500;color:#B7A8FF}
.sp-hero .cap{color:#B7BDCC;font-size:.86rem;margin-top:.6rem;text-align:right}
.sp-run{display:flex;gap:3px;margin-top:2rem}
.sp-seg{min-width:0}
.sp-seg .bar{height:44px;background:#28334A;position:relative;overflow:hidden}
.sp-seg:first-child .bar{border-radius:6px 0 0 6px}.sp-seg:last-child .bar{border-radius:0 6px 6px 0}
.sp-seg .bar u{position:absolute;inset:0 auto 0 0;background:var(--violet);animation:sp-fill .7s cubic-bezier(.2,.8,.2,1) both;transform-origin:left}
.sp-seg .lab{font-size:.84rem;color:#fff;margin-top:.6rem;font-weight:500;overflow-wrap:anywhere;line-height:1.2}
.sp-seg .val{font-size:.8rem;color:#B7BDCC;font-variant-numeric:tabular-nums;margin-top:.15rem}
@keyframes sp-fill{from{transform:scaleX(0)}to{transform:scaleX(1)}}

ul.sp-list{list-style:none!important;padding:0!important;margin:.2rem 0 0!important}
ul.sp-list li{list-style:none!important;padding:.6rem 0 .6rem 1.7rem!important;border-bottom:1px solid var(--line);position:relative;font-size:.94rem;line-height:1.45;color:#283044;margin:0!important}
.sp-list li:last-child{border-bottom:0}
.sp-list li .sp-ic{position:absolute;left:0;top:.78rem}

.sp-gap{width:100%;border-collapse:collapse;font-size:.92rem}
.sp-gap th{font-weight:500;color:var(--muted);text-align:left;font-size:.82rem;padding:.4rem .6rem .5rem 0;border:0;border-bottom:1px solid var(--line)}
.sp-gap td{padding:.62rem .6rem .62rem 0;border:0;border-bottom:1px solid var(--line);vertical-align:middle;color:var(--navy)}
.sp-gap .track{position:relative;height:8px;min-width:110px;background:#ECECF4;border-radius:4px}
.sp-gap .track u{position:absolute;inset:0 auto 0 0;border-radius:4px;background:var(--violet)}
.sp-gap .track s{position:absolute;top:-5px;height:18px;width:2px;background:var(--navy)}
.sp-st{display:inline-flex;gap:.4rem;align-items:center;font-size:.85rem;font-weight:500;white-space:nowrap}
.sp-st.acquired{color:#3F27AE}.sp-st.improve{color:var(--amber)}.sp-st.missing{color:var(--red)}
.sp-ic{display:inline-block;width:16px;height:16px;flex:none;background:center/contain no-repeat}
.sp-ic.acquired{background-image:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22 fill=%22none%22%3E%3Cpath d=%22M3 8.5 6.5 12 13 4.5%22 stroke=%22%235638D8%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22/%3E%3C/svg%3E")}
.sp-ic.improve{background-image:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22 fill=%22none%22%3E%3Cpath d=%22M8 13V3.5M4 7l4-4 4 4%22 stroke=%22%23B45309%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22/%3E%3C/svg%3E")}
.sp-ic.missing{background-image:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22 fill=%22none%22%3E%3Cpath d=%22m4 4 8 8M12 4l-8 8%22 stroke=%22%23B42318%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22/%3E%3C/svg%3E")}
.sp-ic.warn{background-image:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 16 16%22 fill=%22none%22%3E%3Cpath d=%22M8 3v6M8 12.4v.2%22 stroke=%22%23B45309%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22/%3E%3C/svg%3E")}
.sp-logo{display:inline-block;width:30px;height:30px;background:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%2230%22 height=%2230%22 viewBox=%220 0 30 30%22%3E%3Crect width=%2230%22 height=%2230%22 rx=%227%22 fill=%22%237557F6%22/%3E%3Cpath d=%22M6 21.5 13 14l4 3.6L24 8.5%22 fill=%22none%22 stroke=%22%23fff%22 stroke-width=%222.6%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22/%3E%3Ccircle cx=%2224%22 cy=%228.5%22 r=%222.6%22 fill=%22%23fff%22/%3E%3C/svg%3E") center/contain no-repeat}
.sp-note{color:var(--muted);font-size:.84rem}

.sp-brand{display:flex;align-items:center;gap:.6rem;font:600 1.2rem/1 var(--display);color:#fff}
.sp-who{color:#AEB5C5;font-size:.86rem;line-height:1.4}.sp-who b{color:#fff;font-weight:600;display:block;font-size:.95rem}
.sp-meter{height:6px;background:#2A354B;border-radius:3px;margin:.55rem 0 .3rem;overflow:hidden}
.sp-meter u{display:block;height:100%;background:#9C86FF}

.sp-pitch{padding:1rem 1rem 0 0}
.sp-pitch h1{font:600 3.1rem/1.02 var(--display);letter-spacing:-.035em;margin:1.8rem 0 1rem;padding:0;color:var(--navy);max-width:13ch}
.sp-pitch p{color:var(--muted);font-size:1.06rem;line-height:1.55;max-width:46ch;margin:0 0 1.6rem}
@media(max-width:760px){.block-container{padding-top:4.2rem}
 .sp-offer{grid-template-columns:1fr;gap:.9rem}.sp-pitch h1{font-size:2.3rem}
 .sp-hero{padding:1.4rem 1.2rem}.sp-hero .num{font-size:3.8rem}.sp-hero .cap{text-align:left}
 .sp-stat+.sp-stat{border-left:0;padding-left:0}.sp-stat{padding:.7rem 0}
 .sp-gap .opt{display:none}}
@container(max-width:640px){.sp-run{flex-direction:column;gap:.55rem}
 .sp-seg{flex:none!important;display:grid;grid-template-columns:104px 1fr 84px;align-items:center;gap:.6rem}
 .sp-seg .lab{order:-1;margin:0}.sp-seg .val{margin:0;text-align:right}
 .sp-seg .bar{height:16px;width:var(--w);border-radius:4px!important}}
@media(prefers-reduced-motion:reduce){.sp-seg .bar u{animation:none}}
</style>
"""


def inject() -> None:
    st.html(CSS)


def style(fig, height: int = 300, legend: bool = False):
    """Réglages communs : grille discrète, une seule échelle, textes neutres."""
    fig.update_layout(
        height=height, margin=dict(l=0, r=16, t=40 if legend else 8, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Instrument Sans, sans-serif", size=13, color=NAVY), showlegend=legend, bargap=0.45,
        legend=dict(orientation="h", yref="container", y=1, yanchor="top", x=0), hoverlabel=dict(bgcolor=NAVY, font=dict(color=WHITE)),
        separators=", ", hovermode="closest")
    fig.update_xaxes(gridcolor=LINE, zeroline=False, title=None, automargin=True)
    fig.update_yaxes(gridcolor=LINE, zeroline=False, title=None, automargin=True)
    return fig


def chart(fig, key: str) -> None:
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False}, theme=None)


_MOBILE_NAV = """
<script>
// Sur mobile, le menu latéral se referme après le choix d'une page
if (!window.spMobileNav) {
  window.spMobileNav = true;
  document.addEventListener("click", (e) => {
    if (window.innerWidth < 768 && e.target.closest('[data-testid="stSidebarNavLink"]')) {
      setTimeout(() => document.querySelector('[data-testid="stSidebarCollapseButton"] button')?.click(), 250);
    }
  });
}
</script>
"""


def mobile_nav() -> None:
    st.html(_MOBILE_NAV, unsafe_allow_javascript=True)
