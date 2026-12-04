#!/usr/bin/env python3
"""Atlas e Crônicas de Ermeria — o livro do mundo do addon, em PDF.

Mapa ilustrado, nações com brasões e capitais, fortalezas e suas paisagens, povoados, casas e moradores,
carroças e navios, os reinos além do véu, a crônica do modo história e os personagens.

Uso: python3 ferramentas/atlas_pdf.py   (depois de gerar.py e mapa_ermeria.py)
"""
import base64
import io
import os
import subprocess
import sys

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import livro_pdf as L  # noqa: E402
from dados import ESCOLAS, VILAS  # noqa: E402
from historia import MUNDO, NACOES, REINOS, CAPITULOS, FINAIS, PERSONAGENS  # noqa: E402

RAIZ, RP, e = L.RAIZ, L.RP, L.e
PREV = os.path.join(RAIZ, "previews")
SAIDA = os.path.join(RAIZ, "dist", "livro")
PDF = os.path.join(RAIZ, "dist", "Atlas_de_Ermeria.pdf")
ROMANOS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def foto(rel, largura=1500, qualidade=84):
    """Imagem de prévia como JPEG embutido (mantém o PDF leve)."""
    arq = os.path.join(PREV, rel)
    if not os.path.exists(arq):
        return ""
    im = Image.open(arq).convert("RGB")
    if im.width > largura:
        im = im.resize((largura, int(im.height * largura / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=qualidade)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def fig(rel, legenda="", cls="fig"):
    src = foto(rel)
    if not src:
        return ""
    leg = f"<figcaption>{e(legenda)}</figcaption>" if legenda else ""
    return f'<figure class="{cls}"><img src="{src}">{leg}</figure>'


# ---------------------------------------------------------------------------
# brasões (SVG desenhado à mão para cada nação)
# ---------------------------------------------------------------------------

SIMBOLO = {
    "sol": '<circle cx="50" cy="52" r="14"/>' + "".join(
        f'<rect x="48" y="22" width="4" height="12" transform="rotate({a} 50 52)"/>' for a in range(0, 360, 30)),
    "ancora": '<circle cx="50" cy="28" r="6" fill="none" stroke-width="4"/><rect x="47.5" y="33" width="5" height="40"/>'
              '<rect x="36" y="40" width="28" height="4"/><path d="M28 60 Q50 88 72 60 L66 60 Q50 78 34 60 Z"/>',
    "torre": '<rect x="36" y="38" width="28" height="38"/><rect x="32" y="28" width="8" height="12"/><rect x="46" y="28" width="8" height="12"/>'
             '<rect x="60" y="28" width="8" height="12"/><rect x="32" y="34" width="36" height="6"/><path d="M45 76 L45 62 Q50 55 55 62 L55 76 Z" class="v"/>',
    "carvalho": '<circle cx="50" cy="38" r="17"/><circle cx="36" cy="46" r="11"/><circle cx="64" cy="46" r="11"/>'
                '<rect x="46.5" y="50" width="7" height="26"/><rect x="36" y="74" width="28" height="4"/>',
}


def brasao(n, tam=110):
    c1, c2 = n["cores"]
    return (f'<svg viewBox="0 0 100 110" width="{tam}" height="{tam * 1.1:.0f}" class="brasao">'
            f'<path d="M8 6 H92 V56 Q92 92 50 106 Q8 92 8 56 Z" fill="{c1}" stroke="{c2}" stroke-width="4"/>'
            f'<path d="M14 12 H86 V56 Q86 86 50 99 Q14 86 14 56 Z" fill="none" stroke="{c2}" stroke-width="1" opacity=".6"/>'
            f'<g fill="{c2}" stroke="{c2}">{SIMBOLO.get(n["brasao"], "")}</g></svg>')


# ---------------------------------------------------------------------------
# capítulos
# ---------------------------------------------------------------------------

def capa():
    brasoes = "".join(brasao(n, 70) for n in NACOES)
    colares = "".join(f'<img src="{L.icone_sp("sp:colar_" + es["id"])}">' for es in ESCOLAS)
    return f"""
<section class="capa">
  <div class="selo">✠</div>
  <h1>Atlas e Crônicas de Ermeria</h1>
  <h2>{e(MUNDO["titulo"])}</h2>
  <div class="brasoes">{brasoes}</div>
  <img class="capa-mapa" src="{foto("mapa/mapa_ermeria.png", 1100)}">
  <div class="colares">{colares}</div>
  <p class="pe">O livro do mundo do addon Sangue de Prata · nações, fortalezas, povoados, reinos e a história</p>
</section>"""


CAPS = ["O Continente", "As Quatro Nações", "As Oito Fortalezas", "Povoados e Moradores", "Estradas, Carroças e Navios",
        "Os Reinos Além do Véu", "A Crônica do Sangue de Prata", "Personagens"]


def indice():
    itens = "".join(f"<li><span>{ROMANOS[k]}</span>{e(c)}</li>" for k, c in enumerate(CAPS))
    return f'<section class="pag"><h1 class="cap">Índice</h1><ol class="indice">{itens}</ol></section>'


def cab(k):
    return f'<h1 class="cap"><small>Capítulo {ROMANOS[k]}</small>{e(CAPS[k])}</h1>'


def cap_continente():
    eras = "".join(f"<tr><td><b>{e(a)}</b></td><td>{e(b)}</td></tr>" for a, b in MUNDO["eras"])
    conc = "".join(f"<p><b>{e(a)}.</b> {e(b)}</p>" for a, b in MUNDO["conceitos"])
    return f"""
<section class="pag">{cab(0)}
<p class="intro">{e(MUNDO["resumo"])}</p>
{fig("mapa/mapa_ermeria.png", "Mapa de Ermeria: as quatro nações, as capitais, as oito fortalezas, a Academia e as estradas que ligam os povoados.", "fig cheia")}
</section>
<section class="pag">
<h2>As eras</h2><table class="tab">{eras}</table>
<h2>O que todo caçador deve saber</h2>{conc}
<h2>As regiões</h2>
<p>O continente se divide em regiões com povoados próprios. Com as <b>Paisagens de Ermeria</b> ligadas, cada nação recebe o seu terreno:
neve em Valmora, desertos em Solcárdia, pântanos e costa em Brumária, florestas e campos em Tharnvale.</p>
<table class="tab"><tr><th>Região</th><th>Povoado típico</th></tr>
{"".join(f"<tr><td><b>{e(v['regiao'])}</b></td><td>{e(v['nome'])}</td></tr>" for v in VILAS.values())}</table>
</section>"""


def cap_nacoes():
    blocos = []
    for n in NACOES:
        blocos.append(f"""
<section class="pag nacao">
<div class="duas"><div class="centro">{brasao(n, 150)}<p class="lema">“{e(n["lema"])}”</p></div>
<div><h2 style="color:{n["cores"][0]}">{e(n["nome"])}</h2>
<p><b>Capital:</b> {e(n["capital"])} · <b>Governo:</b> {e(n["governante"])}<br><b>Ao {e(n["direcao"])}</b> do início do mundo</p>
<p>{e(n["desc"])}</p><p class="nota"><b>Quem governa:</b> {e(n["persona"])}</p></div></div>
{fig(f"construcoes/cidade_{n['id']}.png", f"{n['capital']}, capital de {n['nome']}: muralha, castelo com salão do trono, mercado, avenidas e casas de ofício.")}
<blockquote>{e(n["falas"][0]) if n.get("falas") else ""}</blockquote>
</section>""")
    return f'<section class="pag">{cab(1)}<p class="intro">Quatro coroas dividem Ermeria. Cada capital tem um governante, guardas com as cores da nação, moradores e mercado. A diplomacia entre elas move a história.</p>{fig("construcoes/folha_capitais.png", "As quatro capitais.")}</section>' + "".join(blocos)


def cap_fortalezas():
    linhas = "".join(f"<tr><td>{L.slot('sp:colar_' + es['id'])}</td><td><b>{e(es['nome'])}</b></td><td>{e(es['fortaleza']['nome'])}</td><td>{e(es['mestre'])}</td></tr>" for es in ESCOLAS)
    return f"""
<section class="pag">{cab(2)}
<p class="intro">Cada escola de caçadores ergueu sua fortaleza num canto do mundo, a cerca de 650 blocos do início. Elas são construídas quando
alguém escolhe a escola, com muralhas, salão, forja, alquimia, pátio de treino, bruxos e o mestre. Ao redor, o terreno muda para a paisagem da escola.</p>
<table class="tab"><tr><th></th><th>Escola</th><th>Fortaleza</th><th>Mestre</th></tr>{linhas}</table>
{fig("construcoes/fortalezas_1.png", "As fortalezas (1).")}
</section>
<section class="pag">
{fig("construcoes/fortalezas_2.png", "As fortalezas (2).")}
<h2>O Bastião do Uivo Cinzento</h2>
<p>A fortaleza da Escola do Lobo fica no cume de uma montanha. Um túnel atravessa a rocha, há escadarias, um poço que desce por dentro
da montanha e a fortaleza no platô de cima.</p>
{fig("construcoes/lobo_montanha.png", "A montanha do Lobo.")}
</section>
<section class="pag">
<h2>Paisagens das escolas</h2>
<p>As outras sete fortalezas moldam o terreno ao redor: oásis e dunas no deserto do Gato, outeiro de bétulas para o Grifo, taiga com lago
gelado no Urso, ermo vulcânico com agulhas de basalto na Víbora, mesas vermelhas na Mantícora, fosso e mangues na Garça e mata fechada no Lince.</p>
{fig("construcoes/fortalezas_paisagem.png", "A paisagem de cada fortaleza.", "fig cheia")}
</section>"""


def cap_povoados():
    return f"""
<section class="pag">{cab(3)}
<p class="intro">Um povoado pode surgir a cada 288 blocos. Cada um segue a região: palafitas no pântano e na costa, telhados de ardósia
no frio, terraços planos no deserto. As casas são construídas uma a uma, cada qual com forma, telhado e interior próprios.</p>
{fig("construcoes/povoados.png", "Povoados das seis regiões.")}
</section>
<section class="pag">
<h2>As casas e seus ofícios</h2>
<p>Taverna com balcão e quartos, ferraria com bigorna e forja, padaria com fornos, herbanária com caldeirão, escriba com estantes,
tecelã com teares, celeiro, capela com torre do sino e casas de família com lareira, cozinha e quarto no andar de cima.</p>
{fig("construcoes/folha_casas_variadas.png", "Casas: cada uma diferente.")}
{fig("construcoes/folha_interiores.png", "Por dentro: o térreo de cada ofício.")}
</section>
<section class="pag">
<h2>Os moradores</h2>
<p>Cada morador tem nome, ofício, idade, temperamento, casa, cama e posto de trabalho. Eles seguem uma rotina: acordam, trabalham,
se encontram na praça ou na taverna ao fim da tarde e dormem na própria cama. Conversam entre si, cumprimentam o caçador,
fogem dos monstros e, quando você fala com eles, contam boatos verdadeiros sobre monstros e vilas próximas e vendem o que produzem.</p>
{fig("povo/moradores.png", "Os dez ofícios, com quatro aparências cada.")}
</section>"""


def cap_viagem():
    return f"""
<section class="pag">{cab(4)}
<p class="intro">Estradas de terra batida ligam fortalezas, capitais e povoados. Nelas passam carroças de lona puxadas por cavalos de tração,
e nos portos da costa e do pântano há uma coca atracada no cais, com botes ao lado.</p>
{fig("veiculos/carrocas.png", "Carroças: dois assentos (condutor e passageiro) e um baú de carga.")}
{fig("construcoes/navio_e_estaleiro.png", "A coca no cais e o estaleiro dos povoados sem água por perto.")}
<p class="nota">A carroça é montável. A coca é uma construção de blocos que dá para explorar, e os botes são os do próprio jogo.</p>
</section>"""


def cap_reinos():
    blocos = "".join(f"<h2>{e(r['nome'])}</h2><p>{e(r['desc'])}</p>{fig('construcoes/reino_' + r['id'] + '.png', r['nome'])}" for r in REINOS)
    return f'<section class="pag">{cab(5)}<p class="intro">Muito além das fronteiras, o véu entre os mundos é fino. Pelos portais do modo história chega-se a terras isoladas, com seus próprios monstros e chefes.</p>{blocos}</section>'


def cap_cronica():
    caps = []
    for k, c in enumerate(CAPITULOS):
        obj = "".join(f"<li>{e(o['desc'])}</li>" for o in c.get("objetivos", []))
        caps.append(f'<div class="capitulo"><h3><small>{e(c["ato"])}</small> {e(c["nome"])}</h3><p>{e(c["texto"])}</p>'
                    f'<ul class="obj">{obj}</ul><p class="fim">{e(c.get("fim", ""))}</p></div>')
    finais = "".join(f'<div class="capitulo"><h3>{e(f["nome"])}</h3><p class="fim">{e(f["botao"])}</p><p>{e(f["texto"])}</p></div>' for f in FINAIS)
    return (f'<section class="pag">{cab(6)}<p class="intro">O modo história acompanha o caçador desde a primeira lição até o destino de Elowen. '
            f'Cada capítulo aparece no Diário com seus objetivos.</p>{"".join(caps)}<h2>Os finais</h2>{finais}</section>')


def retrato(nome_arq):
    arq = os.path.join(RP, "textures", "entity", "sp", "npc", nome_arq)
    return f'<img class="retrato" src="{L.pele_frontal(arq, 6)}">' if os.path.exists(arq) else ""


def cap_personagens():
    arqs = {"Elowen": "elowen_0.png", "Isolde": "arquimaga_0.png"}
    for n in NACOES:
        arqs[n["governante"].split()[1].rstrip(",")] = f"rei_{n['id']}_0.png"  # nome próprio (2ª palavra)
    linhas = []
    for nome, desc in PERSONAGENS:
        img = next((retrato(a) for k, a in arqs.items() if k in nome), "")
        linhas.append(f'<div class="pers">{img}<div><h3>{e(nome)}</h3><p>{e(desc)}</p></div></div>')
    for n in NACOES:
        if not any(n["governante"] in nm for nm, _ in PERSONAGENS):
            linhas.append(f'<div class="pers">{retrato(f"rei_{n["id"]}_0.png")}<div><h3>{e(n["governante"])}</h3><p>{e(n["persona"])}</p></div></div>')
    mestres = "".join(f'<div class="pers peq">{retrato(f"mestre_{es["id"]}_0.png")}<div><h3>{e(es["mestre"])}</h3><p>Mestre da {e(es["nome"])}.</p></div></div>' for es in ESCOLAS)
    return f'<section class="pag">{cab(7)}{"".join(linhas)}<h2>Os mestres das escolas</h2><div class="grade2">{mestres}</div></section>'


CSS_EXTRA = """
.capa .brasoes { display:flex; justify-content:center; gap:18px; margin:10px 0 }
.capa-mapa { width: 62%; border: 3px solid #6a4a2a; box-shadow: 0 4px 18px rgba(0,0,0,.35); margin: 8px auto; display:block }
.intro { font-size: 11.5pt; line-height: 1.5 }
figure.fig { margin: 10px 0; page-break-inside: avoid; text-align:center }
figure.fig img { max-width: 100%; max-height: 118mm; border: 2px solid #8a6a44; border-radius: 3px }
figure.cheia img { max-height: 200mm }
figcaption { font-size: 9pt; color: #6a5236; font-style: italic; margin-top: 3px }
.centro { text-align:center }
.lema { font-style: italic; color: #6a4a2a }
blockquote { border-left: 4px solid #a07a4a; margin: 8px 0; padding: 4px 10px; font-style: italic; color: #4a3a2a }
.capitulo { border-bottom: 1px dashed #b89a6a; padding: 6px 0; page-break-inside: avoid }
.capitulo h3 small { color:#8a6a3a; font-weight: normal; margin-right: 6px }
.obj { margin: 2px 0 2px 18px; font-size: 9.5pt; color: #4a3a2a }
.fim { font-style: italic; color: #6a4a2a }
.pers { display:flex; gap: 12px; align-items: flex-start; page-break-inside: avoid; margin: 8px 0 }
.pers .retrato { width: 64px; image-rendering: pixelated; border: 2px solid #8a6a44; background: #e8dcc0 }
.pers.peq .retrato { width: 44px }
.grade2 { display:grid; grid-template-columns: 1fr 1fr; gap: 6px 14px }
.brasao { display:inline-block }
"""


def main():
    os.makedirs(SAIDA, exist_ok=True)
    corpo = "".join([capa(), indice(), cap_continente(), cap_nacoes(), cap_fortalezas(), cap_povoados(), cap_viagem(),
                     cap_reinos(), cap_cronica(), cap_personagens()])
    doc = (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Atlas e Crônicas de Ermeria</title>'
           f'<style>{L.CSS}{CSS_EXTRA}</style></head><body>{corpo}</body></html>')
    arq = os.path.join(SAIDA, "Atlas_de_Ermeria.html")
    open(arq, "w", encoding="utf-8").write(doc)
    js = os.path.join(SAIDA, "_atlas.js")
    open(js, "w").write(
        "const { chromium } = require('playwright');\n(async () => {\n const b = await chromium.launch();\n"
        " const p = await b.newPage();\n await p.goto('file://' + process.argv[2]);\n"
        " await p.pdf({ path: process.argv[3], format: 'A4', printBackground: true,"
        " margin: { top: '12mm', bottom: '14mm', left: '12mm', right: '12mm' }, displayHeaderFooter: true,"
        " headerTemplate: '<span></span>', footerTemplate: '<div style=\"font-size:8px;width:100%;text-align:center;color:#7a5a3a\">"
        "Atlas e Crônicas de Ermeria · <span class=pageNumber></span></div>' });\n await b.close();\n})();\n")
    subprocess.run(["node", js, arq, PDF], check=True)
    os.remove(js)
    print("PDF:", PDF)


if __name__ == "__main__":
    main()
