#!/usr/bin/env python3
"""Desenha o mapa ilustrado de Ermeria a partir do próprio código do add-on.

As posições (capitais, fortalezas, Academia, povoados e estradas) são calculadas pelo mesmo
rede.js que o jogo usa, para um mundo com o ponto inicial em (0, 0). Em qualquer mundo o
desenho é o mesmo, só deslocado.

Uso: python3 ferramentas/mapa_ermeria.py [saida.png]
"""
import json
import math
import os
import random
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
from historia import NACOES, REINOS, MUNDO  # noqa: E402
from dados import ESCOLAS  # noqa: E402

TMP = os.path.join(RAIZ, "dist", "livro", "_rede")
L = 1750  # meia largura da área desenhada (blocos)

FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
FONTE_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONTE_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"


def fonte(arq, t):
    try:
        return ImageFont.truetype(arq, t)
    except Exception:
        return ImageFont.load_default()


def calcular():
    os.makedirs(TMP, exist_ok=True)
    dados = open(os.path.join(RAIZ, "SangueDePrata_BP", "scripts", "dados.js"), encoding="utf-8").read()
    open(os.path.join(TMP, "dados.mjs"), "w", encoding="utf-8").write(dados)
    rede = open(os.path.join(RAIZ, "src", "scripts", "rede.js"), encoding="utf-8").read().replace('"./dados.js"', '"./dados.mjs"')
    open(os.path.join(TMP, "rede.mjs"), "w", encoding="utf-8").write(rede)
    calc = """
import * as R from "./rede.mjs"; import fs from "fs";
const spawn = { x: 0, z: 0 }; const L = %d;
const ligs = new Map(); const vilas = [];
const c0 = R.celulaDe(-L, -L), c1 = R.celulaDe(L, L);
for (let i = c0.cx; i <= c1.cx; i++) for (let j = c0.cz; j <= c1.cz; j++) {
  for (const l of R.ligacoesPerto(i, j, spawn)) ligs.set(l.chave, l);
  const v = R.vilaValida(i, j, spawn); if (v) vilas.push({ ...v, regiao: R.regiaoDe(v.x, v.z, spawn) });
}
const estradas = [];
for (const l of ligs.values()) {
  const pts = [];
  for (const arr of R.rasterizar(l.pts, spawn).values()) for (const [x, z, t] of arr) if (t === "r") pts.push([x, z]);
  estradas.push(pts);
}
const regioes = [];
for (let x = -L; x <= L; x += 50) for (let z = -L; z <= L; z += 50) regioes.push([x, z, R.regiaoDe(x, z, spawn), R.nacaoDe(x, z, spawn) || ""]);
fs.writeFileSync(process.argv[2], JSON.stringify({
  estradas, vilas, regioes, forts: R.fortalezas(spawn), caps: R.capitais(spawn), academia: R.posAcademia(spawn),
}));
""" % L
    open(os.path.join(TMP, "calc.mjs"), "w").write(calc)
    saida = os.path.join(TMP, "mapa.json")
    subprocess.run(["node", os.path.join(TMP, "calc.mjs"), saida], check=True)
    return json.load(open(saida))


PAPEL = (226, 208, 170)
TINTA = (64, 42, 26)
CORES_REGIAO = {
    "gelo": (232, 236, 238), "deserto": (232, 200, 130), "pantano": (150, 156, 110), "costa": (190, 196, 180),
    "floresta": (150, 176, 110), "campo": (200, 206, 140),
}


def desenhar(saida, W=1800):
    d = calcular()
    H = W
    M = 70
    S = (W - 2 * M) / (2 * L)

    def P(x, z):
        return (M + (x + L) * S, M + (z + L) * S)

    img = Image.new("RGB", (W, H), PAPEL)
    rnd = random.Random(7)
    # manchas de papel envelhecido
    tex = Image.new("L", (W, H), 0)
    td = ImageDraw.Draw(tex)
    for _ in range(900):
        x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.randrange(8, 60)
        td.ellipse((x - r, y - r, x + r, y + r), fill=rnd.randrange(8, 26))
    tex = tex.filter(ImageFilter.GaussianBlur(14))
    img = Image.composite(Image.new("RGB", (W, H), (196, 172, 128)), img, tex)

    # regiões (aquarela)
    reg = Image.new("RGB", (W, H), PAPEL)
    rd = ImageDraw.Draw(reg)
    passo = 50 * S
    for x, z, r, n in d["regioes"]:
        cx, cy = P(x, z)
        c = CORES_REGIAO.get(r, PAPEL)
        rd.rectangle((cx - passo / 2 - 1, cy - passo / 2 - 1, cx + passo / 2 + 1, cy + passo / 2 + 1), fill=c)
    reg = reg.filter(ImageFilter.GaussianBlur(18))
    mascara = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mascara).rectangle((M, M, W - M, H - M), fill=150)
    img = Image.composite(reg, img, mascara)
    dr = ImageDraw.Draw(img)

    # fronteiras das nações (linhas tracejadas a partir da Encruzilhada)
    for k in range(4):
        ang = 0.4 + 3 * math.pi / 8 + k * math.pi / 2 + math.pi / 4
        for t in range(220, L * 2, 40):
            a = P(math.cos(ang) * t, math.sin(ang) * t)
            b = P(math.cos(ang) * (t + 22), math.sin(ang) * (t + 22))
            if M < a[0] < W - M and M < a[1] < H - M and M < b[0] < W - M and M < b[1] < H - M:
                dr.line([a, b], fill=(120, 40, 30), width=3)
    cx0, cy0 = P(0, 0)
    dr.ellipse((cx0 - 200 * S, cy0 - 200 * S, cx0 + 200 * S, cy0 + 200 * S), outline=(120, 40, 30), width=2)

    # pequenos desenhos de paisagem
    for x, z, r, n in d["regioes"]:
        if rnd.random() > 0.22:
            continue
        cx, cy = P(x + rnd.uniform(-20, 20), z + rnd.uniform(-20, 20))
        if r == "gelo":
            h = rnd.uniform(10, 18)
            dr.polygon([(cx - h, cy + h * 0.6), (cx, cy - h), (cx + h, cy + h * 0.6)], fill=(170, 170, 176), outline=TINTA)
            dr.polygon([(cx - h * 0.35, cy - h * 0.3), (cx, cy - h), (cx + h * 0.35, cy - h * 0.3)], fill=(250, 250, 252))
        elif r == "floresta":
            for dx in (-7, 0, 7):
                dr.ellipse((cx + dx - 6, cy - 12, cx + dx + 6, cy), fill=(70, 110, 60), outline=TINTA)
                dr.line([(cx + dx, cy), (cx + dx, cy + 5)], fill=TINTA, width=2)
        elif r == "deserto":
            dr.arc((cx - 14, cy - 6, cx + 14, cy + 10), 200, 340, fill=(150, 110, 60), width=2)
            dr.arc((cx - 4, cy - 2, cx + 22, cy + 14), 200, 340, fill=(150, 110, 60), width=2)
        elif r == "pantano":
            for dx in (-6, -2, 3, 7):
                dr.line([(cx + dx, cy + 6), (cx + dx + rnd.uniform(-2, 2), cy - 6)], fill=(60, 80, 50), width=2)
            dr.line([(cx - 10, cy + 7), (cx + 12, cy + 7)], fill=(70, 90, 110), width=2)
        elif r == "costa":
            for k in range(2):
                dr.arc((cx - 10 + k * 10, cy - 4, cx + k * 10, cy + 6), 180, 360, fill=(60, 90, 120), width=2)
        elif r == "campo":
            dr.rectangle((cx - 9, cy - 5, cx + 9, cy + 5), outline=(130, 120, 60))
            dr.line([(cx - 9, cy), (cx + 9, cy)], fill=(130, 120, 60))

    # estradas
    for pts in d["estradas"]:
        for x, z in pts[::3]:
            if abs(x) <= L and abs(z) <= L:
                a, b = P(x, z)
                dr.rectangle((a - 1.2, b - 1.2, a + 1.2, b + 1.2), fill=(120, 80, 45))

    f_peq = fonte(FONTE, 15)
    f_med = fonte(FONTE_B, 19)
    f_cap = fonte(FONTE_B, 26)
    f_it = fonte(FONTE_I, 17)

    def rotulo(x, y, t, f, cor=TINTA, fundo=True):
        bb = dr.textbbox((0, 0), t, font=f)
        w, h = bb[2] - bb[0], bb[3] - bb[1]
        x = max(M + w / 2 + 14, min(W - M - w / 2 - 14, x))
        if fundo:
            dr.rounded_rectangle((x - w / 2 - 5, y - 3, x + w / 2 + 5, y + h + 6), 5, fill=(236, 222, 190), outline=(150, 120, 80))
        dr.text((x - w / 2, y), t, font=f, fill=cor)

    # povoados
    for v in d["vilas"]:
        if abs(v["x"]) > L or abs(v["z"]) > L:
            continue
        a, b = P(v["x"], v["z"])
        dr.polygon([(a - 6, b), (a, b - 7), (a + 6, b)], fill=(150, 60, 40))
        dr.rectangle((a - 5, b, a + 5, b + 6), fill=(200, 180, 140), outline=TINTA)

    # fortalezas das escolas
    for f in d["forts"]:
        esc = next(e for e in ESCOLAS if e["id"] == f["id"])
        a, b = P(f["x"], f["z"])
        cor = esc["cores"][2]
        if esc["fortaleza"].get("montanha"):
            dr.polygon([(a - 30, b + 18), (a, b - 30), (a + 30, b + 18)], fill=(140, 140, 146), outline=TINTA)
            dr.polygon([(a - 11, b - 12), (a, b - 30), (a + 11, b - 12)], fill=(250, 250, 252))
        dr.rectangle((a - 9, b - 10, a + 9, b + 8), fill=cor, outline=TINTA, width=2)
        for k in (-9, -3, 3):
            dr.rectangle((a + k, b - 15, a + k + 5, b - 10), fill=cor, outline=TINTA)
        rotulo(a, b + 14, esc["fortaleza"]["nome"], f_peq)

    # Academia
    ac = d["academia"]
    a, b = P(ac["x"], ac["z"])
    dr.rectangle((a - 6, b - 26, a + 6, b + 8), fill=(220, 220, 214), outline=TINTA, width=2)
    dr.polygon([(a - 9, b - 26), (a, b - 44), (a + 9, b - 26)], fill=(100, 40, 150), outline=TINTA)
    dr.ellipse((a - 3, b - 52, a + 3, b - 46), fill=(200, 160, 255))
    rotulo(a, b + 14, "Academia da Lua Violeta", f_med, (80, 30, 110))

    # capitais
    for c in d["caps"]:
        n = next(x for x in NACOES if x["id"] == c["id"])
        a, b = P(c["x"], c["z"])
        c1 = tuple(int(n["cores"][0][i:i + 2], 16) for i in (1, 3, 5))
        c2 = tuple(int(n["cores"][1][i:i + 2], 16) for i in (1, 3, 5))
        dr.rectangle((a - 26, b - 16, a + 26, b + 16), fill=(180, 176, 166), outline=TINTA, width=2)
        for k in range(-26, 26, 8):
            dr.rectangle((a + k, b - 22, a + k + 4, b - 16), fill=(180, 176, 166), outline=TINTA)
        dr.rectangle((a - 9, b - 34, a + 9, b + 4), fill=c1, outline=TINTA, width=2)
        dr.polygon([(a - 10, b - 34), (a, b - 50), (a + 10, b - 34)], fill=c2, outline=TINTA)
        dr.line([(a, b - 50), (a, b - 62)], fill=TINTA, width=2)
        dr.polygon([(a, b - 62), (a + 14, b - 58), (a, b - 54)], fill=c1)
        rotulo(a, b + 22, n["capital"], f_cap)
        rotulo(a, b + 58, n["governante"], f_it)

    # Encruzilhada
    a, b = P(0, 0)
    for ang in range(0, 360, 45):
        r = 26 if ang % 90 == 0 else 14
        x2 = a + math.sin(math.radians(ang)) * r
        y2 = b - math.cos(math.radians(ang)) * r
        dr.line([(a, b), (x2, y2)], fill=(120, 40, 30), width=3)
    dr.ellipse((a - 6, b - 6, a + 6, b + 6), fill=(236, 222, 190), outline=(120, 40, 30), width=2)
    rotulo(a, b + 30, "A Encruzilhada", f_med, (120, 40, 30))

    # nomes das nações em grande
    f_nacao = fonte(FONTE_B, 44)
    for c in d["caps"]:
        n = next(x for x in NACOES if x["id"] == c["id"])
        ang = math.atan2(c["z"], c["x"])
        t = 950
        a, b = P(math.cos(ang) * t, math.sin(ang) * t)
        txt = n["nome"].split(" de ")[-1].upper()
        bb = dr.textbbox((0, 0), txt, font=f_nacao)
        dr.text((a - (bb[2] - bb[0]) / 2, b - 22), txt, font=f_nacao, fill=(120, 60, 40))

    # moldura, título e rosa dos ventos
    dr.rectangle((M - 8, M - 8, W - M + 8, H - M + 8), outline=TINTA, width=4)
    dr.rectangle((M - 16, M - 16, W - M + 16, H - M + 16), outline=TINTA, width=2)
    f_tit = fonte(FONTE_B, 54)
    rotulo(W / 2, 4, f"{MUNDO['nome']}", f_tit)
    rx, ry = W - M - 90, M + 100
    for ang, letra in ((0, "N"), (90, "L"), (180, "S"), (270, "O")):
        x2 = rx + math.sin(math.radians(ang)) * 60
        y2 = ry - math.cos(math.radians(ang)) * 60
        dr.polygon([(rx, ry), (x2 + math.cos(math.radians(ang)) * 8, y2 + math.sin(math.radians(ang)) * 8),
                    (x2, y2), (x2 - math.cos(math.radians(ang)) * 8, y2 - math.sin(math.radians(ang)) * 8)],
                   fill=(120, 40, 30) if ang == 0 else TINTA)
        lx = rx + math.sin(math.radians(ang)) * 80
        ly = ry - math.cos(math.radians(ang)) * 80
        dr.text((lx - 8, ly - 12), letra, font=f_med, fill=TINTA)
    # escala
    bx, by = M + 30, H - M - 50
    dr.rectangle((bx, by, bx + 500 * S, by + 10), outline=TINTA, width=2)
    dr.rectangle((bx, by, bx + 250 * S, by + 10), fill=TINTA)
    dr.text((bx, by + 14), "500 blocos", font=f_peq, fill=TINTA)
    # legenda dos reinos além do véu
    lx, ly = M + 30, M + 30
    dr.rounded_rectangle((lx, ly, lx + 430, ly + 150), 8, fill=(236, 222, 190), outline=(100, 40, 150), width=2)
    dr.text((lx + 14, ly + 10), "Além do véu (pelo Portal Violeta)", font=f_med, fill=(80, 30, 110))
    for i, r in enumerate(REINOS):
        dr.text((lx + 20, ly + 44 + i * 32), f"• {r['nome']}", font=f_it, fill=(80, 30, 110))
    img.save(saida)
    return saida


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "previews", "mapa", "mapa_ermeria.png")
    print(desenhar(out))
