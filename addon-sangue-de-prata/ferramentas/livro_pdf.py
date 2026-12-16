#!/usr/bin/env python3
"""Gera o Livro do Caçador em PDF (HTML ilustrado -> PDF via Chromium/Playwright).

Uso: python3 ferramentas/livro_pdf.py   (rode depois de ferramentas/gerar.py)
"""
import base64
import html
import io
import json
import os
import subprocess
import sys

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
from dados import ESCOLAS, VILAS, MONSTROS, CATEGORIAS, RUNAS, ELIXIRES, BOMBAS  # noqa: E402
from vanilla import VANILLA  # noqa: E402

BP = os.path.join(RAIZ, "SangueDePrata_BP")
RP = os.path.join(RAIZ, "SangueDePrata_RP")
SAIDA = os.path.join(RAIZ, "dist", "livro")
PDF = os.path.join(RAIZ, "dist", "Livro_do_Cacador.pdf")


def carregar_dados():
    t = open(os.path.join(BP, "scripts", "dados.js"), encoding="utf-8").read()
    return json.loads(t[t.index("{"):t.rindex("}") + 1])


D = carregar_dados()
NOMES_BLOCOS = {"sp:quadro_avisos": "Quadro de Avisos", "sp:bancada_alquimia": "Bancada de Alquimia",
                "sp:minerio_prata": "Minério de Prata"}
_cache = {}


def e(s):
    return html.escape(str(s))


def uri(img, escala=1):
    if escala != 1:
        img = img.resize((img.width * escala, img.height * escala), Image.NEAREST)
    b = io.BytesIO()
    img.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def nome(i):
    return D["nomes"].get(i) or NOMES_BLOCOS.get(i) or D["vanilla"].get(i) or i


def icone_sp(i):
    """Data URI do ícone de um item/bloco do addon (ou None)."""
    if i in _cache:
        return _cache[i]
    cam = D["icones"].get(i)
    r = None
    if cam and cam.startswith("textures/") and (i.startswith("sp:")):
        arq = os.path.join(RP, cam + ".png")
        if os.path.exists(arq):
            r = uri(Image.open(arq).convert("RGBA"), 4)
    _cache[i] = r
    return r


def sigla(n):
    partes = [p for p in n.replace("(", "").replace(")", "").split() if len(p) > 2 or p[0].isupper()]
    s = "".join(p[0] for p in partes[:2]).upper()
    return s or n[:2].upper()


def slot(i, grande=False):
    cls = "slot grande" if grande else "slot"
    if not i:
        return f'<div class="{cls} vazio"></div>'
    src = icone_sp(i)
    if src:
        return f'<div class="{cls}" title="{e(nome(i))}"><img src="{src}"></div>'
    n = nome(i)
    cor = VANILLA.get(i, ("", "", "#888"))[2]
    return (f'<div class="{cls} van" style="--c:{cor}" title="{e(n)}"><span>{e(sigla(n))}</span></div>')


def chip(i):
    return f'<span class="chip">{slot(i)}<b>{e(nome(i))}</b></span>'


def pele_frontal(arq, escala=8):
    """Monta a visão frontal de uma skin 64x64 (cabeça, corpo, braços e pernas + camadas externas)."""
    s = Image.open(arq).convert("RGBA")
    out = Image.new("RGBA", (16, 32), (0, 0, 0, 0))

    def colar(box, pos):
        out.alpha_composite(s.crop(box), pos)
    colar((8, 8, 16, 16), (4, 0)); colar((40, 8, 48, 16), (4, 0))
    colar((20, 20, 28, 32), (4, 8)); colar((20, 36, 28, 48), (4, 8))
    colar((44, 20, 48, 32), (0, 8)); colar((44, 36, 48, 48), (0, 8))
    colar((36, 52, 40, 64), (12, 8)); colar((52, 52, 56, 64), (12, 8))
    colar((4, 20, 8, 32), (4, 20)); colar((4, 36, 8, 48), (4, 20))
    colar((20, 52, 24, 64), (8, 20)); colar((4, 52, 8, 64), (8, 20))
    return uri(out, escala)


def receita_html(r):
    res = r["res"]
    if r["tipo"] == "formato":
        linhas = [ln.ljust(3) for ln in r["padrao"]]
        while len(linhas) < 3:
            linhas.append("   ")
        grade = "".join(slot(r["chave"].get(c) if c != " " else None) for ln in linhas for c in ln[:3])
        legenda = "".join(f"<li>{slot(v)} {e(nome(v))}</li>" for v in r["chave"].values())
        corpo = f'<div class="grade">{grade}</div>'
    else:
        ing = r["ing"]
        cont = {}
        for i in ing:
            cont[i] = cont.get(i, 0) + 1
        corpo = '<div class="livre">' + "".join(slot(i) for i in ing) + "</div>"
        legenda = "".join(f"<li>{slot(i)} {e(nome(i))}{' ×' + str(n) if n > 1 else ''}</li>" for i, n in cont.items())
    onde = {"forno": "🔥 Fornalha", "alquimia": "⚗ Bancada de Alquimia"}.get(
        r["tipo"] if r["tipo"] == "forno" else r.get("bancada"), "⚒ Mesa de Trabalho")
    qtd = f'<span class="qtd">×{r["n"]}</span>' if r["n"] > 1 else ""
    return (f'<div class="receita"><div class="rtit">{e(nome(res))}</div><div class="onde">{onde}</div>'
            f'<div class="rlinha">{corpo}<div class="seta">➜</div><div class="res">{slot(res, True)}{qtd}</div></div>'
            f'<ul class="leg">{legenda}</ul></div>')


def receitas_de(filtro):
    return [r for r in D["receitas"] if filtro(r["res"])]


# ---------------------------------------------------------------------------
# Seções
# ---------------------------------------------------------------------------

def capa():
    mons = ["lobisomem", "vampiro_ancestral", "grifo", "banshee", "dragao_anciao", "troll_pedra"]
    imgs = "".join(f'<img src="{uri(Image.open(os.path.join(RAIZ, "previews", m + ".png")).convert("RGBA"))}">' for m in mons)
    colares = "".join(f'<img src="{icone_sp("sp:colar_" + es["id"])}">' for es in ESCOLAS)
    return f"""
<section class="capa">
  <div class="selo">☠</div>
  <h1>Livro do Caçador</h1>
  <h2>Sangue de Prata · Caçadores de Monstros</h2>
  <div class="colares">{colares}</div>
  <div class="mons">{imgs}</div>
  <p class="lema">“Conheça o monstro antes de sacar a lâmina.”</p>
  <p class="pe">Manual ilustrado do addon para Minecraft Bedrock · escolas, combate, alquimia, receitas e bestiário</p>
</section>"""


def indice():
    caps = ["Primeiros Passos", "As Oito Escolas", "Combate, Óleos e Bombas", "Runas e Vigor",
            "Alquimia e Meditação", "Receitas", "Bestiário", "Fortalezas, Povoados e Regiões", "Símbolos da Tela"]
    itens = "".join(f"<li><span>{n}</span>{e(c)}</li>" for n, c in zip(
        ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"], caps))
    return f'<section class="pag"><h1 class="cap">Índice</h1><ol class="indice">{itens}</ol></section>'


def cap_inicio():
    return f"""
<section class="pag">
<h1 class="cap"><small>Capítulo I</small>Primeiros Passos</h1>
<div class="passos">
 <div class="passo"><div class="n">1</div><div>{slot("sp:colar_lobo", True)}</div><div><h3>Escolha sua escola</h3>
   Ao entrar no mundo aparece a tela <b>A Prova das Mutações</b>. Escolha uma das 8 escolas. Se fechar a tela, ela volta em
   alguns segundos.</div></div>
 <div class="passo"><div class="n">2</div><div>{slot("sp:peitoral_lobo", True)}</div><div><h3>Receba o equipamento</h3>
   Você ganha o <b>colar</b>, a <b>espada de aço</b>, a <b>espada de prata</b> e a <b>armadura completa</b> da escola (já vestida),
   além da Gravura de Runas, 2 Elixires da Seiva, um óleo, 2 bombas e 15 florins.</div></div>
 <div class="passo"><div class="n">3</div><div>{slot("sp:quadro_avisos", True)}</div><div><h3>Desperte na fortaleza</h3>
   Você é levado à fortaleza da escola, que vira seu ponto de renascimento. Lá estão o <b>mestre</b> e 4 bruxos.</div></div>
 <div class="passo"><div class="n">4</div><div>{slot("sp:diario", True)}</div><div><h3>Use o Diário e o Livro</h3>
   O <b>Diário do Caçador</b> tem ficha, bestiário, contratos, mercador, meditação e mapa. O <b>Livro do Caçador</b>
   (este manual, dentro do jogo) mostra receitas com ícones. <i>Dica: agache e use o Diário para meditar.</i></div></div>
 <div class="passo"><div class="n">5</div><div>{slot("sp:espada_prata", True)}</div><div><h3>Prata para monstros</h3>
   A espada de <b>prata</b> causa +60% de dano (+2) nos monstros do addon. A de <b>aço</b> serve para o resto.
   Espectros e vampiros recebem só metade do dano de lâminas que não são de prata.</div></div>
 <div class="passo"><div class="n">6</div><div>{slot("sp:colar_lince", True)}</div><div><h3>O colar vibra</h3>
   Com o colar no inventário, a tela avisa quando há monstros a até 16 blocos. Use o colar para destacá-los e ver a distância.</div></div>
 <div class="passo"><div class="n">7</div><div>{slot("sp:florim", True)}</div><div><h3>Contratos e florins</h3>
   Aceite caçadas no <b>Quadro de Avisos</b> dos povoados, com o mestre da fortaleza ou pelo Diário. Ao concluir, você recebe
   florins na hora. Os contratos mudam a cada dia do jogo. Gaste florins no Arsenal do mestre ou com o mercador.</div></div>
</div>
</section>"""


def cap_escolas():
    cards = []
    for es in ESCOLAS:
        i = es["id"]
        pecas = "".join(slot(f"sp:{p}_{i}") for p in ["colar", "espada_aco", "espada_prata", "capacete", "peitoral", "calcas", "botas"])
        mestre = pele_frontal(os.path.join(RP, "textures", "entity", "sp", "npc", f"mestre_{i}_0.png"), 6)
        bruxo = pele_frontal(os.path.join(RP, "textures", "entity", "sp", "npc", f"bruxo_{i}_0.png"), 6)
        c1, c2, c3 = es["cores"]
        sig = "".join("<i class='on'></i>" if ch == "X" else "<i></i>" for linha in es["sigilo"] for ch in linha)
        cards.append(f"""
<div class="escola" style="--c1:{c1};--c2:{c2};--c3:{c3}">
 <div class="etop"><div class="sig">{sig}</div><div><h2>{e(es['nome'])}</h2><div class="tit">{e(es['titulo'])}</div>
 <div class="lema">“{e(es['lema'])}”</div></div></div>
 <div class="ecorpo">
  <div class="npcs"><figure><img src="{mestre}"><figcaption>{e(es['mestre'])}</figcaption></figure>
   <figure><img src="{bruxo}"><figcaption>Bruxo da escola</figcaption></figure></div>
  <div class="etxt"><p>{e(es['descricao'])}</p>
   <p><b class="k">Passiva:</b> {e(es['passiva'])}</p>
   <p><b class="k">{e(es['conjunto'].split(':')[0])}:</b> {e(es['conjunto'].split(':', 1)[-1])}</p>
   <p><b class="k">Fortaleza:</b> {e(es['fortaleza']['nome'])}</p>
   <p><b class="k">Emblema das receitas:</b> {chip(es['emblema'])}</p>
   <div class="pecas">{pecas}</div></div>
 </div>
</div>""")
    return ('<section class="pag"><h1 class="cap"><small>Capítulo II</small>As Oito Escolas</h1>'
            '<p class="intro">Cada escola tem estilo, passiva, bônus de conjunto, fortaleza, mestre e equipamento próprios. '
            'Para trocar de escola, beba o <b>Elixir da Mutação</b>.</p>' + "".join(cards) + "</section>")


def cap_combate():
    oleos = "".join(
        f"<tr><td>{slot('sp:oleo_' + cid)}</td><td><b>{e(c['nome'])}</b><br><small>{e(c['desc'])}</small></td>"
        f"<td>{chip('sp:' + c['bomba'])}</td><td>{e(next((r['nome'] for r in RUNAS if r['id'] == c['runa']), '-'))}</td></tr>"
        for cid, c in CATEGORIAS.items())
    efeitos_bomba = {"bomba_prata": "Dano extra em espectros e amaldiçoados", "bomba_fogo": "Põe fogo nos inimigos",
                     "bomba_gelo": "Congela (lentidão forte)", "bomba_estilhaco": "Dano em área"}
    bombas = "".join(f"<li>{slot('sp:' + b['id'], True)}<div><b>{e(b['nome'])}</b><br>"
                     f"<small>{e(efeitos_bomba.get(b['id'], ''))}</small></div></li>" for b in BOMBAS)
    return f"""
<section class="pag">
<h1 class="cap"><small>Capítulo III</small>Combate, Óleos e Bombas</h1>
<div class="duas">
 <div class="box">{slot("sp:espada_prata", True)}<h3>Espada de Prata</h3>Contra <b>monstros</b>: +60% de dano (+2).</div>
 <div class="box">{slot("sp:espada_aco", True)}<h3>Espada de Aço</h3>Contra pessoas, animais e criaturas comuns.</div>
</div>
<h2>Óleos de lâmina</h2>
<p>Segure o óleo e use para cobrir a lâmina: <b>+50% de dano</b> contra a categoria por <b>40 golpes</b>.
A tabela mostra também a bomba e a runa mais eficazes contra cada categoria.</p>
<table class="tab"><tr><th>Óleo</th><th>Categoria</th><th>Bomba indicada</th><th>Runa indicada</th></tr>{oleos}</table>
<h2>Bombas</h2>
<p>Arremesse como bola de neve. Elas não quebram blocos. Na Escola da Víbora as bombas causam +50% de dano.</p>
<ul class="bombas">{bombas}</ul>
</section>"""


def cap_runas():
    lista = "".join(f"<li><span class='runa'>◆</span><div><b>{e(r['nome'])}</b> <small>· custo {r['custo']} de vigor</small>"
                    f"<br>{e(r['desc'])}</div></li>" for r in RUNAS)
    return f"""
<section class="pag">
<h1 class="cap"><small>Capítulo IV</small>Runas e Vigor</h1>
<div class="duas"><div class="box">{slot("sp:gravura_runas", True)}<h3>Gravura de Runas</h3>
<b>Usar</b>: lança a runa selecionada.<br><b>Agachar + usar</b>: troca de runa.</div>
<div class="box"><div class="hud mini"><span class="b">Vigor ||||||||||||</span></div><h3>Vigor</h3>
As runas gastam vigor, que se recupera sozinho. A Escola do Grifo tem 150 de vigor e recupera mais rápido.</div></div>
<ul class="runas">{lista}</ul>
</section>"""


def cap_alquimia():
    linhas = []
    for el in ELIXIRES:
        r = next((x for x in D["receitas"] if x["res"] == "sp:" + el["id"]), None)
        ings = "".join(slot(i) for i in (r["ing"] if r else []))
        linhas.append(f"<tr><td>{slot('sp:' + el['id'])}</td><td><b>{e(el['nome'])}</b><br><small>{e(el['desc'])}</small></td>"
                      f"<td class='tox'>{el['tox']}</td><td><div class='ings'>{ings}</div></td></tr>")
    return f"""
<section class="pag">
<h1 class="cap"><small>Capítulo V</small>Alquimia e Meditação</h1>
<div class="duas"><div class="box">{slot("sp:bancada_alquimia", True)}<h3>Bancada de Alquimia</h3>
Aqui você prepara elixires, óleos, bombas e rituais. Receita no Capítulo VI.</div>
<div class="box"><div class="hud mini"><span class="g">Tox ||||</span> <span class="r">Tox ||||||||</span></div><h3>Toxicidade</h3>
Cada elixir aumenta a toxicidade. Acima do limite vem a overdose (náusea e veneno). O Antídoto reduz 50.</div></div>
<h2>Os 12 elixires</h2>
<table class="tab"><tr><th></th><th>Elixir</th><th>Tox</th><th>Ingredientes (+ garrafa)</th></tr>{"".join(linhas)}</table>
<h2>Meditação</h2>
<div class="med">
 <p><b>Como meditar:</b> agache e use o <b>Diário</b> · ou agache e use uma <b>fogueira</b> com a mão vazia · ou escolha
 <b>Meditar</b> no Diário. Escolha 1, 3 ou 6 horas, ou até o amanhecer, o meio-dia ou o anoitecer.</p>
 <p><b>Ao terminar:</b> ♥ vida cheia · vigor cheio · toxicidade zerada · efeitos ruins removidos.</p>
 <p class="aviso"><b>Elixires:</b> só os que <u>estão no seu inventário</u> voltam a ter <b>3 doses</b>
 (<b>5</b> na Escola da Mantícora). Se beber a última dose, ela não volta. Guarde sempre ao menos 1 de cada.
 O Elixir da Mutação nunca é reabastecido.</p>
 <p><small>Não dá para meditar com inimigos por perto, logo depois de lutar ou dentro d'água. Andar interrompe.</small></p>
</div>
</section>"""


def cap_receitas():
    grupos = [
        ("Ferramentas, blocos e materiais",
         lambda i: not any(k in i for k in ("elixir", "antidoto", "oleo", "bomba", "ritual", "espada", "capacete",
                                             "peitoral", "calcas", "botas", "colar"))),
        ("Espadas do caçador", lambda i: i in ("sp:espada_aco", "sp:espada_prata")),
        ("Elixires", lambda i: "elixir" in i or "antidoto" in i),
        ("Óleos de lâmina", lambda i: "oleo" in i),
        ("Bombas", lambda i: "bomba" in i),
        ("Rituais de chefes", lambda i: "ritual" in i),
    ]
    partes = ['<section class="pag"><h1 class="cap"><small>Capítulo VI</small>Receitas</h1>'
              '<p class="intro">Os quadrados com ícone são itens do addon. Os quadrados com letras são itens comuns do Minecraft: '
              'o nome completo está na legenda abaixo de cada receita. ⚒ Mesa de Trabalho · ⚗ Bancada de Alquimia · 🔥 Fornalha.</p>']
    for titulo, f in grupos:
        rs = receitas_de(f)
        partes.append(f'<div class="bloco"><h2>{e(titulo)}</h2><div class="receitas">' + "".join(receita_html(r) for r in rs[:3])
                      + '</div></div><div class="receitas cont">' + "".join(receita_html(r) for r in rs[3:]) + "</div>")
    partes.append('<h2 class="quebra">Equipamento das escolas</h2><p>As receitas são iguais para todas as escolas; muda só o '
                  '<b>emblema</b> (E). Abaixo, o conjunto da Escola do Lobo como exemplo e a lista de emblemas.</p>')
    partes.append('<div class="receitas">' + "".join(receita_html(r) for r in receitas_de(lambda i: i.endswith("_lobo"))) + "</div>")
    emb = "".join(f"<li>{slot('sp:colar_' + es['id'])} <b>{e(es['nome'])}</b> → {chip(es['emblema'])}</li>" for es in ESCOLAS)
    partes.append(f'<ul class="emblemas">{emb}</ul></section>')
    return "".join(partes)


def cap_bestiario():
    cards = []
    for cid, c in CATEGORIAS.items():
        ms = [m for m in MONSTROS if m["cat"] == cid]
        itens = []
        for m in ms:
            img = uri(Image.open(os.path.join(RAIZ, "previews", m["id"] + ".png")).convert("RGBA"))
            dm = D["monstros"]["sp:" + m["id"]]
            chefe = '<span class="chefe">☠ CHEFE</span>' if m.get("chefe") else ""
            itens.append(f'<div class="mon"><img src="{img}"><div><b>{e(m["nome"])}</b> {chefe}<br>'
                         f'<small>♥ {m["vida"]} · ⚔ {m["dano"]} · {m["florins"]} florins</small><br>'
                         f'<small class="hab">{e(dm["habitat"])}</small></div></div>')
        cards.append(f'<div class="cat"><div class="cattop">{slot("sp:oleo_" + cid)}<div><h2>{e(c["nome"])}</h2>'
                     f'<small>{e(c["desc"])}</small></div><div class="fraq">Fraquezas: {chip("sp:oleo_" + cid)} '
                     f'{chip("sp:" + c["bomba"])} {chip("sp:" + c["parte"])}</div></div>'
                     f'<div class="mons2">{"".join(itens)}</div></div>')
    return ('<section class="pag"><h1 class="cap"><small>Capítulo VII</small>Bestiário</h1>'
            '<p class="intro">27 monstros em 10 categorias. A terceira fraqueza listada é a parte que o monstro deixa ao morrer '
            '(ingrediente de alquimia).</p>' + "".join(cards) + "</section>")


def mapa_svg():
    pts = []
    import math
    for k, es in enumerate(ESCOLAS):
        a = k / len(ESCOLAS) * math.pi * 2 + 0.4
        x, y = 200 + math.cos(a) * 140, 200 + math.sin(a) * 140
        pts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="{es["cores"][1]}" stroke="{es["cores"][2]}" stroke-width="3"/>'
                   f'<text x="{x:.0f}" y="{y + 30:.0f}" text-anchor="middle">{e(es["nome"].split()[-1])}</text>')
    return (f'<svg viewBox="0 0 400 400" class="mapa"><circle cx="200" cy="200" r="140" fill="none" stroke="#6a5a3a" '
            f'stroke-dasharray="6 6"/><circle cx="200" cy="200" r="6" fill="#e8dcc0"/><text x="200" y="190" text-anchor="middle">'
            f'início do mundo</text><text x="200" y="232" text-anchor="middle" class="m">~650 blocos</text>{"".join(pts)}</svg>')


def cap_mundo():
    onde = {"pantano": "pântanos e mangues · casas sobre palafitas", "gelo": "neve e gelo", "deserto": "desertos",
            "campo": "planícies", "costa": "praias e litoral · palafitas", "floresta": "florestas densas",
            "vinhedo": "planícies e terras quentes · vinhas em fileiras", "nordico": "terras geladas · casas compridas e paliçada"}
    vilas = "".join(f"<tr><td><b>{e(v['regiao'])}</b></td><td>{e(v['nome'])}</td><td>{e(onde[k])}</td></tr>" for k, v in VILAS.items())
    forts = "".join(f"<tr><td>{slot('sp:colar_' + es['id'])}</td><td>{e(es['nome'])}</td><td><b>{e(es['fortaleza']['nome'])}</b></td>"
                    f"<td>{e(es['mestre'])}</td></tr>" for es in ESCOLAS)
    return f"""
<section class="pag">
<h1 class="cap"><small>Capítulo VIII</small>Fortalezas, Povoados e Regiões</h1>
<div class="duas"><div>{mapa_svg()}</div><div>
<p>As 8 fortalezas ficam em um anel a cerca de <b>650 blocos</b> do início do mundo. Cada uma é construída na primeira vez que
alguém escolhe a escola. Ela tem muralhas, torres, portão com o brasão, salão com forja, alquimia, livros e baús, pátio de treino,
<b>4 bruxos</b> e o <b>mestre</b>. Cada uma tem paisagem própria em volta.</p>
<p><b>Mestre:</b> lições, Arsenal (compra de peças da escola com florins), contratos e “fazer daqui meu lar”.<br>
<b>Bruxos:</b> conversas e conselhos sobre monstros.<br>
<b>Diário → Minha Escola → Viajar para a Fortaleza</b> leva você de volta (2 minutos entre viagens).</p></div></div>
<table class="tab"><tr><th></th><th>Escola</th><th>Fortaleza</th><th>Mestre</th></tr>{forts}</table>
<h2>Povoados e regiões</h2>
<p>Ao explorar, surgem povoados pelo mapa (cerca de um a cada 300 blocos). O estilo depende do terreno. Cada um tem
<b>Quadro de Avisos</b>, casas mobiliadas, plantação, <b>mercador</b>, carroças e, no litoral, barcos e estaleiro.
Os <b>moradores</b> têm nome, ofício, casa e cama: trabalham, conversam, dormem e fogem de monstros. O nome da região aparece ao entrar nela.</p>
<table class="tab"><tr><th>Região</th><th>Povoado</th><th>Onde aparece</th></tr>{vilas}</table>
<p class="nota">O Bedrock não permite biomas novos: as regiões usam os biomas do jogo.</p>
</section>"""


def cap_simbolos():
    return """
<section class="pag">
<h1 class="cap"><small>Capítulo IX</small>Símbolos da Tela</h1>
<div class="hud"><span class="b">Vigor ||||||||||||</span> <span class="g">Tox ||||||||</span> <span class="w">| Runa da Brasa</span>
<span class="o">| Óleo 32</span> <span class="r"><b>(!) Colar vibra: 3</b></span></div>
<table class="tab simb">
<tr><td><span class="hudt b">Vigor ||||</span></td><td>Energia para as runas. Recupera sozinha.</td></tr>
<tr><td><span class="hudt g">Tox ||||</span></td><td>Toxicidade dos elixires. Fica <span class="r">vermelha</span> na overdose.</td></tr>
<tr><td><span class="hudt w">| Runa da Brasa</span></td><td>Runa selecionada (aparece com a Gravura na mão).</td></tr>
<tr><td><span class="hudt o">| Óleo 32</span></td><td>Golpes restantes do óleo na lâmina.</td></tr>
<tr><td><span class="hudt r"><b>(!) Colar vibra: 3</b></span></td><td>Quantidade de monstros por perto.</td></tr>
<tr><td><span class="hudt y"><b>Esquiva!</b></span></td><td>Escola do Gato desviou de um golpe.</td></tr>
<tr><td><span class="hudt o">Contrato: Carniçal 2/6</span></td><td>Progresso do contrato ativo.</td></tr>
<tr><td><span class="hudt r"><b>OVERDOSE!</b></span></td><td>Toxicidade acima do limite: beba um Antídoto ou medite.</td></tr>
</table>
<h2>Símbolos deste livro</h2>
<table class="tab simb">
<tr><td>⚒</td><td>Mesa de Trabalho</td><td>⚗</td><td>Bancada de Alquimia</td></tr>
<tr><td>🔥</td><td>Fornalha</td><td>☠</td><td>Chefe</td></tr>
<tr><td>♥</td><td>Vida</td><td>⚔</td><td>Dano</td></tr>
<tr><td>◆</td><td>Runa / item</td><td><span class="slot van" style="--c:#d8d8d8"><span>BF</span></span></td><td>Item comum do Minecraft (veja a legenda)</td></tr>
</table>
<h2>Comandos úteis para testar</h2>
<pre>/give @s sp:ritual_dragao        invoca o Dragão Ancião
/summon sp:lobisomem               invoca um lobisomem
/give @s sp:florim 200             florins para o Arsenal e o mercador
/give @s sp:elixir_mutacao         permite trocar de escola
/time set night                    a noite traz mais monstros</pre>
</section>"""


CSS = """
@page { size: A4; margin: 14mm 13mm; }
* { box-sizing: border-box; }
body { font-family: 'DejaVu Serif', serif; font-size: 10.5pt; color: #2a2118; margin: 0;
  background: #efe5cf; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
img { image-rendering: pixelated; }
section.pag { page-break-before: always; }
h1.cap { font-family: 'DejaVu Serif'; font-size: 24pt; color: #4a1010; border-bottom: 3px double #6a4a2a;
  margin: 0 0 10px; padding-bottom: 4px; }
h1.cap small { display: block; font-size: 10pt; letter-spacing: 3px; color: #7a5a3a; text-transform: uppercase; }
h2 { color: #4a1010; font-size: 14pt; margin: 16px 0 6px; border-left: 5px solid #8a1a1a; padding-left: 8px; }
h2.quebra { page-break-before: always; }
h3 { margin: 2px 0 3px; color: #3a1a0a; }
.intro { font-style: italic; color: #5a4632; }
.capa { height: 265mm; background: radial-gradient(circle at 50% 35%, #3a3f4a, #121418 70%); color: #e8dcc0;
  text-align: center; padding-top: 20mm; border: 6px double #8a7a5a; }
.capa h1 { font-size: 42pt; margin: 6px 0 0; letter-spacing: 2px; color: #f0e6cc; text-shadow: 0 0 12px #a01010; }
.capa h2 { border: none; color: #c9b38a; font-weight: normal; font-size: 13pt; margin-top: 4px; }
.capa .selo { font-size: 50pt; color: #b01818; }
.capa .colares img { width: 44px; margin: 10px 4px; }
.capa .mons { margin-top: 18px; display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; }
.capa .mons img { width: 150px; background: rgba(255,255,255,.04); border-radius: 8px; }
.capa .lema { font-style: italic; font-size: 14pt; margin-top: 22px; color: #e0c890; }
.capa .pe { font-size: 9pt; color: #9a8a6a; margin-top: 30px; }
.indice { font-size: 15pt; line-height: 2; list-style: none; padding-left: 10mm; }
.indice span { display: inline-block; width: 16mm; color: #8a1a1a; font-weight: bold; }
.slot { display: inline-flex; align-items: center; justify-content: center; width: 34px; height: 34px;
  background: #8b8b8b; border: 2px solid; border-color: #373737 #fff #fff #373737; vertical-align: middle; }
.slot img { width: 30px; height: 30px; }
.slot.grande { width: 52px; height: 52px; }
.slot.grande img { width: 46px; height: 46px; }
.slot.vazio { background: #8b8b8b; }
.slot.van { background: color-mix(in srgb, var(--c) 55%, #6b6b6b); }
.slot.van span { font: bold 9pt 'DejaVu Sans Mono', monospace; color: #fff; text-shadow: 1px 1px 0 #000; }
.chip { display: inline-flex; align-items: center; gap: 4px; margin-right: 6px; }
.chip .slot { width: 24px; height: 24px; } .chip .slot img { width: 20px; height: 20px; }
.chip .slot.van span { font-size: 6.5pt; }
.tab small { font-size: 7.5pt; line-height: 1.15; display: inline-block; }
.passos .passo { display: grid; grid-template-columns: 30px 64px 1fr; gap: 8px; align-items: center; margin: 10px 0;
  background: #f7efdc; border: 1px solid #c9b38a; padding: 8px; border-radius: 6px; }
.passo .n { font-size: 20pt; font-weight: bold; color: #8a1a1a; text-align: center; }
.escola { border: 2px solid var(--c1); border-radius: 8px; margin: 10px 0 12px; overflow: hidden; page-break-inside: avoid;
  background: #f7efdc; }
.etop { display: flex; gap: 12px; align-items: center; padding: 8px 10px;
  background: linear-gradient(90deg, var(--c1), var(--c2)); color: #f4ecd8; }
.etop h2 { color: #fff; border: none; padding: 0; margin: 0; font-size: 16pt; }
.etop .tit { font-weight: bold; color: var(--c3); } .etop .lema { font-style: italic; font-size: 9pt; }
.sig { display: grid; grid-template-columns: repeat(5, 9px); gap: 1px; padding: 4px; background: rgba(0,0,0,.35); }
.sig i { width: 9px; height: 9px; background: rgba(255,255,255,.08); } .sig i.on { background: var(--c3); }
.ecorpo { display: grid; grid-template-columns: 170px 1fr; gap: 10px; padding: 8px 10px; }
.npcs { display: flex; gap: 6px; } .npcs figure { margin: 0; text-align: center; font-size: 7.5pt; width: 80px; }
.npcs img { background: radial-gradient(#5a5f6a, #2a2d34); border-radius: 6px; padding: 4px; width: 80px; }
.etxt p { margin: 3px 0; } .k { color: #6a1a1a; }
.pecas { margin-top: 5px; display: flex; gap: 3px; }
.duas { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.box { background: #f7efdc; border: 1px solid #c9b38a; border-radius: 6px; padding: 8px; }
.tab { width: 100%; border-collapse: collapse; margin: 6px 0; font-size: 9.5pt; }
.tab th { background: #3a2a1a; color: #efe5cf; text-align: left; padding: 4px 6px; }
.tab td { border-bottom: 1px solid #c9b38a; padding: 2px 6px; vertical-align: middle; }
.bloco { page-break-inside: avoid; } .receitas.cont { margin-top: 8px; }
h2 { break-after: avoid; page-break-after: avoid; }
.tab tr { page-break-inside: avoid; }
.tox { text-align: center; color: #2a6a2a; font-weight: bold; }
.ings { display: flex; gap: 2px; flex-wrap: wrap; } .ings .slot { width: 28px; height: 28px; } .ings .slot img { width: 24px; height: 24px; }
.bombas, .runas, .emblemas { list-style: none; padding: 0; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.bombas li, .runas li { display: flex; gap: 8px; align-items: center; background: #f7efdc; padding: 4px 6px; border-radius: 6px; }
.bombas .slot.grande { width: 40px; height: 40px; } .bombas .slot.grande img { width: 34px; height: 34px; }
.emblemas li { display: flex; align-items: center; gap: 6px; }
.runa { font-size: 20pt; color: #1a6a9a; }
.receitas { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }
.receita { background: #f7efdc; border: 1px solid #c9b38a; border-radius: 6px; padding: 6px; page-break-inside: avoid; }
.rtit { font-weight: bold; color: #3a1a0a; font-size: 9.5pt; } .onde { font-size: 8pt; color: #7a5a3a; margin-bottom: 4px; }
.rlinha { display: flex; align-items: center; gap: 6px; }
.grade { display: grid; grid-template-columns: repeat(3, 34px); gap: 0; background: #c6c6c6; padding: 3px; border-radius: 3px; }
.livre { display: flex; flex-wrap: wrap; gap: 0; max-width: 108px; background: #c6c6c6; padding: 3px; border-radius: 3px; }
.seta { font-size: 18pt; color: #6a4a2a; } .res { position: relative; }
.qtd { position: absolute; right: 2px; bottom: 0; color: #fff; font: bold 10pt 'DejaVu Sans'; text-shadow: 1px 1px 0 #000; }
.leg { list-style: none; padding: 0; margin: 4px 0 0; font-size: 7.5pt; }
.leg li { display: flex; align-items: center; gap: 4px; margin: 1px 0; }
.leg .slot { width: 18px; height: 18px; border-width: 1px; } .leg .slot img { width: 16px; height: 16px; }
.leg .slot.van span { font-size: 5.5pt; }
.cat { border: 1px solid #8a6a4a; border-radius: 8px; margin: 8px 0; padding: 6px; background: #f7efdc; page-break-inside: avoid; }
.cattop { display: grid; grid-template-columns: 40px 1fr; gap: 6px; align-items: center; }
.cattop h2 { margin: 0; border: none; padding: 0; } .fraq { grid-column: 1 / 3; font-size: 8.5pt; margin-top: 3px; }
.mons2 { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 6px; }
.mon { display: flex; gap: 6px; align-items: center; font-size: 9pt; }
.mon img { width: 96px; background: radial-gradient(#4a4f5a, #1a1c22); border-radius: 6px; }
.hab { color: #6a5a3a; } .chefe { background: #6a0a0a; color: #fff; font-size: 7pt; padding: 1px 4px; border-radius: 3px; }
.mapa { width: 78%; font-size: 10px; fill: #3a2a1a; } .mapa .m { fill: #8a6a4a; }
.nota { background: #e8d8b8; border-left: 4px solid #8a6a4a; padding: 6px 8px; font-size: 9pt; }
.med { background: #f0e4f4; border: 1px solid #a07ab0; border-radius: 6px; padding: 8px; }
.aviso { background: #fff3d0; border-left: 4px solid #c08a1a; padding: 5px; }
.hud { background: #111; padding: 10px; border-radius: 4px; font: bold 11pt 'DejaVu Sans Mono', monospace; margin: 8px 0; }
.hud.mini { font-size: 9pt; padding: 6px; }
.hudt { background: #111; padding: 3px 6px; font: bold 9.5pt 'DejaVu Sans Mono'; border-radius: 3px; white-space: nowrap; }
.b { color: #55ffff; } .g { color: #55ff55; } .w { color: #fff; } .o { color: #ffaa00; } .r { color: #ff5555; } .y { color: #ffff55; }
.simb td { font-size: 10pt; }
pre { background: #1a1a1a; color: #e8dcc0; padding: 8px; border-radius: 4px; font-size: 9pt; }
"""


def main():
    os.makedirs(SAIDA, exist_ok=True)
    corpo = "".join([capa(), indice(), cap_inicio(), cap_escolas(), cap_combate(), cap_runas(), cap_alquimia(),
                     cap_receitas(), cap_bestiario(), cap_mundo(), cap_simbolos()])
    doc = f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Livro do Caçador</title><style>{CSS}</style></head><body>{corpo}</body></html>'
    arq = os.path.join(SAIDA, "Livro_do_Cacador.html")
    open(arq, "w", encoding="utf-8").write(doc)
    js = os.path.join(SAIDA, "_pdf.js")
    open(js, "w").write(
        "const { chromium } = require('playwright');\n(async () => {\n const b = await chromium.launch();\n"
        " const p = await b.newPage();\n await p.goto('file://' + process.argv[2]);\n"
        " await p.pdf({ path: process.argv[3], format: 'A4', printBackground: true,"
        " margin: { top: '12mm', bottom: '14mm', left: '12mm', right: '12mm' }, displayHeaderFooter: true,"
        " headerTemplate: '<span></span>', footerTemplate: '<div style=\"font-size:8px;width:100%;text-align:center;color:#7a5a3a\">"
        "Livro do Caçador · <span class=pageNumber></span></div>' });\n await b.close();\n})();\n")
    subprocess.run(["node", js, arq, PDF], check=True)
    os.remove(js)
    print("PDF:", PDF)


if __name__ == "__main__":
    main()
