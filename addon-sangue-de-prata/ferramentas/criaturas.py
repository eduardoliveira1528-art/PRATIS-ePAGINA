#!/usr/bin/env python3
"""Criaturas articuladas: os 26 monstros que não são dracônicos.

Cada espécie tem esqueleto próprio (quadril, tronco, pescoço, cabeça com mandíbula, braço, antebraço e
mão, coxa, canela e pé — ou pernas de inseto em três partes, cauda em segmentos, asas com dedos) e
peças recortadas por transparência: cabelos, trapos, mantos, barbatanas, membranas, chamas e orelhas.
A textura é pintada com o dobro da resolução (2 px por unidade) com sombra, pelos, escamas, placas,
rachaduras e runas.

Convenções iguais às de dragoes.py: frente = -z, cima = +y, lado direito = -x ("_r").
"""
import math
import random

from PIL import Image

from dragoes import Geo, S, _faces, preview as _preview_geo
from modelos import hex_rgb, mix, mul


# ---------------------------------------------------------------------------
# montagem
# ---------------------------------------------------------------------------

def _lado(nome, s):
    return nome + ("_r" if s < 0 else "_l")


class C:
    """Atalhos de montagem com escala: posições em meia unidade, tamanhos inteiros."""

    def __init__(self, g, k):
        self.g = g
        self.k = k

    def p(self, v):
        return round(v * self.k * 2) / 2

    def P(self, *vs):
        return [self.p(v) for v in vs]

    def tam(self, v):
        if v == 0:
            return 0
        return max(1, int(round(v * self.k)))

    def osso(self, nome, pai, piv, rot=None):
        return self.g.osso(nome, pai, self.P(*piv), rot)

    def bx(self, osso, centro, s, papel, rot=None, piv=None, base=True, forma=None, **kw):
        """Caixa centrada em x e z; em y começa em centro[1] (base=True) ou é centrada (base=False)."""
        w, h, d = (self.tam(v) for v in s)
        cx, cy, cz = self.P(*centro)
        oy = cy if base else cy - h / 2
        o = [cx - w / 2, oy, cz - d / 2]
        cb = self.g.cubo(osso, o, [w, h, d], papel, rot=rot, piv=self.P(*piv) if piv else (None if not rot else [cx, cy, cz]),
                         **kw)
        if forma:
            _aplicar_forma(cb, forma)
        return cb

    def plano(self, osso, centro, s, papel, forma=None, rot=None, piv=None, base=True, **kw):
        return self.bx(osso, centro, s, papel, rot=rot, piv=piv, base=base, forma=forma, **kw)


def _aplicar_forma(cb, forma):
    """forma(u, v) -> bool em coordenadas normalizadas do plano (v = 0 embaixo, 1 em cima)."""
    ox, oy, oz = cb["origin"]
    w, h, d = cb["size"]

    def m(x, y, z):
        if d == 0 or (w and h and min(w, h, d) == d):
            u, v = (x - ox) / max(w, 1e-6), (y - oy) / max(h, 1e-6)
        elif w == 0 or min(w, h, d) == w:
            u, v = (z - oz) / max(d, 1e-6), (y - oy) / max(h, 1e-6)
        else:
            u, v = (x - ox) / max(w, 1e-6), 1 - (z - oz) / max(d, 1e-6)
        return forma(min(1, max(0, u)), min(1, max(0, v)))
    cb["mascara"] = m


# --- formas de recorte -------------------------------------------------------

def f_trapo(seed, dentes=7, fundo=0.38, furos=2):
    rnd = random.Random(seed)
    pts = [rnd.uniform(0, fundo) for _ in range(dentes + 1)]
    buracos = [(rnd.uniform(0.15, 0.85), rnd.uniform(0.4, 0.8), rnd.uniform(0.04, 0.08)) for _ in range(furos)]

    def f(u, v):
        x = u * dentes
        i = min(dentes - 1, int(x))
        t = x - i
        tri = 1 - abs(t - 0.5) * 2  # dente em V
        lim = pts[i] * (1 - t) + pts[i + 1] * t + tri * fundo * 0.35
        if v < lim:
            return False
        for (bu, bv, br) in buracos:
            if (u - bu) ** 2 + (v - bv) ** 2 * 0.5 < br * br:
                return False
        return True
    return f


def f_cabelo(seed, fios=9, fundo=0.45):
    rnd = random.Random(seed)
    pontas = [rnd.uniform(0, fundo) for _ in range(fios)]

    def f(u, v):
        i = min(fios - 1, int(u * fios))
        t = u * fios - i
        return v >= pontas[i] + abs(t - 0.5) * 0.12
    return f


def f_chama(seed, linguas=3):
    rnd = random.Random(seed)
    fases = [rnd.uniform(0, 6) for _ in range(linguas)]

    def f(u, v):
        x = u * linguas
        i = min(linguas - 1, int(x))
        t = x - i
        largura = 0.5 * (1 - v ** 1.3) * (0.82 + 0.18 * math.sin(v * 11 + fases[i]))
        return abs(t - 0.5) < largura + 0.04
    return f


def f_barbatana(raios=5, alta=1.0):
    def f(u, v):
        # perfil: alta na frente (u=0), baixa atrás; borda de cima recortada entre os raios
        topo = alta * (1 - 0.55 * u)
        r = u * raios
        cava = 0.12 * abs(math.sin(r * math.pi))
        return v <= topo - cava
    return f


def f_triangulo(base_larga=True):
    def f(u, v):
        return abs(u - 0.5) * 2 <= (1 - v) if base_larga else abs(u - 0.5) * 2 <= v
    return f


def f_folha_orelha():
    def f(u, v):
        return abs(u - 0.5) * 2 <= (1 - v) ** 0.8 * 0.95 + 0.05
    return f


def f_membrana(gomos=3):
    def f(u, v):
        return v >= 0.22 * abs(math.sin(u * math.pi * gomos))
    return f


def f_pena(n=6):
    def f(u, v):
        r = u * n
        return v >= 0.16 * abs(math.sin(r * math.pi)) * (1 + 0.6 * (1 - u))
    return f


# ---------------------------------------------------------------------------
# partes do corpo
# ---------------------------------------------------------------------------

def pernas(c, H):
    """Pernas (plantígradas ou digitígradas). Devolve a altura do quadril."""
    lw = H.get("perna_l", 3)
    a, b = H["coxa"], H["canela"]
    meta = H.get("meta", 0)
    ph, pl = H.get("pe", (2, 5))
    hx = H.get("afast", 2.2)
    rp = H.get("r_perna", "pele")
    rp2 = H.get("r_canela", rp)
    if meta:
        a1, a2, a3 = 28, 34, 12
        yq = a * math.cos(math.radians(a1)) + b * math.cos(math.radians(a2)) + meta * math.cos(math.radians(a3)) + ph
        rots = ([-a1, 0, 0], [a1 + a2, 0, 0], [-(a2 + a3), 0, 0], [a3, 0, 0])
    else:
        yq = a + b + ph
        rots = ([0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0])
    for s in (-1, 1):
        x = hx * s
        c.osso(_lado("coxa", s), "raiz", (x, yq, 0), rots[0])
        c.bx(_lado("coxa", s), (x, yq - a - 0.5, 0), (lw + 0.6, a + 1.5, lw + 0.8), rp)
        y = yq - a
        c.osso(_lado("canela", s), _lado("coxa", s), (x, y, 0), rots[1])
        c.bx(_lado("canela", s), (x, y - b, 0), (lw, b + 0.5, lw), rp2)
        y -= b
        if meta:
            c.osso(_lado("pe", s), _lado("canela", s), (x, y, 0), rots[2])
            c.bx(_lado("pe", s), (x, y - meta, 0), (lw - 0.6, meta + 0.5, lw - 0.6), rp2)
            y -= meta
            c.osso(_lado("dedos", s), _lado("pe", s), (x, y, 0), rots[3])
            c.bx(_lado("dedos", s), (x, y - ph, -pl / 2 + 0.5), (lw + 0.4, ph, pl), rp2)
            for k in (-1, 0, 1):
                c.bx(_lado("dedos", s), (x + k * lw * 0.33, y - ph, -pl + 0.5), (0.6, 1, 2), "garra",
                     rot=[30, 0, 0], piv=(x, y - ph, -pl + 0.5))
        else:
            c.osso(_lado("pe", s), _lado("canela", s), (x, y, 0))
            c.bx(_lado("pe", s), (x, 0, -pl / 2 + lw / 2), (lw + 0.4, ph, pl), H.get("r_pe", rp2))
            if H.get("garras_pe"):
                for k in (-1, 1):
                    c.bx(_lado("pe", s), (x + k * lw * 0.3, 0, -pl + lw / 2 - 0.5), (0.6, 1, 2), "garra")
    return yq


def tronco(c, H, yq):
    """Quadril e tronco. Devolve (y do ombro, y do topo, profundidade)."""
    cw, ch, cd = H.get("cintura", (H["tronco"][0] - 1, 4, H["tronco"][2]))
    tw, th, td = H["tronco"]
    c.osso("quadril", "raiz", (0, yq, 0))
    c.bx("quadril", (0, yq - 2, 0), (cw, ch, cd), H.get("r_cintura", H.get("r_tronco", "pele")))
    yb = yq - 2 + ch - 1
    c.osso("torso", "quadril", (0, yb, 0), [H.get("curv", 0), 0, 0])
    c.bx("torso", (0, yb, 0), (tw, th, td), H.get("r_tronco", "pele"),
         faces={"frente": H.get("r_peito", H.get("r_tronco", "pele"))})
    return yb + th - 1.5, yb + th, td


def bracos(c, H, yo, tw, comp=0):
    """Braço, antebraço e mão; comp compensa a inclinação do tronco para o braço pender."""
    aw = H.get("braco_l", 3)
    a, b = H["braco"]
    mao = H.get("mao", 3)
    ra = H.get("r_braco", "pele")
    rb = H.get("r_antebraco", ra)
    for s in (-1, 1):
        x = (tw / 2 + aw / 2 - 0.3) * s
        c.osso(_lado("braco", s), "torso", (x, yo, 0), [-comp, 0, 7 * -s])
        c.bx(_lado("braco", s), (x, yo - a + 1, 0), (aw + 0.4, a + 1, aw + 0.4), ra)
        y = yo - a + 1
        c.osso(_lado("antebraco", s), _lado("braco", s), (x, y, 0), [-14, 0, 0])
        c.bx(_lado("antebraco", s), (x, y - b, 0), (aw, b + 0.5, aw), rb)
        y -= b
        c.osso(_lado("mao", s), _lado("antebraco", s), (x, y, 0))
        c.bx(_lado("mao", s), (x, y - mao, 0), (aw + 0.3, mao, aw - 0.4 if aw > 2 else aw), H.get("r_mao", rb))
        g = H.get("garras", 0)
        if g:
            for k in (-1, 0, 1):
                c.bx(_lado("mao", s), (x + k * aw * 0.3, y - mao - g + 0.5, -aw * 0.15), (0.6, g, 0.8), "garra",
                     rot=[-18, 0, 0], piv=(x, y - mao, 0))
    return aw


def pescoco(c, yt, comp, h=1.5, larg=3, papel="pele", z=0):
    c.osso("pescoco", "torso", (0, yt - 1, z), [-comp * 0.7, 0, 0])
    c.bx("pescoco", (0, yt - 1.5, z), (larg, h + 1.5, larg), papel)
    return yt + h - 1


def cauda(c, pai, piv, n, seg, larg, papel, curva=10, afina=0.82, ponta=None):
    x, y, z = piv
    nomes = []
    w = larg
    for i in range(n):
        nome = f"cauda{i}"
        c.osso(nome, pai if i == 0 else f"cauda{i - 1}", (x, y, z), [curva if i == 0 else curva * 0.4, 0, 0])
        c.bx(nome, (x, y - w / 2, z + seg / 2), (w, w, seg + 0.5), papel)
        nomes.append(nome)
        z += seg
        w = max(1, w * afina)
    if ponta:
        ponta(nomes[-1], (x, y, z), w)
    return nomes


def manto_saia(c, pai, y_topo, comp, raio, n, papel, seed, alt_frente=None, larg=None):
    """Saia/manto de painéis recortados pendurados em volta da cintura, cada um em um osso (tremula)."""
    for i in range(n):
        ang = 2 * math.pi * (i + 0.5) / n
        x, z = math.sin(ang) * raio, -math.cos(ang) * raio
        nome = f"trapo{i}"
        c.osso(nome, pai, (x, y_topo, z), [0, 0, 0])
        L = larg or (2 * math.pi * raio / n + 1.2)
        h = comp if alt_frente is None else alt_frente + (comp - alt_frente) * (1 - math.cos(ang)) / 2
        cb = c.plano(nome, (x, y_topo - h, z), (L, h, 0), papel, forma=f_trapo(seed * 31 + i),
                     rot=[0, -math.degrees(ang), 0], piv=(x, y_topo, z))
        cb["t"] = i / n


# ---------------------------------------------------------------------------
# cabeças
# ---------------------------------------------------------------------------

def cab_humana(c, y, z, w=7, h=8, d=7, pele="pele", cab=None, olho="olho", boca=True, orelhas=None, nariz=True,
               mand=False):
    c.osso("cabeca", "pescoco", (0, y, z))
    c.bx("cabeca", (0, y, z), (w, h, d), pele, faces={"topo": cab or pele, "tras": cab or pele})
    yo = y + h * 0.52
    for s in (-1, 1):
        c.bx("cabeca", (s * w * 0.22, yo, z - d / 2 - 0.05), (1.6, 1, 0), olho)
    if nariz:
        c.bx("cabeca", (0, y + h * 0.3, z - d / 2 - 0.4), (1, 2, 1), pele)
    if mand:
        c.osso("mandibula", "cabeca", (0, y + 1.5, z + d / 2 - 1), [8, 0, 0])
        c.bx("mandibula", (0, y - 1, z - 0.5), (w - 1.5, 2.5, d - 1), pele, faces={"topo": "boca"})
        for s in (-1, 1):
            c.bx("mandibula", (s * w * 0.25, y + 1.5, z - d / 2 + 1.2), (0.6, 1, 0.6), "dente")
    elif boca:
        c.bx("cabeca", (0, y + h * 0.15, z - d / 2 - 0.05), (w * 0.4, 0.6, 0), "boca")
    if orelhas:
        for s in (-1, 1):
            c.osso(_lado("orelha", s), "cabeca", (s * w / 2, y + h * 0.6, z), [0, 0, 0])
            c.plano(_lado("orelha", s), (s * (w / 2 + orelhas[0] / 2 - 0.5), y + h * 0.45, z + 0.5),
                    (orelhas[0], orelhas[1], 0), pele, forma=f_folha_orelha(),
                    rot=[0, -70 * s, -20 * s], piv=(s * w / 2, y + h * 0.6, z))
    return y + h


def cab_focinho(c, y, z, w, h, d, foc, papel="pelo", olho="olho", orelhas=(3, 4), juba=False):
    """Cabeça de fera: crânio, focinho com nariz, mandíbula que abre e orelhas em pé."""
    c.osso("cabeca", "pescoco", (0, y + h / 2, z))
    c.bx("cabeca", (0, y, z), (w, h, d), papel)
    fw, fh, fd = foc
    zf = z - d / 2 - fd / 2 + 0.5
    c.bx("cabeca", (0, y + 1.5, zf), (fw, fh - 1, fd), papel, faces={"baixo": "boca"})
    c.bx("cabeca", (0, y + fh + 0.3, zf - fd / 2 + 0.6), (fw - 1, 1, 1.2), "nariz")
    for s in (-1, 1):
        c.bx("cabeca", (s * w * 0.28, y + h * 0.58, z - d / 2 - 0.05), (1.5, 1, 0), olho)
        c.bx("cabeca", (s * w * 0.28, y + h * 0.72, z - d / 2 - 0.3), (2, 1, 1), papel)  # sobrancelha
        c.bx("cabeca", (s * (fw / 2 - 0.6), y + 0.7, zf - fd / 2 + 0.8), (0.6, 1.2, 0.6), "dente")
    c.osso("mandibula", "cabeca", (0, y + 1, z - d / 2 + 1), [6, 0, 0])
    c.bx("mandibula", (0, y - 0.5, zf + 0.5), (fw - 0.6, 1.5, fd - 0.5), papel, faces={"topo": "boca"})
    c.bx("mandibula", (0, y - 0.5, z - d / 2 + 1), (w - 2, 1.5, 2.5), papel)
    if orelhas:
        for s in (-1, 1):
            nome = _lado("orelha", s)
            c.osso(nome, "cabeca", (s * w * 0.32, y + h, z + d * 0.15), [-10, 0, 14 * -s])
            c.bx(nome, (s * w * 0.32, y + h - 0.5, z + d * 0.15), (orelhas[0], orelhas[1], 1), papel,
                 forma=f_triangulo(), faces={"frente": "boca"})
    if juba:
        for i, (ang, cx) in enumerate(((-35, -w * 0.4), (0, 0), (35, w * 0.4))):
            c.plano("cabeca", (cx, y - 2, z + d / 2 - 0.5), (w * 0.6, h + 3, 0), papel, forma=f_cabelo(7 + i, 6, 0.35),
                    rot=[20, ang, 0], piv=(cx, y + h, z + d / 2))
    return y + h


# ---------------------------------------------------------------------------
# espécies
# ---------------------------------------------------------------------------

def sp_afogador(c):
    H = dict(coxa=6, canela=6, pe=(1.5, 6), perna_l=2.6, afast=2, tronco=(8, 10, 5), cintura=(7, 4, 4.5), curv=26,
             braco=(7, 7), braco_l=2.4, mao=2.5, garras=3, r_tronco="escama", r_perna="escama", r_braco="escama",
             r_peito="ventre", r_cintura="trapo", garras_pe=True)
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 8, comp=20)
    # barbatana dorsal (plano recortado com raios) e barbatanas nos antebraços
    c.plano("torso", (0, yt - 9, 2.6), (0, 9, 9), "nadadeira", forma=f_barbatana(6), rot=[-10, 0, 0],
            piv=(0, yt - 9, 2.6))
    for s in (-1, 1):
        x = (4 + 1.2 - 0.3) * s
        c.plano(_lado("antebraco", s), (x + s * 1.2, yo - 13.5, 2.5), (0, 6, 4), "nadadeira", forma=f_barbatana(4),
                rot=[0, 0, 0])
    yp = pescoco(c, yt, 26, 1, 4, "escama", z=-1)
    # cabeça de peixe: larga e achatada, boca enorme, olhos saltados nas laterais e guelras
    c.osso("cabeca", "pescoco", (0, yp, -1), [-14, 0, 0])
    c.bx("cabeca", (0, yp + 1, -2.5), (9, 5, 8), "escama", faces={"baixo": "ventre"})
    c.bx("cabeca", (0, yp + 5.5, -1.5), (6, 2, 6), "escama")
    for s in (-1, 1):
        c.bx("cabeca", (s * 4.6, yp + 4, -4), (1.6, 2.4, 2.4), "olho_peixe", base=False)
        for k in range(3):
            c.bx("cabeca", (s * 4.55, yp + 2, -0.5 + k * 1.3), (0, 2, 0.6), "boca")
        c.plano("cabeca", (s * 4.6, yp + 3, 1.5), (0, 4, 3), "nadadeira", forma=f_barbatana(3), rot=[0, 0, -20 * s],
                piv=(s * 4.6, yp + 3, 1.5))
    c.bx("cabeca", (0, yp + 1, -6.6), (8, 1, 0.2), "boca")
    for k in range(-3, 4):
        c.bx("cabeca", (k * 1.1, yp + 0.3, -6.4), (0.6, 1, 0.4), "dente")
    c.osso("mandibula", "cabeca", (0, yp + 1, 0), [14, 0, 0])
    c.bx("mandibula", (0, yp - 0.8, -2.8), (8.4, 2, 8), "escama", faces={"topo": "boca", "baixo": "ventre"})
    for k in range(-3, 4):
        c.bx("mandibula", (k * 1.1, yp + 1.2, -6.4), (0.6, 1, 0.4), "dente")
    return {"vivo_extra": {}}


def sp_devorador(c):
    H = dict(coxa=8, canela=8, pe=(2, 6), perna_l=2.6, afast=2.2, tronco=(8, 11, 5), cintura=(6, 4, 4), curv=32,
             braco=(10, 10), braco_l=2.4, mao=3, garras=5, r_tronco="pele", r_perna="pele", r_peito="costelas",
             r_cintura="trapo", garras_pe=True)
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 8, comp=24)
    # espinha saltada nas costas
    for i in range(5):
        c.bx("torso", (0, yt - 2.5 - i * 2, 2.6), (1.4, 1.2, 1), "osso")
    # tanga esfarrapada
    for s in (-1, 1, 0):
        c.osso(f"tanga{s + 1}", "quadril", (s * 2, yq + 1, -2.4 if s == 0 else 0))
        c.plano(f"tanga{s + 1}", (s * 2, yq - 6, -2.4 if s == 0 else 2.4), (4, 7, 0), "trapo",
                forma=f_trapo(40 + s, 5, 0.4))
    yp = pescoco(c, yt, 32, 1.5, 3, "pele", z=-1)
    cab_humana(c, yp, -2, 7, 8, 7, pele="pele", cab="pele", olho="olho", boca=False, mand=True, nariz=False,
               orelhas=(3, 4))
    c.g.ossos["cabeca"]["rotation"] = [-20, 0, 0]
    # cabelo ralo e comprido caindo dos lados
    for i, (x, ang) in enumerate(((-3, 18), (3, -18), (0, 0))):
        c.plano("cabeca", (x, yp - 6, 1.6 if i < 2 else 1.6), (5, 14, 0), "cabelo", forma=f_cabelo(70 + i, 7, 0.4),
                rot=[8, ang, 0], piv=(x, yp + 8, 1.6))
    return {}


def sp_lobisomem(c):
    H = dict(coxa=7, canela=6, meta=6, pe=(1.5, 5), perna_l=3.6, afast=2.8, tronco=(12, 12, 7), cintura=(9, 4, 6),
             curv=24, braco=(9, 9), braco_l=3.6, mao=3, garras=4, r_tronco="pelo", r_perna="pelo", r_braco="pelo",
             r_peito="pelo_claro", r_cintura="pelo")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 12, comp=18)
    # ombros largos e juba
    for s in (-1, 1):
        c.bx("torso", (s * 5, yt - 4.5, 0), (5, 5, 7.5), "pelo")
    for i, ang in enumerate((-50, -15, 15, 50)):
        c.plano("torso", (math.sin(math.radians(ang)) * 4, yt - 9, 3.7 + 0.2 * i), (6, 11, 0), "pelo",
                forma=f_cabelo(10 + i, 6, 0.4), rot=[16, ang, 0], piv=(math.sin(math.radians(ang)) * 4, yt + 1, 3.7))
    yp = pescoco(c, yt, 24, 1.5, 5, "pelo", z=-1.5)
    cab_focinho(c, yp - 0.5, -2.5, 7, 7, 7, (4, 4, 5), "pelo", orelhas=(2.5, 4.5))
    c.g.ossos["cabeca"]["rotation"] = [-10, 0, 0]
    cauda(c, "quadril", (0, yq + 0.5, 2.5), 4, 3, 3, "pelo", curva=-18, afina=0.9)
    return {}


def sp_harpia(c):
    H = dict(coxa=4, canela=3, meta=3, pe=(1, 3), perna_l=2, afast=1.6, tronco=(6, 7, 4), cintura=(5, 3, 3.5), curv=10,
             braco=(6, 6), braco_l=2, mao=2, garras=2, r_tronco="pena", r_perna="escama_pe", r_braco="pena",
             r_peito="pele", r_cintura="pena")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 6, comp=8)
    # asas presas aos braços: três camadas de penas recortadas em cada lado
    for s in (-1, 1):
        x0 = (3 + 1 - 0.3) * s
        for k, (osso, y0, comp, larg) in enumerate(((_lado("braco", s), yo + 1, 7, 9),
                                                     (_lado("antebraco", s), yo - 6, 7, 11),
                                                     (_lado("mao", s), yo - 12, 3, 12))):
            c.plano(osso, (x0 + s * 0.2, y0 - comp, 1 + larg / 2), (0, comp + 0.5, larg), "pena_asa",
                    forma=f_pena(5))
    # leque de penas da cauda
    for i, ang in enumerate((-25, 0, 25)):
        c.plano("quadril", (0, yq - 6, 2.2), (3, 8, 0), "pena_asa", forma=f_pena(2), rot=[35, ang, 0],
                piv=(0, yq + 1, 2.2))
    yp = pescoco(c, yt, 10, 1, 2.5, "pele")
    cab_humana(c, yp, -0.5, 6, 6, 6, pele="pele", cab="cabelo", olho="olho", boca=False, mand=True, nariz=False)
    c.bx("cabeca", (0, yp + 2, -3.9), (1.6, 2, 1.6), "bico", rot=[-20, 0, 0], piv=(0, yp + 4, -3.5))
    for i, (x, ang) in enumerate(((-2.5, 25), (2.5, -25), (0, 0))):
        c.plano("cabeca", (x, yp - 4, 2.9), (5, 11, 0), "cabelo", forma=f_cabelo(90 + i, 6, 0.4),
                rot=[25, ang, 0], piv=(x, yp + 6, 2.9))
    return {}


def sp_goblin(c):
    H = dict(coxa=3, canela=3, pe=(1.5, 4), perna_l=2.6, afast=1.8, tronco=(7, 6, 5), cintura=(7, 4, 6), curv=14,
             braco=(4, 4), braco_l=2.2, mao=2.4, garras=1.5, r_tronco="pele", r_perna="pele", r_braco="pele",
             r_peito="barriga", r_cintura="couro")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 7, comp=10)
    # clava de osso na mão direita
    xm = -(3.5 + 1.1 - 0.3)
    c.bx("mao_r", (xm, yo - 11, -1), (1.2, 1.2, 9), "madeira", rot=[-40, 0, 0], piv=(xm, yo - 10.5, 0))
    c.bx("mao_r", (xm, yo - 11.5, -9), (2.4, 2.4, 3), "osso", rot=[-40, 0, 0], piv=(xm, yo - 10.5, 0))
    yp = pescoco(c, yt, 14, 0.5, 3, "pele", z=-0.5)
    c.osso("cabeca", "pescoco", (0, yp, -1))
    c.bx("cabeca", (0, yp, -1), (9, 7, 8), "pele", faces={"topo": "pele"})
    c.bx("cabeca", (0, yp + 2, -6), (2, 2, 3), "pele", rot=[-30, 0, 0], piv=(0, yp + 4, -5))  # nariz comprido
    for s in (-1, 1):
        c.bx("cabeca", (s * 2.3, yp + 4, -5.05), (1.8, 1.4, 0), "olho")
        # orelhas enormes, pontudas, para os lados
        nome = _lado("orelha", s)
        c.osso(nome, "cabeca", (s * 4.5, yp + 4.5, 0), [0, 0, 0])
        c.plano(nome, (s * (4.5 + 4.5), yp + 2, 0), (9, 6, 0), "pele",
                forma=(lambda u, v, sg=s: abs(v - 0.5) * 2 <= (1 - (u if sg > 0 else 1 - u)) * 0.9 + 0.1),
                rot=[0, 20 * s, 12 * s], piv=(s * 4.5, yp + 4.5, 0))
    c.osso("mandibula", "cabeca", (0, yp + 1, 2), [6, 0, 0])
    c.bx("mandibula", (0, yp - 1, -1.5), (7.5, 2, 6), "pele", faces={"topo": "boca"})
    for k in (-2.5, -1, 1, 2.5):
        c.bx("mandibula", (k, yp + 1, -4.3), (0.6, 1.4, 0.6), "dente")
    return {}


def sp_troll(c):
    H = dict(coxa=6, canela=6, pe=(2, 7), perna_l=6, afast=4, tronco=(18, 14, 11), cintura=(14, 5, 10), curv=34,
             braco=(14, 14), braco_l=6, mao=5, garras=0, r_tronco="pele", r_perna="pele", r_braco="pele",
             r_peito="pele", r_cintura="couro")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 18, comp=16)
    # placas de pedra nas costas, ombros e antebraços, com musgo
    rnd = random.Random(5)
    for i in range(6):
        x = rnd.uniform(-6, 6)
        c.bx("torso", (x, yt - 3 - rnd.uniform(0, 9), 4.5), (rnd.uniform(3, 5), rnd.uniform(3, 5), 3), "pedra",
             rot=[rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(-20, 20)])
    for s in (-1, 1):
        c.bx("torso", (s * 8, yt - 3, 0), (6, 4, 7), "pedra", rot=[0, 0, 12 * s])
        c.bx("torso", (s * 8, yt + 0.5, 0), (5, 1, 6), "musgo")
        c.bx(_lado("antebraco", s), (s * (9 + 3 - 0.3), yo - 22, 1.5), (5, 6, 3), "pedra")
    yp = pescoco(c, yt - 3, 34, 1, 7, "pele", z=-3)
    # cabeça baixa, testa pesada e queixo com presas para cima
    c.osso("cabeca", "pescoco", (0, yp, -4), [-26, 0, 0])
    c.bx("cabeca", (0, yp, -5), (9, 7, 8), "pele")
    c.bx("cabeca", (0, yp + 5, -9.3), (9, 2, 2), "pedra")
    c.bx("cabeca", (0, yp + 2.5, -9.6), (2.5, 3, 2), "pele")
    for s in (-1, 1):
        c.bx("cabeca", (s * 2.4, yp + 4.2, -9.05), (1.6, 1, 0), "olho")
    c.osso("mandibula", "cabeca", (0, yp + 1, -2), [4, 0, 0])
    c.bx("mandibula", (0, yp - 2.5, -5.6), (10, 3.5, 8), "pele", faces={"topo": "boca"})
    for s in (-1, 1):
        c.bx("mandibula", (s * 3.3, yp + 1, -9.2), (1.2, 2.5, 1.2), "dente")
    return {}


def sp_ciclope(c):
    H = dict(coxa=11, canela=10, pe=(3, 9), perna_l=7, afast=4.5, tronco=(18, 17, 12), cintura=(17, 6, 12), curv=10,
             braco=(13, 13), braco_l=6, mao=5, r_tronco="pele", r_perna="pele", r_braco="pele", r_peito="pele",
             r_cintura="couro")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    # barriga
    c.bx("torso", (0, yq + 2, -5.8), (14, 9, 3), "pele")
    bracos(c, H, yo, 18, comp=8)
    # tora de árvore como clava
    xm = -(9 + 3 - 0.3)
    c.bx("mao_r", (xm, yo - 30, -10), (4, 4, 22), "madeira", rot=[-35, 0, 0], piv=(xm, yo - 28, 0))
    c.bx("mao_r", (xm, yo - 31, -21), (6, 6, 6), "madeira", rot=[-35, 0, 0], piv=(xm, yo - 28, 0))
    # tanga de couro com cinto
    c.plano("quadril", (0, yq - 9, -6.2), (12, 10, 0), "couro", forma=f_trapo(3, 6, 0.3))
    yp = pescoco(c, yt, 10, 1, 7, "pele")
    c.osso("cabeca", "pescoco", (0, yp, -1))
    c.bx("cabeca", (0, yp, -1), (12, 12, 11), "pele", faces={"topo": "cabelo"})
    # um único olho grande no meio da testa
    c.bx("cabeca", (0, yp + 6, -6.6), (5, 4, 0.2), "olho_grande")
    c.bx("cabeca", (0, yp + 10, -7.2), (8, 1.5, 1.5), "pele")  # sobrancelha única
    c.bx("cabeca", (0, yp + 10.8, -1), (2, 4, 2), "chifre", rot=[-25, 0, 0], piv=(0, yp + 12, -1))
    c.osso("mandibula", "cabeca", (0, yp + 2, 3), [6, 0, 0])
    c.bx("mandibula", (0, yp - 1.5, -1.5), (11, 3.5, 10), "pele", faces={"topo": "boca"})
    for k in (-3.5, -1.2, 1.2, 3.5):
        c.bx("mandibula", (k, yp + 2, -6.2), (1, 1.4, 0.8), "dente")
    return {}


def sp_golem(c):
    H = dict(coxa=6, canela=6, pe=(3, 8), perna_l=7, afast=4.2, tronco=(17, 13, 11), cintura=(11, 5, 8), curv=8,
             braco=(9, 10), braco_l=6, mao=6, r_tronco="pedra", r_perna="pedra", r_braco="pedra", r_peito="runa",
             r_cintura="pedra", r_antebraco="runa", r_canela="runa")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 17, comp=6)
    # núcleo de cristal no peito, ombreiras de pedra flutuando e pedras soltas orbitando
    c.bx("torso", (0, yt - 9, -6), (5, 5, 2), "cristal", rot=[0, 0, 45], piv=(0, yt - 6.5, -6))
    for s in (-1, 1):
        c.bx("torso", (s * 10.5, yt - 1, 0), (7, 5, 9), "pedra", rot=[0, 0, 14 * s])
        c.osso(_lado("orbita", s), "torso", (0, yt - 6, 0))
        c.bx(_lado("orbita", s), (s * 13, yt - 12, 6), (3, 3, 3), "runa", rot=[30, 30, 0])
    for s in (-1, 1):  # punhos maiores
        x = (8.5 + 3 - 0.3) * s
        c.bx(_lado("mao", s), (x, yo - 26, 0), (8, 7, 8), "pedra")
    yp = pescoco(c, yt - 2, 8, 0.5, 6, "pedra")
    c.osso("cabeca", "pescoco", (0, yp, -2))
    c.bx("cabeca", (0, yp - 1, -3), (8, 6, 7), "pedra", faces={"frente": "runa"})
    c.bx("cabeca", (0, yp + 2, -6.6), (6, 1.2, 0.2), "olho_brilho")
    return {}


def sp_elemental_fogo(c):
    H = dict(coxa=5, canela=6, pe=(2, 4), perna_l=3.4, afast=2.2, tronco=(8, 10, 5), cintura=(5, 3, 4), curv=6,
             braco=(6, 7), braco_l=3, mao=3, r_tronco="brasa", r_perna="chama", r_braco="chama", r_peito="nucleo",
             r_cintura="brasa")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 8, comp=4)
    # línguas de fogo em volta do corpo, cada grupo em um osso para tremular
    for i in range(6):
        ang = i * 60
        nome = f"chama{i}"
        x, z = math.sin(math.radians(ang)) * 4.5, -math.cos(math.radians(ang)) * 3
        c.osso(nome, "torso", (x, yt - 8, z))
        c.plano(nome, (x, yt - 9, z), (5, 10, 0), "chama", forma=f_chama(i, 2), rot=[0, -ang, 0], piv=(x, yt - 8, z))
    for s in (-1, 1):
        x = (4 + 1.5 - 0.3) * s
        c.plano(_lado("antebraco", s), (x, yo - 13, 0), (0, 8, 4), "chama", forma=f_chama(10 + s, 2))
    yp = pescoco(c, yt, 6, 0.5, 3, "chama")
    c.osso("cabeca", "pescoco", (0, yp, 0))
    c.bx("cabeca", (0, yp, 0), (6, 6, 6), "brasa", faces={"frente": "brasa"})
    for s in (-1, 1):
        c.bx("cabeca", (s * 1.4, yp + 3, -3.05), (1.6, 1, 0), "olho_brilho")
    for i, ang in enumerate((0, 60, 120)):
        c.plano("cabeca", (0, yp + 4, 0), (7, 10, 0), "chama", forma=f_chama(20 + i, 3), rot=[0, ang, 0],
                piv=(0, yp + 4, 0))
    return {}


def sp_elemental_gelo(c):
    H = dict(coxa=6, canela=7, pe=(3, 7), perna_l=5, afast=3.2, tronco=(14, 12, 9), cintura=(9, 4, 7), curv=10,
             braco=(9, 10), braco_l=5, mao=5, r_tronco="cristal", r_perna="gelo", r_braco="gelo", r_peito="cristal",
             r_cintura="gelo")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 14, comp=8)
    rnd = random.Random(12)
    # estilhaços de cristal saindo das costas e dos ombros
    for i in range(7):
        x = rnd.uniform(-6, 6)
        h = rnd.uniform(6, 11)
        c.bx("torso", (x, yt - 3, 3), (2.5, h, 2.5), "cristal", rot=[-25 - rnd.uniform(0, 25), 0, x * 3],
             piv=(x, yt - 3, 3))
    for s in (-1, 1):
        for k in range(3):
            c.bx("torso", (s * (7 + k), yt - 1, 0), (2, 7 - k * 1.5, 2), "cristal", rot=[0, 0, -s * (25 + k * 15)],
                 piv=(s * 7, yt - 1, 0))
        x = (7 + 2.5 - 0.3) * s
        c.bx(_lado("mao", s), (x, yo - 23, 0), (6, 6, 6), "cristal", rot=[0, 45, 0])
    yp = pescoco(c, yt - 1, 10, 0.5, 4, "gelo")
    c.osso("cabeca", "pescoco", (0, yp, -1))
    c.bx("cabeca", (0, yp, -1), (7, 7, 7), "cristal", rot=[0, 0, 0])
    c.bx("cabeca", (0, yp + 3.5, -4.6), (5, 1, 0.2), "olho_brilho")
    for k, ang in enumerate((-30, 0, 30)):
        c.bx("cabeca", (k * 2.2 - 2.2, yp + 6, -1), (1.6, 6 - abs(ang) / 10, 1.6), "cristal", rot=[0, 0, -ang],
             piv=(k * 2.2 - 2.2, yp + 6, -1))
    return {}


def _vampiro_base(c, H, coroa=False, asas=False):
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    tw = H["tronco"][0]
    bracos(c, H, yo, tw, comp=H.get("curv", 0))
    # capa: três painéis pendurados nos ombros (tremulam), gola alta
    for i, (x, ang) in enumerate(((-tw * 0.35, 12), (0, 0), (tw * 0.35, -12))):
        nome = f"capa{i}"
        c.osso(nome, "torso", (x, yt - 1, td / 2 + 0.6), [8, ang, 0])
        c.plano(nome, (x, 0.6, td / 2 + 0.6), (tw * 0.55 + 1, yt - 1.6, 0), "manto", forma=f_trapo(55 + i, 6, 0.15, 0))
    for s in (-1, 1):
        c.plano("torso", (s * (tw / 2 - 1.2), yt - 1.5, 0.5), (0, 5, td + 1), "manto2", rot=[0, 0, -18 * s],
                piv=(s * tw / 2, yt - 1.5, 0))
    if asas:
        for s in (-1, 1):
            nome = _lado("asa", s)
            c.osso(nome, "torso", (s * 3, yt - 3, td / 2), [0, -25 * s, 0])
            c.bx(nome, (s * 9, yt - 2, td / 2 + 0.5), (12, 1.5, 1.5), "osso_asa", rot=[0, 0, -20 * s],
                 piv=(s * 3, yt - 3, td / 2 + 0.5))
            c.plano(nome, (s * 9, yt - 15, td / 2 + 0.5), (14, 14, 0), "membrana", forma=f_membrana(3))
    yp = pescoco(c, yt, H.get("curv", 0), 1, 3, "pele")
    cab_humana(c, yp, -0.5, 7, 8, 7, pele="pele", cab="cabelo", olho="olho", boca=False, mand=True,
               orelhas=(2.5, 4))
    c.bx("cabeca", (0, yp + 7, 1), (7.6, 2, 7.6), "cabelo")
    c.bx("cabeca", (0, yp + 6, -3.6), (2, 3, 1), "cabelo", rot=[0, 0, 45], piv=(0, yp + 7.5, -3.6))  # bico de viúva
    if coroa:
        for k in range(5):
            x = -3 + k * 1.5
            c.bx("cabeca", (x, yp + 8.5, -3.2), (1, 2.5 - abs(k - 2) * 0.4, 0.6), "coroa")
        c.bx("cabeca", (0, yp + 8, 0.5), (8, 1, 8), "coroa")
    return yt


def sp_vampiro(c):
    H = dict(coxa=7, canela=7, pe=(1.5, 5), perna_l=2.8, afast=1.8, tronco=(8, 11, 4.5), cintura=(7, 3, 4), curv=4,
             braco=(7, 7), braco_l=2.6, mao=2.6, garras=3, r_tronco="roupa", r_peito="camisa", r_perna="roupa",
             r_braco="roupa", r_mao="pele", r_cintura="roupa", r_pe="couro")
    _vampiro_base(c, H)
    return {}


def sp_vampiro_ancestral(c):
    H = dict(coxa=9, canela=9, pe=(2, 6), perna_l=3.4, afast=2.2, tronco=(10, 14, 5.5), cintura=(9, 4, 5), curv=6,
             braco=(9, 9), braco_l=3.2, mao=3, garras=4, r_tronco="roupa", r_peito="camisa", r_perna="roupa",
             r_braco="roupa", r_mao="pele", r_cintura="roupa", r_pe="couro")
    _vampiro_base(c, H, coroa=True, asas=True)
    return {}


def sp_guardiao(c):
    H = dict(coxa=11, canela=11, pe=(3, 8), perna_l=4.5, afast=3, tronco=(12, 16, 8), cintura=(9, 5, 7), curv=8,
             braco=(13, 13), braco_l=3.6, mao=4, garras=5, r_tronco="casca", r_perna="casca", r_braco="casca",
             r_peito="casca", r_cintura="musgo", r_pe="raiz")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 12, comp=6)
    rnd = random.Random(3)
    # raízes nos pés e copa de folhas nos ombros
    for s in (-1, 1):
        for k in range(3):
            c.bx(_lado("pe", s), (s * 3 + (k - 1) * 1.6, 0, -6), (1, 1, 4), "raiz", rot=[0, (k - 1) * 30, 0],
                 piv=(s * 3, 0, -3))
        c.bx("torso", (s * 6.5, yt - 2, 0), (7, 5, 9), "folha")
        c.bx("torso", (s * 7.5, yt + 2, 1), (5, 4, 6), "folha")
    c.bx("torso", (0, yt - 15, -4.3), (8, 7, 1), "musgo")  # barba de musgo
    for i in range(5):
        c.bx("torso", (rnd.uniform(-4, 4), yt - rnd.uniform(4, 14), 4.3), (2, 2, 1.5), "folha")
    yp = pescoco(c, yt, 8, 1, 4, "casca")
    c.osso("cabeca", "pescoco", (0, yp, -1))
    c.bx("cabeca", (0, yp, -1), (8, 10, 8), "casca")
    c.bx("cabeca", (0, yp + 5.5, -5.05), (5, 1, 0), "olho_brilho")
    c.plano("cabeca", (0, yp - 6, -5.2), (7, 9, 0), "musgo", forma=f_cabelo(4, 6, 0.4))
    # galhada: dois galhos ramificados
    for s in (-1, 1):
        nome = _lado("galho", s)
        c.osso(nome, "cabeca", (s * 3, yp + 9, -1), [0, 0, -30 * s])
        c.bx(nome, (s * 3, yp + 9, -1), (1.6, 10, 1.6), "casca")
        c.bx(nome, (s * 3, yp + 13, -1), (1.2, 6, 1.2), "casca", rot=[0, 0, -45 * s], piv=(s * 3, yp + 13, -1))
        c.bx(nome, (s * 3, yp + 16, -1), (1.2, 5, 1.2), "casca", rot=[-30, 0, 40 * s], piv=(s * 3, yp + 16, -1))
        c.bx(nome, (s * 3, yp + 18, -1), (4, 3, 4), "folha")
    return {}


def sp_cavaleiro(c):
    H = dict(coxa=7, canela=7, pe=(2, 6), perna_l=3.4, afast=2, tronco=(9, 11, 5.5), cintura=(8, 4, 5), curv=2,
             braco=(7, 7), braco_l=3.2, mao=2.6, r_tronco="metal", r_perna="metal", r_braco="metal", r_peito="metal",
             r_cintura="trapo", r_mao="metal")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 9, comp=2)
    for s in (-1, 1):  # ombreiras e joelheiras
        c.bx("torso", (s * 5.5, yt - 3.5, 0), (5, 4, 7), "metal", rot=[0, 0, 15 * s])
        c.bx(_lado("canela", s), (s * 2, yq - 8, -2), (3.8, 3, 1.5), "metal")
    # espada longa na mão direita
    xm = -(4.5 + 1.6 - 0.3)
    c.osso("espada", "mao_r", (xm, yo - 13.5, 0), [-70, 0, 0])
    c.bx("espada", (xm, yo - 14, 0), (1, 4, 1), "couro")
    c.bx("espada", (xm, yo - 14.5, 0), (5, 1, 1.4), "metal")
    c.bx("espada", (xm, yo - 32, 0), (2, 18, 0.6), "lamina")
    # capa esfarrapada e gelo
    c.osso("capa1", "torso", (0, yt - 1, 3.2), [6, 0, 0])
    c.plano("capa1", (0, 1.5, 3.2), (10, yt - 2.5, 0), "trapo", forma=f_trapo(77, 7, 0.35))
    yp = pescoco(c, yt, 2, 1, 3, "metal")
    c.osso("cabeca", "pescoco", (0, yp, 0))
    c.bx("cabeca", (0, yp, 0), (7, 8, 7), "metal")
    c.bx("cabeca", (0, yp + 4.3, -3.55), (5, 1, 0.2), "olho_brilho")  # fenda do elmo
    c.bx("cabeca", (0, yp + 8, 0), (1.4, 2, 7), "metal")  # crista
    for s in (-1, 1):
        c.bx("cabeca", (s * 3.5, yp + 7, -0.5), (1.4, 4, 1.4), "cristal", rot=[-20, 0, -30 * s],
             piv=(s * 3.5, yp + 7, -0.5))
    return {}


def sp_rei_espectro(c):
    H = dict(coxa=9, canela=9, pe=(2, 6), perna_l=3, afast=2, tronco=(11, 14, 6), cintura=(9, 4, 5), curv=4,
             braco=(10, 10), braco_l=3, mao=3, garras=3, r_tronco="manto", r_perna="osso", r_braco="manto",
             r_peito="manto2", r_mao="osso", r_cintura="manto", r_antebraco="osso")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 11, comp=4)
    # manto longo em painéis até o chão e ombreiras
    manto_saia(c, "quadril", yq + 2, yq + 1, 5.5, 8, "manto", 13)
    for s in (-1, 1):
        c.bx("torso", (s * 6.5, yt - 3.5, 0), (6, 4, 8), "metal", rot=[0, 0, 18 * s])
        for k in range(3):
            c.bx("torso", (s * (7.5 + k), yt + 0.5, 0), (1, 2.5 - k * 0.5, 1), "cristal", rot=[0, 0, -20 * s])
    # cetro
    xm = -(5.5 + 1.5 - 0.3)
    c.bx("mao_r", (xm, yo - 30, -1.5), (1.2, 26, 1.2), "metal")
    c.bx("mao_r", (xm, yo - 6, -1.5), (3, 3, 3), "cristal", rot=[45, 45, 0])
    yp = pescoco(c, yt, 4, 1, 3, "osso")
    # crânio coroado
    c.osso("cabeca", "pescoco", (0, yp, 0))
    c.bx("cabeca", (0, yp + 1, 0), (7, 7, 7), "osso")
    for s in (-1, 1):
        c.bx("cabeca", (s * 1.6, yp + 4, -3.55), (2, 2, 0.2), "olho_cavidade")
    c.bx("cabeca", (0, yp + 2.8, -3.55), (1, 1.2, 0.2), "sombra")
    c.osso("mandibula", "cabeca", (0, yp + 1.5, 2), [6, 0, 0])
    c.bx("mandibula", (0, yp - 0.6, -0.5), (6, 2, 6), "osso", faces={"topo": "sombra"})
    for k in range(5):
        x = -3 + k * 1.5
        c.bx("cabeca", (x, yp + 8, -3.2), (1, 3.5 - abs(k - 2) * 0.6, 0.8), "coroa_gelo")
    c.bx("cabeca", (0, yp + 7.6, 0), (8, 1.4, 8), "coroa_gelo")
    return {}


def sp_renegado(c):
    H = dict(coxa=6, canela=6, pe=(2, 5), perna_l=3.4, afast=2, tronco=(8, 11, 4.5), cintura=(8, 3, 5), curv=2,
             braco=(6, 6), braco_l=3.2, mao=2.4, r_tronco="couro", r_perna="roupa", r_braco="couro", r_peito="couro",
             r_mao="luva", r_cintura="cinto", r_pe="bota")
    yq = pernas(c, H)
    yo, yt, td = tronco(c, H, yq)
    bracos(c, H, yo, 8, comp=2)
    # aba do casaco
    for i, x in enumerate((-2.3, 2.3)):
        nome = f"aba{i}"
        c.osso(nome, "quadril", (x, yq, 2.6), [6, 0, 0])
        c.plano(nome, (x, yq - 9, 2.6), (4.4, 10, 0), "couro", forma=f_trapo(30 + i, 3, 0.15, 0))
    # duas espadas nas costas, em X
    for s, ang in ((-1, 30), (1, -30)):
        c.bx("torso", (0, yt - 16, 3), (1, 22, 0.6), "lamina", rot=[0, 0, ang], piv=(0, yt - 5, 3))
        c.bx("torso", (0, yt - 1, 3), (1.2, 4, 1.2), "couro", rot=[0, 0, ang], piv=(0, yt - 5, 3))
    c.bx("torso", (0, yt - 5.5, -2.5), (1, 1, 0.4), "metal")  # medalhão
    c.bx("torso", (0, yt - 7, -2.4), (9, 1, 0.2), "cinto", rot=[0, 0, 35], piv=(0, yt - 5, 0))
    yp = pescoco(c, yt, 2, 1, 3, "pele")
    cab_humana(c, yp, 0, 7, 8, 7, pele="pele", cab="cabelo_branco", olho="olho", boca=True)
    c.bx("cabeca", (0, yp + 7.2, 0.5), (7.6, 1.6, 7.6), "cabelo_branco")
    c.bx("cabeca", (0, yp + 1, 3.7), (5, 6, 1), "cabelo_branco")  # rabo de cavalo
    c.bx("cabeca", (0, yp + 0.5, -3.6), (5, 2.5, 0.4), "barba")
    c.bx("cabeca", (-2, yp + 3.5, -3.65), (0.4, 3, 0.2), "cicatriz")
    return {}


# --- espectros (sem pernas: corpo termina num manto em farrapos) -------------

def _espectro_base(c, larg=8, alt_saia=18, braco=(8, 9), papel="manto", seed=1, garras=4, capuz=True,
                   r_braco="manto", r_mao="osso"):
    yq = alt_saia + 2
    c.osso("quadril", "raiz", (0, yq, 0))
    c.bx("quadril", (0, yq - 3, 0), (larg - 1, 4, 5), papel)
    manto_saia(c, "quadril", yq, alt_saia, larg * 0.45, 8, papel, seed)
    H = dict(tronco=(larg, 10, 5), cintura=(larg - 1, 1, 4), curv=8, braco=braco, braco_l=2.6, mao=2.6, garras=garras,
             r_tronco=papel, r_braco=r_braco, r_mao=r_mao, r_cintura=papel)
    yb = yq
    c.osso("torso", "quadril", (0, yb, 0), [8, 0, 0])
    c.bx("torso", (0, yb, 0), (larg, 10, 5), papel)
    yt = yb + 10
    bracos(c, H, yt - 1.5, larg, comp=6)
    for s in (-1, 1):  # mangas largas em farrapos
        x = (larg / 2 + 1.3 - 0.3) * s
        c.plano(_lado("braco", s), (x, yt - 1.5 - braco[0] - 6, 2.2), (3.6, braco[0] + 5, 0), papel,
                forma=f_trapo(seed + 5 + s, 3, 0.3, 0))
    c.osso("pescoco", "torso", (0, yt - 1, 0), [-6, 0, 0])
    return yq, yt


def sp_espectro(c):
    yq, yt = _espectro_base(c, 8, 18, (8, 9), "manto", seed=3)
    c.osso("cabeca", "pescoco", (0, yt - 1, 0))
    # capuz fundo com o rosto em sombra e dois olhos acesos
    c.bx("cabeca", (0, yt - 1, 0.5), (8, 9, 8), "manto", faces={"frente": "sombra"})
    c.bx("cabeca", (0, yt + 7.5, 1), (5, 2, 5), "manto", rot=[-25, 0, 0], piv=(0, yt + 7.5, 3))
    c.bx("cabeca", (0, yt + 0, -3.6), (6, 7, 0.2), "sombra")
    for s in (-1, 1):
        c.bx("cabeca", (s * 1.5, yt + 3.5, -3.75), (1.4, 1, 0.2), "olho_brilho")
    c.plano("cabeca", (0, yt - 8, 4.6), (8, 12, 0), "manto", forma=f_trapo(9, 5, 0.3))
    return {}


def sp_dama(c):
    yq, yt = _espectro_base(c, 7, 20, (7, 7), "vestido", seed=21, garras=0, r_braco="vestido", r_mao="pele")
    yp = yt - 1
    cab_humana(c, yp, 0, 7, 8, 7, pele="pele", cab="cabelo", olho="olho_brilho", boca=True)
    for i, (x, ang) in enumerate(((-3, 20), (3, -20), (0, 0))):
        c.plano("cabeca", (x, yp - 12, 3.6), (5, 20, 0), "cabelo", forma=f_cabelo(120 + i, 7, 0.35),
                rot=[10, ang, 0], piv=(x, yp + 8, 3.6))
    c.plano("cabeca", (0, yp - 4, -3.7), (8, 12, 0), "veu", forma=f_trapo(5, 6, 0.25, 0))
    # foice
    xm = -(3.5 + 1.3 - 0.3)
    yh = yt - 1.5 - 7 - 7 - 1
    c.osso("foice", "mao_r", (xm, yh, 0), [-12, 0, 0])
    c.bx("foice", (xm, yh - 10, 0), (1, 32, 1), "madeira")
    c.plano("foice", (xm, yh + 19, -5.5), (0, 4, 11), "lamina",
            forma=lambda u, v: abs(v - (0.25 + 0.55 * u ** 0.7)) < 0.1 + 0.32 * u)
    return {}


def sp_banshee(c):
    yq, yt = _espectro_base(c, 7, 19, (9, 10), "mortalha", seed=41, garras=5, r_braco="pele", r_mao="pele")
    yp = yt - 1
    c.osso("cabeca", "pescoco", (0, yp, 0), [-10, 0, 0])
    c.bx("cabeca", (0, yp, 0), (7, 8, 7), "pele")
    for s in (-1, 1):
        c.bx("cabeca", (s * 1.6, yp + 4.5, -3.55), (1.8, 1.4, 0.2), "olho_cavidade")
    c.osso("mandibula", "cabeca", (0, yp + 1.5, 2), [30, 0, 0])  # boca escancarada no grito
    c.bx("mandibula", (0, yp - 1.5, -0.5), (6, 2.5, 6), "pele", faces={"topo": "sombra", "frente": "pele"})
    c.bx("cabeca", (0, yp + 0.2, -3.55), (4, 2, 0.2), "sombra")
    # cabeleira enorme e revolta
    for i in range(5):
        ang = -60 + i * 30
        x = math.sin(math.radians(ang)) * 3
        c.plano("cabeca", (x, yp - 10, 3.6), (7, 22, 0), "cabelo", forma=f_cabelo(140 + i, 8, 0.45),
                rot=[30, ang, 0], piv=(x, yp + 8, 3.6))
    for s in (-1, 1):
        c.plano("cabeca", (s * 3.7, yp - 6, 0), (0, 14, 6), "cabelo", forma=f_cabelo(160 + s, 6, 0.4),
                rot=[0, 0, -15 * s], piv=(s * 3.7, yp + 8, 0))
    return {}


def sp_sereia(c):
    # corpo de peixe na cauda, tronco e braços com escamas, cabelos e barbatanas nas laterais da cabeça
    y0 = 12
    c.osso("quadril", "raiz", (0, y0, 0), [-10, 0, 0])
    c.bx("quadril", (0, y0 - 3, 0), (7, 5, 5), "escama", faces={"frente": "ventre"})

    def nadadeira(osso, piv, w):
        x, y, z = piv
        c.plano(osso, (x, y - 0.5, z + 5), (12, 0, 10), "nadadeira", forma=lambda u, v: abs(u - 0.5) * 2 <= 0.25 + v * 0.75
                and v >= 0.1 * abs(math.sin(u * math.pi * 3)), base=False)

    cauda(c, "quadril", (0, y0 - 1, 1), 5, 4, 5, "escama", curva=-80, afina=0.8, ponta=nadadeira)
    for i in range(1, 5):
        c.g.ossos[f"cauda{i}"]["rotation"] = [14, 0, 0]
    c.osso("torso", "quadril", (0, y0 + 1, 0), [6, 0, 0])
    c.bx("torso", (0, y0 + 1, 0), (7, 9, 4.5), "pele", faces={"tras": "escama"})
    yt = y0 + 10
    H = dict(braco=(6, 6), braco_l=2.4, mao=2.4, garras=2, r_braco="escama", r_mao="pele")
    bracos(c, H, yt - 1.5, 7, comp=4)
    for s in (-1, 1):
        x = (3.5 + 1.2 - 0.3) * s
        c.plano(_lado("antebraco", s), (x, yt - 13, 2.2), (0, 6, 4), "nadadeira", forma=f_barbatana(4))
    c.osso("pescoco", "torso", (0, yt - 1, 0), [-6, 0, 0])
    c.bx("pescoco", (0, yt - 1.5, 0), (2.5, 2, 2.5), "pele")
    yp = yt
    cab_humana(c, yp, 0, 7, 7, 7, pele="pele", cab="cabelo", olho="olho", boca=True)
    for s in (-1, 1):
        c.plano("cabeca", (s * 3.6, yp + 2, 1.5), (0, 5, 5), "nadadeira", forma=f_barbatana(4))
    for i, (x, ang) in enumerate(((-3, 22), (3, -22), (0, 0))):
        c.plano("cabeca", (x, yp - 11, 3.6), (5, 18, 0), "cabelo", forma=f_cabelo(180 + i, 7, 0.35),
                rot=[12, ang, 0], piv=(x, yp + 7, 3.6))
    return {}


# --- quadrúpedes -------------------------------------------------------------

def _pata(c, nome, pai, x, y, z, comp, larg, papel, digi=True, garras=True, fase_rot=(0, 0, 0)):
    a, b, m = comp
    c.osso(_lado(nome + "1", x), pai, (x, y, z), [fase_rot[0], 0, 0])
    c.bx(_lado(nome + "1", x), (x, y - a, z), (larg + 0.6, a + 1, larg + 1), papel)
    y1 = y - a
    c.osso(_lado(nome + "2", x), _lado(nome + "1", x), (x, y1, z), [fase_rot[1], 0, 0])
    c.bx(_lado(nome + "2", x), (x, y1 - b, z), (larg, b + 0.5, larg), papel)
    y2 = y1 - b
    c.osso(_lado(nome + "3", x), _lado(nome + "2", x), (x, y2, z), [fase_rot[2], 0, 0])
    c.bx(_lado(nome + "3", x), (x, y2 - m, z - 0.5), (larg + 0.3, m, larg + 1.5), papel)
    if garras:
        for k in (-1, 0, 1):
            c.bx(_lado(nome + "3", x), (x + k * larg * 0.3, y2 - m, z - larg / 2 - 1.6), (0.5, 0.8, 1.6), "garra")


def sp_lobo(c):
    yc = 11
    c.osso("corpo", "raiz", (0, yc, 0))
    c.bx("corpo", (0, yc - 3, -4), (8, 8, 9), "pelo", faces={"baixo": "pelo_claro"})
    c.bx("corpo", (0, yc - 2.5, 3), (7, 6.5, 8), "pelo", faces={"baixo": "pelo_claro"})
    # juba de pelos sobre os ombros
    for i, ang in enumerate((-40, 0, 40)):
        x = math.sin(math.radians(ang)) * 3
        c.plano("corpo", (x, yc - 1, -8.6), (6, 8, 0), "pelo", forma=f_cabelo(200 + i, 6, 0.45), rot=[-60, ang, 0],
                piv=(x, yc + 5, -8.6))
    for s in (-1, 1):
        _pata(c, "frente", "corpo", 2.6 * s, yc - 1, -6, (4, 4, 2), 2.4, "pelo", fase_rot=(0, 0, 0))
        _pata(c, "tras", "corpo", 2.4 * s, yc - 1, 5.5, (4, 3, 3), 2.4, "pelo", fase_rot=(-15, 35, -20))
    c.osso("pescoco", "corpo", (0, yc + 2, -7.5), [-30, 0, 0])
    c.bx("pescoco", (0, yc - 1, -10), (5, 6, 5), "pelo")
    cab_focinho(c, yc + 1, -12, 6, 5.5, 6, (3.5, 3.5, 4.5), "pelo", orelhas=(2.4, 3.5))
    c.g.ossos["cabeca"]["rotation"] = [30, 0, 0]
    # cauda de fumaça: segmentos e penachos recortados
    nomes = cauda(c, "corpo", (0, yc + 2, 7), 4, 3, 2.6, "pelo", curva=-30, afina=0.85)
    for i, nm in enumerate(nomes[1:]):
        c.plano(nm, (0, yc - 2, 9 + i * 3), (0, 5, 4), "fumaca", forma=f_chama(300 + i, 1), rot=[0, 0, 0])
    return {"quad": True}


def sp_carnical(c):
    # carniçal: corpo humanoide curvado andando de quatro, braços compridos como patas da frente
    yc = 10
    c.osso("corpo", "raiz", (0, yc, 2), [12, 0, 0])
    c.bx("corpo", (0, yc - 3.5, -3), (7, 7, 9), "pele", faces={"baixo": "costelas"})
    c.bx("corpo", (0, yc - 3, 4), (6, 5.5, 6), "pele")
    for i in range(6):
        c.bx("corpo", (0, yc + 3.4, -6 + i * 2), (1.4, 1, 1.2), "osso")  # espinha
    for s in (-1, 1):
        _pata(c, "frente", "corpo", 3.4 * s, yc + 1, -6, (6, 5, 2), 2, "pele", fase_rot=(-10, 25, -15))
        _pata(c, "tras", "corpo", 2.6 * s, yc - 1, 5, (4, 4, 2), 2.4, "pele", fase_rot=(30, -40, 10))
    c.osso("pescoco", "corpo", (0, yc + 1, -7.5), [-20, 0, 0])
    c.bx("pescoco", (0, yc - 1, -9), (3, 3.5, 3.5), "pele")
    c.osso("cabeca", "pescoco", (0, yc, -10), [-5, 0, 0])
    c.bx("cabeca", (0, yc - 1, -12.5), (6, 6, 6), "pele")
    for s in (-1, 1):
        c.bx("cabeca", (s * 1.5, yc + 2.5, -15.55), (1.6, 1.2, 0.2), "olho")
        c.bx("cabeca", (s * 3.2, yc + 3, -12), (0.4, 3, 2.5), "pele", forma=f_triangulo(), rot=[0, 0, -20 * s],
             piv=(s * 3, yc + 3, -12))
    c.bx("cabeca", (0, yc - 0.6, -15.6), (5, 1, 0.2), "dente")
    c.osso("mandibula", "cabeca", (0, yc - 0.5, -11), [14, 0, 0])
    c.bx("mandibula", (0, yc - 2.5, -13.5), (5.5, 2, 5), "pele", faces={"topo": "boca"})
    for k in (-2, -0.7, 0.7, 2):
        c.bx("mandibula", (k, yc - 0.7, -15.7), (0.5, 1.2, 0.5), "dente")
    return {"quad": True}


def sp_morcego(c):
    yc = 8
    c.osso("corpo", "raiz", (0, yc, 0))
    c.bx("corpo", (0, yc - 2.5, 0), (6, 5, 8), "pelo", faces={"baixo": "pelo_claro"})
    c.osso("pescoco", "corpo", (0, yc, -4))
    c.osso("cabeca", "pescoco", (0, yc, -4))
    c.bx("cabeca", (0, yc - 2, -6.5), (5, 5, 5), "pelo")
    c.bx("cabeca", (0, yc - 1.5, -10), (3, 2.5, 2.5), "pelo", faces={"frente": "nariz"})
    for s in (-1, 1):
        c.bx("cabeca", (s * 1.4, yc + 0.8, -9.05), (1.2, 1, 0), "olho")
        nome = _lado("orelha", s)
        c.osso(nome, "cabeca", (s * 1.8, yc + 3, -6), [0, 0, 12 * -s])
        c.bx(nome, (s * 1.8, yc + 2.5, -6), (2.5, 5, 1), "pelo", forma=f_triangulo(), faces={"frente": "boca"})
        c.bx("cabeca", (s * 0.7, yc - 2.2, -11), (0.5, 1.5, 0.5), "dente")
    c.osso("mandibula", "cabeca", (0, yc - 1.5, -6), [10, 0, 0])
    c.bx("mandibula", (0, yc - 3, -9.5), (2.6, 1, 3), "pelo", faces={"topo": "boca"})
    # asas: braço, antebraço e dedos com membrana recortada entre eles
    for s in (-1, 1):
        a1 = _lado("asa", s)
        c.osso(a1, "corpo", (s * 3, yc, -2), [0, 0, 0])
        c.bx(a1, (s * 6.5, yc - 0.5, -2), (7, 1, 1), "osso_asa")
        c.plano(a1, (s * 6.5, yc - 0.5, 2.5), (7, 0, 9), "membrana", forma=f_membrana(2))
        a2 = _lado("asa2", s)
        c.osso(a2, a1, (s * 10, yc, -2), [0, 0, 0])
        c.bx(a2, (s * 15, yc - 0.5, -2), (10, 1, 1), "osso_asa")
        c.plano(a2, (s * 15, yc - 0.5, 3.5), (10, 0, 11), "membrana", forma=f_membrana(3))
        for k, ang in enumerate((-20, -55)):
            c.bx(a2, (s * 20, yc - 0.5, -2), (0.8, 0.8, 9), "osso_asa", rot=[0, ang * -s, 0],
                 piv=(s * 20, yc - 0.5, -2))
        c.bx(a2, (s * 20, yc + 0.5, -2.6), (0.6, 1.5, 0.6), "garra")
        # patinhas
        c.osso(_lado("pe", s), "corpo", (s * 1.5, yc - 4, 3))
        c.bx(_lado("pe", s), (s * 1.5, yc - 7, 3), (1, 3, 1), "pelo")
        c.bx(_lado("pe", s), (s * 1.5, yc - 8, 2.5), (1.4, 1, 2), "garra")
    return {"quad": True, "asas_morcego": True}


# --- aracnídeos --------------------------------------------------------------

def _pernas_aranha(c, yc, larg, comp, papel, z0=-2, dz=2.8, abre=(-45, -15, 15, 45)):
    a, b, m = comp
    for i in range(4):
        z = z0 + i * dz
        for s in (-1, 1):
            n1 = f"perna{i}_" + ("r" if s < 0 else "l")
            c.osso(n1, "corpo", (s * larg / 2, yc, z), [0, abre[i] * -s, 40 * s])
            c.bx(n1, (s * (larg / 2 + a / 2), yc, z), (a, 1.6, 1.6), papel, base=False)
            n2 = n1 + "b"
            xb = s * (larg / 2 + a)
            c.osso(n2, n1, (xb, yc, z), [0, 0, -85 * s])
            c.bx(n2, (xb + s * b / 2, yc, z), (b, 1.3, 1.3), papel, base=False)
            n3 = n1 + "c"
            xc = xb + s * b
            c.osso(n3, n2, (xc, yc, z), [0, 0, -20 * s])
            c.bx(n3, (xc + s * m / 2, yc, z), (m, 0.9, 0.9), "garra", base=False)


def sp_aranha(c, k_rainha=False):
    yc = 8 if not k_rainha else 9
    c.osso("corpo", "raiz", (0, yc, 0))
    c.bx("corpo", (0, yc, -1), (8, 5, 8), "quitina", base=False)
    c.osso("abdomen", "corpo", (0, yc + 1, 3), [-14, 0, 0])
    c.bx("abdomen", (0, yc + 2, 9), (12, 10, 12), "abdomen", base=False)
    c.bx("abdomen", (0, yc + 7.2, 9), (6, 0.4, 7), "marca", base=False)
    for i in range(4):
        c.bx("abdomen", (0, yc + 7.3, 4 + i * 3), (1.2, 1.5, 1.2), "chifre", rot=[-30, 0, 0])
    c.osso("pescoco", "corpo", (0, yc, -5))
    c.osso("cabeca", "pescoco", (0, yc, -5))
    c.bx("cabeca", (0, yc, -7), (6, 4.5, 4), "quitina", base=False)
    for (x, y) in ((-1.2, 1.2), (1.2, 1.2), (-2.2, 0.4), (2.2, 0.4), (-0.6, 1.8), (0.6, 1.8)):
        c.bx("cabeca", (x, yc + y, -9.05), (0.8, 0.8, 0.2), "olho_brilho", base=False)
    c.osso("mandibula", "cabeca", (0, yc - 1, -8.5))
    for s in (-1, 1):
        c.bx("mandibula", (s * 1.2, yc - 3, -9), (1.4, 3.5, 1.4), "presa", rot=[-15, 0, 10 * s],
             piv=(s * 1.2, yc - 1, -9))
    _pernas_aranha(c, yc, 7, (7, 9, 6), "quitina")
    if k_rainha:
        # coroa de espinhos, sacos de ovos e pernas mais espinhosas
        for k in range(5):
            ang = -50 + k * 25
            c.bx("cabeca", (math.sin(math.radians(ang)) * 2.5, yc + 2, -6.5), (0.8, 4 - abs(k - 2) * 0.6, 0.8), "coroa",
                 rot=[-15, 0, -ang * 0.5], piv=(math.sin(math.radians(ang)) * 2.5, yc + 2, -6.5))
        for s in (-1, 1):
            c.bx("abdomen", (s * 6, yc + 1, 12), (4, 4, 4), "ovo", base=False)
        c.bx("abdomen", (0, yc - 3, 13), (5, 3, 5), "ovo", base=False)
    return {"arach": True}


def sp_escorpiao(c):
    yc = 7
    c.osso("corpo", "raiz", (0, yc, 0))
    c.bx("corpo", (0, yc, 0), (9, 4, 11), "quitina", base=False, faces={"baixo": "quitina2"})
    for i in range(3):
        c.bx("corpo", (0, yc + 2.2, -3 + i * 3.4), (8, 0.6, 3), "quitina2", base=False)
    c.osso("pescoco", "corpo", (0, yc, -5.5))
    c.osso("cabeca", "pescoco", (0, yc, -5.5))
    c.bx("cabeca", (0, yc, -7), (6, 3, 3.5), "quitina", base=False)
    for x in (-1, 1):
        c.bx("cabeca", (x, yc + 1.6, -7.5), (0.8, 0.6, 0.8), "olho_brilho", base=False)
    c.osso("mandibula", "cabeca", (0, yc - 1, -8.5))
    c.bx("mandibula", (0, yc - 1, -9.2), (3, 1, 1.4), "presa", base=False)
    # pinças: braço, antebraço e garra com duas pontas
    for s in (-1, 1):
        n1 = _lado("pinca", s)
        c.osso(n1, "corpo", (s * 4, yc, -5), [0, 40 * s, 0])
        c.bx(n1, (s * 4, yc, -8.5), (2, 2, 7), "quitina", base=False)
        n2 = _lado("pinca2", s)
        c.osso(n2, n1, (s * 4, yc, -12), [0, -70 * s, 0])
        c.bx(n2, (s * 4, yc, -14.5), (2.5, 2.5, 5), "quitina", base=False)
        n3 = _lado("garra_pinca", s)
        c.osso(n3, n2, (s * 4, yc, -17), [0, 0, 0])
        c.bx(n3, (s * 4, yc, -19), (4, 3, 4), "quitina", base=False)
        c.bx(n3, (s * 4 - s * 1, yc, -23), (1.4, 2, 5), "quitina2", base=False)
        c.bx(n3, (s * 4 + s * 1.2, yc, -22.5), (1.2, 1.6, 4), "quitina2", base=False, rot=[0, 15 * s, 0],
             piv=(s * 4, yc, -20))
    _pernas_aranha(c, yc - 0.5, 8, (5, 7, 4), "quitina", z0=-3, dz=2.6, abre=(-30, -10, 10, 35))
    # cauda erguida sobre o dorso com ferrão
    def ferrao(osso, piv, w):
        x, y, z = piv
        c.bx(osso, (x, y - 1, z + 1.5), (2.4, 2.4, 3), "veneno", base=False)
        c.bx(osso, (x, y - 1, z + 3.5), (0.8, 0.8, 3), "garra", base=False, rot=[-60, 0, 0], piv=(x, y - 1, z + 3))
    cauda(c, "corpo", (0, yc + 1.5, 5), 6, 3, 3.2, "quitina", curva=40, afina=0.9, ponta=ferrao)
    for i in range(1, 6):
        c.g.ossos[f"cauda{i}"]["rotation"] = [32, 0, 0]
    return {"arach": True}


# ---------------------------------------------------------------------------
# catálogo
# ---------------------------------------------------------------------------
# k: escala; tipo: bipede / espectro / quad / arach; voa: voa ou flutua

ESPECIES = {
    "afogador": dict(f=sp_afogador, k=0.9, tipo="bipede"),
    "devorador_tumulos": dict(f=sp_devorador, k=1.12, tipo="bipede"),
    "lobisomem": dict(f=sp_lobisomem, k=1.08, tipo="bipede"),
    "harpia": dict(f=sp_harpia, k=0.95, tipo="bipede", voa=True, asas_braco=True),
    "goblin_toca": dict(f=sp_goblin, k=0.9, tipo="bipede"),
    "troll_pedra": dict(f=sp_troll, k=1.25, tipo="bipede"),
    "ciclope": dict(f=sp_ciclope, k=1.3, tipo="bipede"),
    "golem_runas": dict(f=sp_golem, k=1.15, tipo="bipede"),
    "elemental_fogo": dict(f=sp_elemental_fogo, k=1.15, tipo="bipede"),
    "elemental_gelo": dict(f=sp_elemental_gelo, k=1.12, tipo="bipede"),
    "vampiro": dict(f=sp_vampiro, k=1.08, tipo="bipede"),
    "guardiao_bosque": dict(f=sp_guardiao, k=1.2, tipo="bipede"),
    "vampiro_ancestral": dict(f=sp_vampiro_ancestral, k=1.15, tipo="bipede", asas_costas=True),
    "cavaleiro_gelido": dict(f=sp_cavaleiro, k=1.15, tipo="bipede"),
    "rei_espectro": dict(f=sp_rei_espectro, k=1.15, tipo="bipede"),
    "renegado": dict(f=sp_renegado, k=1.0, tipo="bipede"),
    "espectro": dict(f=sp_espectro, k=1.0, tipo="espectro", voa=True),
    "dama_meio_dia": dict(f=sp_dama, k=1.0, tipo="espectro", voa=True),
    "banshee": dict(f=sp_banshee, k=1.0, tipo="espectro", voa=True),
    "sereia": dict(f=sp_sereia, k=1.0, tipo="sereia", voa=True),
    "lobo_sombrio": dict(f=sp_lobo, k=1.05, tipo="quad"),
    "carnical": dict(f=sp_carnical, k=1.0, tipo="quad"),
    "morcego_vampiro": dict(f=sp_morcego, k=0.9, tipo="quad", voa=True, asas_morcego=True),
    "aranha_cripta": dict(f=sp_aranha, k=1.0, tipo="arach"),
    "escorpiao_gigante": dict(f=sp_escorpiao, k=1.0, tipo="arach"),
    "rainha_cripta": dict(f=lambda c: sp_aranha(c, True), k=1.9, tipo="arach"),
}


def construir(ident, eid):
    E = ESPECIES[eid]
    g = Geo(ident)
    c = C(g, E["k"])
    g.osso("raiz", None, [0, 0, 0])
    E["f"](c)
    return g


# ---------------------------------------------------------------------------
# textura
# ---------------------------------------------------------------------------

SOMBRA = {"frente": 1.0, "tras": 0.84, "leste": 0.92, "oeste": 0.92, "topo": 1.12, "baixo": 0.7}


def paleta(cores):
    base, sec, det, olho = (hex_rgb(x) for x in cores)
    return {
        "pele": base, "pele2": sec, "escama": base, "ventre": mix(det, base, 0.35), "escama_pe": mix(det, (120, 90, 40), 0.5),
        "pelo": base, "pelo_claro": mix(base, det, 0.55), "manto": sec, "manto2": mul(sec, 1.25), "trapo": mix(sec, base, 0.3),
        "vestido": mix(base, (250, 246, 232), 0.35), "veu": mix(det, (255, 255, 255), 0.4), "mortalha": mix(base, sec, 0.3),
        "couro": mix(base, (92, 62, 40), 0.55), "roupa": mix(sec, (30, 24, 30), 0.3), "camisa": mix(det, sec, 0.25),
        "metal": mix(base, (170, 176, 186), 0.5), "lamina": (205, 212, 222), "pedra": base, "runa": base,
        "cristal": mix(base, det, 0.25), "gelo": mix(base, (210, 235, 250), 0.35), "chama": base, "brasa": sec,
        "nucleo": det, "quitina": base, "quitina2": mul(sec, 1.3), "abdomen": mix(base, sec, 0.4), "marca": det,
        "osso": (222, 212, 186), "costelas": mix(base, (222, 212, 186), 0.35), "cabelo": mix(sec, det, 0.2),
        "cabelo_branco": (226, 226, 220), "barba": (200, 198, 190), "casca": base, "raiz": mix(base, sec, 0.5),
        "folha": det, "musgo": mix(det, (70, 110, 50), 0.4), "madeira": (110, 78, 48), "barriga": mix(base, det, 0.35),
        "olho": olho, "olho_brilho": olho, "olho_grande": olho, "olho_peixe": olho, "olho_cavidade": olho,
        "dente": (234, 226, 204), "garra": (48, 40, 38), "presa": (230, 220, 200), "boca": (110, 32, 36),
        "nariz": (40, 30, 30), "nadadeira": mix(det, base, 0.3), "membrana": mix(sec, base, 0.35),
        "osso_asa": mul(sec, 0.85), "pena": base, "pena_asa": mix(base, sec, 0.3), "bico": (210, 170, 60),
        "coroa": (214, 172, 64), "coroa_gelo": mix(det, (230, 245, 255), 0.4), "sombra": (8, 6, 12),
        "veneno": (130, 210, 60), "ovo": (220, 214, 190), "fumaca": mul(sec, 0.9), "chifre": mix(det, (60, 50, 40), 0.4),
        "luva": (60, 44, 34), "cinto": (70, 48, 30), "bota": (54, 40, 30), "cicatriz": mix(base, (150, 80, 80), 0.6),
    }


BRILHO = {"olho", "olho_brilho", "olho_grande", "olho_peixe", "olho_cavidade", "nucleo", "chama", "runa", "marca"}


def pintar(g, cores, eid):
    pal = paleta(cores)
    img = Image.new("RGBA", (g.tw * S, g.th * S), (0, 0, 0, 0))
    px = img.load()
    rng = random.Random(sum(ord(ch) * (i + 7) for i, ch in enumerate(eid)))
    for cb in g.cubos:
        for (face, fu, fv, fw, fh, tl, tr, br) in _faces(cb):
            if fw <= 0 or fh <= 0:
                continue
            papel = cb["faces"].get(face, cb["papel"])
            W, H = fw * S, fh * S
            for j in range(H):
                for i in range(W):
                    a = (i + 0.5) / W
                    b = (j + 0.5) / H
                    pt = tuple(tl[q] + (tr[q] - tl[q]) * a + (br[q] - tr[q]) * b for q in range(3))
                    if cb["mascara"] and not cb["mascara"](*pt):
                        continue
                    cor = _cor(papel, face, i, j, W, H, cb, pal, rng, pt)
                    px[fu * S + i, fv * S + j] = cor + (255,)
    return img


def _ruido(x, y, s=1):
    v = math.sin(x * 12.9898 * s + y * 78.233) * 43758.5453
    return v - math.floor(v)


def _cor(papel, face, i, j, W, H, cb, pal, rng, pt):
    sh = SOMBRA[face] * (1 + rng.uniform(-0.04, 0.04))
    lat = face in ("frente", "tras", "leste", "oeste")
    vert = j / max(1, H - 1)  # 0 em cima
    x, y, z = pt
    n = _ruido(round(x * 2), round(y * 2) + round(z * 2) * 7)
    base = pal.get(papel, (200, 0, 200))
    if papel in ("pele", "barriga", "pele2"):
        f = 0.94 + 0.12 * n
        if lat:
            f *= 1.05 - 0.18 * vert  # oclusão embaixo
        if _ruido(round(x), round(y * 0.5), 3) > 0.93:
            f *= 0.86  # manchas
        return mul(base, f * sh)
    if papel in ("pelo", "pelo_claro", "fumaca"):
        # tufos: listras verticais de comprimento variado, pontas mais claras em cima
        col = int(x * 2 + z * 2)
        f = 0.88 + 0.2 * _ruido(col, int(y * 2 / 3))
        if (j + col * 3) % 5 == 0:
            f *= 0.8
        if face == "topo":
            f *= 1.05
        if lat:
            f *= 1.04 - 0.16 * vert
        return mul(base, f * sh)
    if papel in ("escama", "escama_pe"):
        lin = j // 3
        cx = (i + (lin % 2) * 2) % 4
        cy = j % 3
        f = (1.12, 1.02, 0.94)[cy]
        if cx == 0 and cy >= 1:
            f *= 0.76
        if lat:
            f *= 1.04 - 0.12 * vert
        return mul(base, f * sh)
    if papel == "ventre":
        f = 0.75 if j % 4 == 3 else 1.04
        return mul(base, f * sh)
    if papel in ("manto", "manto2", "trapo", "vestido", "veu", "mortalha", "roupa", "camisa"):
        # dobras verticais e barra mais escura
        u = (i / max(1, W - 1))
        dobras = 0.88 + 0.14 * math.sin(u * math.pi * max(2, W / 5))
        f = dobras * (1.06 - 0.22 * vert if lat else 1.0)
        if papel in ("trapo", "mortalha"):
            f *= 0.9 + 0.16 * n
        if papel == "camisa" and abs(i - W / 2) < 1 and face == "frente":
            f *= 0.7  # botões / abertura
        return mul(base, f * sh)
    if papel in ("couro", "luva", "bota", "cinto"):
        f = 0.9 + 0.12 * n
        if j % 7 == 0 and lat:
            f *= 0.78  # costura
        if papel == "couro" and i % 9 == 4 and j % 2 == 0:
            f *= 0.82
        return mul(base, f * sh)
    if papel in ("metal", "coroa", "coroa_gelo"):
        banda = (j // 4) % 2
        f = 1.15 - 0.25 * vert if lat else 1.1
        f *= 1.0 if banda else 0.9
        if j % 4 == 0:
            f *= 1.18  # aresta polida
        if (i % 12 == 3 and j % 8 == 2):
            return mul(base, 1.35)  # rebite
        return mul(base, f * sh)
    if papel == "lamina":
        f = 1.25 - 0.4 * (i / max(1, W - 1)) if W > H else 1.25 - 0.4 * vert
        if i == 0 or j == 0:
            f *= 1.15
        return mul(base, f * sh)
    if papel in ("pedra", "runa"):
        bloco = _ruido(int(x / 2.5), int(y / 2.5) + int(z / 2.5) * 13)
        f = 0.82 + 0.3 * bloco
        if (i % 7 == 0 and n > 0.5) or (j % 6 == 0 and n < 0.4):
            f *= 0.7  # rachaduras
        if lat:
            f *= 1.04 - 0.1 * vert
        cor = mul(base, f * sh)
        if papel == "runa":
            # traços de runa acesos: padrão de glifos em grade
            gi, gj = i % 8, j % 8
            cel = _ruido(i // 8, j // 8, 5)
            if (gi == 3 and 1 < gj < 7 and cel > 0.3) or (gj == 2 and 2 < gi < 7 and cel > 0.5) or \
                    (gi == gj and 1 < gi < 7 and cel > 0.75):
                return pal["olho"]
        return cor
    if papel in ("cristal", "gelo"):
        u = i / max(1, W - 1)
        faceta = ((i + j) // 3) % 3
        f = (1.18, 1.0, 0.86)[faceta] * (1.1 - 0.15 * vert)
        if (i - j) % 9 == 0:
            return mul(mix(base, (255, 255, 255), 0.6), 1.0)
        if papel == "gelo":
            f *= 0.95 + 0.1 * n
        return mul(base, f * sh * (0.95 + 0.1 * u))
    if papel in ("chama", "brasa", "nucleo"):
        # gradiente: base branca-amarela, meio laranja, ponta vermelha
        t = 1 - vert if lat else 0.5
        quente = mix(pal["nucleo"], pal["chama"], min(1, t * 1.4))
        cor = mix(quente, pal["brasa"], max(0, t - 0.55) * 1.8)
        if papel == "brasa":
            f = 0.7 + 0.5 * n
            if n > 0.8:
                return pal["nucleo"]
            return mul(mix(pal["brasa"], (40, 16, 10), 0.4), f)
        if papel == "nucleo":
            return mix(pal["nucleo"], (255, 255, 255), 0.3 * n)
        return mul(cor, 0.92 + 0.16 * n)
    if papel in ("quitina", "quitina2", "abdomen"):
        f = 1.0
        if j % 5 == 4:
            f *= 0.7  # juntas de placas
        if j % 5 == 0:
            f *= 1.2  # brilho
        if lat:
            f *= 1.05 - 0.15 * vert
        if papel == "abdomen" and face in ("topo", "tras", "leste", "oeste"):
            if (i // 3 + j // 3) % 4 == 0:
                f *= 0.8
        return mul(base, f * sh * (0.95 + 0.1 * n))
    if papel == "marca":
        # marca em forma de caveira/ampulheta no abdômen
        u, v = i / max(1, W - 1), j / max(1, H - 1)
        if abs(u - 0.5) < 0.35 * abs(v - 0.5) * 2 + 0.08:
            return pal["marca"]
        return mul(pal["abdomen"], sh)
    if papel in ("osso", "costelas", "osso_asa", "ovo"):
        f = 0.92 + 0.12 * n
        if papel == "costelas" and j % 4 == 3:
            return mul(mix(pal["pele"], (40, 30, 30), 0.5), sh)
        return mul(base, f * sh)
    if papel in ("cabelo", "cabelo_branco", "barba"):
        col = i
        f = 0.82 + 0.3 * _ruido(col, 1, 9)
        if col % 3 == 0:
            f *= 0.86
        return mul(base, f * sh * (1.06 - 0.12 * vert))
    if papel in ("casca", "raiz", "madeira"):
        f = 0.82 + 0.25 * _ruido(i // 2, 3, 2)
        if i % 4 == 0:
            f *= 0.72  # sulcos
        if _ruido(i // 3, j // 5, 4) > 0.92:
            f *= 0.6  # nós
        return mul(base, f * sh)
    if papel in ("folha", "musgo"):
        f = 0.75 + 0.45 * _ruido(i, j, 11)
        cor = base
        if _ruido(i, j, 17) > 0.85:
            cor = mix(base, (220, 210, 90), 0.35)
        return mul(cor, f * sh)
    if papel in ("olho", "olho_brilho"):
        return base if papel == "olho_brilho" or j < H - 1 else mul(base, 0.6)
    if papel == "olho_grande":
        u, v = (i + 0.5) / W, (j + 0.5) / H
        d = math.hypot(u - 0.5, (v - 0.5) * 1.3)
        if d < 0.14:
            return (10, 8, 6)
        if d < 0.32:
            return base
        return (236, 230, 214) if d < 0.48 else (150, 90, 80)
    if papel == "olho_peixe":
        if 0.3 < i / max(1, W - 1) < 0.7 and 0.3 < vert < 0.7 and face in ("leste", "oeste", "frente"):
            return (12, 10, 8)
        return mul(base, 1.05 - 0.2 * vert)
    if papel == "olho_cavidade":
        u, v = (i + 0.5) / W, (j + 0.5) / H
        return base if math.hypot(u - 0.5, v - 0.5) < 0.22 else (12, 10, 16)
    if papel == "nadadeira" or papel == "membrana":
        f = 0.9 + 0.1 * n
        if papel == "nadadeira" and i % 4 == 0:
            return mul(mix(base, (30, 30, 30), 0.35), sh)  # raios
        if papel == "membrana" and ((i + j) % 9 == 0 or (i - 2 * j) % 17 == 0):
            return mul(pal["osso_asa"], sh)
        return mul(base, f * sh)
    if papel in ("pena", "pena_asa"):
        lin = j // 4
        cx = (i + (lin % 2) * 3) % 6
        cy = j % 4
        f = 1.1 - 0.05 * cy
        if cy == 3 and abs(cx - 2.5) < 1.8:
            f *= 0.8
        if cx == 2:
            f *= 0.92
        if papel == "pena_asa":
            f *= 1.05 - 0.3 * vert
        return mul(base, f * sh)
    if papel in ("dente", "presa", "garra", "chifre", "bico", "veneno"):
        t = vert
        if papel in ("garra", "chifre"):
            return mul(mix(base, (200, 190, 170), t * 0.5), sh)
        return mul(base, sh * (1.05 - 0.15 * t))
    if papel == "cicatriz":
        return mul(base, 0.9)
    if papel == "sombra":
        return base
    return mul(base, sh)


def gerar(mon):
    g = construir("geometry.sp." + mon["id"], mon["id"])
    g.empacotar()
    img = pintar(g, mon["cores"], mon["id"])
    return g, img


# ---------------------------------------------------------------------------
# animações
# ---------------------------------------------------------------------------

def _tem(g, nome):
    return nome in g.ossos


def animacoes(mon, g=None):
    eid = mon["id"]
    E = ESPECIES[eid]
    if g is None:
        g = construir("geometry.sp." + eid, eid)
    pre = f"animation.sp.cri.{eid}"
    t = "q.life_time"
    d = "q.modified_distance_moved * 32"
    s = "q.modified_move_speed"
    A = {}
    tipo = E["tipo"]

    def tem(n):
        return _tem(g, n)

    # --- vivo: respiração, olhar, cauda, trapos, cabelos, chamas -----------
    B = {}
    if tem("torso"):
        B["torso"] = {"scale": [f"1 + math.sin({t} * 90) * 0.015", f"1 + math.sin({t} * 90) * 0.02", 1]}
    elif tem("corpo"):
        B["corpo"] = {"scale": [f"1 + math.sin({t} * 90) * 0.015", f"1 + math.sin({t} * 90) * 0.02", 1]}
    if tem("pescoco"):
        B["pescoco"] = {"rotation": ["q.target_x_rotation * 0.3", "q.target_y_rotation * 0.35", 0]}
    if tem("cabeca"):
        B["cabeca"] = {"rotation": [f"q.target_x_rotation * 0.6 + math.sin({t} * 90) * 1.5",
                                    "q.target_y_rotation * 0.55", 0]}
    if tem("mandibula"):
        B["mandibula"] = {"rotation": [f"math.max(0, math.sin({t} * 70)) * 4", 0, 0]}
    for lado, sg in (("_r", -1), ("_l", 1)):
        if tem("braco" + lado) and tipo != "quad":
            B["braco" + lado] = {"rotation": [0, 0, f"{sg} * (math.sin({t} * 80) * 2 + 2)"]}
        if tem("orelha" + lado):
            B["orelha" + lado] = {"rotation": [f"math.max(0, math.sin({t} * 40 + {45 if sg > 0 else 0})) * "
                                               f"math.max(0, math.sin({t} * 300)) * 12", 0, 0]}
    i = 0
    while tem(f"cauda{i}"):
        B[f"cauda{i}"] = {"rotation": [f"math.sin({t} * 60 - {i * 30}) * 2",
                                       f"math.sin({t} * 75 - {i * 35}) * {4 + i * 2}", 0]}
        i += 1
    for k in range(12):
        if tem(f"trapo{k}"):
            B[f"trapo{k}"] = {"rotation": [f"math.sin({t} * 130 + {k * 47}) * 7 + 6", 0, 0]}
        if tem(f"capa{k}"):
            B[f"capa{k}"] = {"rotation": [f"math.sin({t} * 90 + {k * 60}) * 3 + 2", 0, 0]}
        if tem(f"chama{k}"):
            B[f"chama{k}"] = {"rotation": [f"math.sin({t} * 500 + {k * 70}) * 6", 0, f"math.cos({t} * 430 + {k * 50}) * 5"],
                              "scale": [1, f"1 + math.sin({t} * 700 + {k * 90}) * 0.12", 1]}
        if tem(f"tanga{k}"):
            B[f"tanga{k}"] = {"rotation": [f"math.sin({t} * 100 + {k * 50}) * 4", 0, 0]}
        if tem(f"aba{k}"):
            B[f"aba{k}"] = {"rotation": [f"math.sin({t} * 90 + {k * 70}) * 3 + 3", 0, 0]}
    for lado in ("_r", "_l"):
        if tem("orbita" + lado):
            B["orbita" + lado] = {"rotation": [0, f"{t} * {60 if lado == '_r' else -60}", 0]}
        if tem("galho" + lado):
            B["galho" + lado] = {"rotation": [f"math.sin({t} * 40) * 2", 0, 0]}
    if E.get("voa") and tipo in ("espectro", "sereia"):
        B["raiz"] = {"position": [0, f"math.sin({t} * 110) * 1.2 + 1.5", 0]}
    if E.get("voa") and tipo == "sereia":
        B["quadril"] = {"rotation": [f"math.sin({t} * 120) * 6", 0, 0]}
    A[f"{pre}.vivo"] = {"loop": True, "bones": B}

    # --- anda ---------------------------------------------------------------
    B = {}
    if tipo == "bipede":
        for lado, fase in (("_r", 0), ("_l", 180)):
            B["coxa" + lado] = {"rotation": [f"math.cos({d} + {fase}) * 34 * {s}", 0, 0]}
            B["canela" + lado] = {"rotation": [f"math.max(0, math.sin({d} + {fase})) * 32 * {s}", 0, 0]}
            if tem("pe" + lado):
                B["pe" + lado] = {"rotation": [f"-math.max(0, math.sin({d} + {fase})) * 16 * {s}", 0, 0]}
            B["braco" + lado] = {"rotation": [f"-math.cos({d} + {fase}) * 28 * {s}", 0, 0]}
            B["antebraco" + lado] = {"rotation": [f"-math.max(0, -math.cos({d} + {fase})) * 18 * {s}", 0, 0]}
        B["quadril"] = {"position": [0, f"math.abs(math.sin({d})) * 0.9 * {s}", 0],
                        "rotation": [0, f"math.cos({d}) * 6 * {s}", 0]}
        B["torso"] = {"rotation": [0, f"-math.cos({d}) * 8 * {s}", f"math.cos({d}) * 2 * {s}"]}
    elif tipo in ("espectro", "sereia"):
        B["quadril"] = {"rotation": [f"6 * {s}", 0, 0]}
        for k in range(12):
            if tem(f"trapo{k}"):
                B[f"trapo{k}"] = {"rotation": [f"18 * {s} + math.sin({t} * 260 + {k * 40}) * 6 * {s}", 0, 0]}
        for lado, fase in (("_r", 0), ("_l", 180)):
            B["braco" + lado] = {"rotation": [f"-math.cos({d} + {fase}) * 12 * {s} + 10 * {s}", 0, 0]}
    elif tipo == "quad":
        for p, lado, fase in (("frente", "_r", 0), ("tras", "_l", 0), ("frente", "_l", 180), ("tras", "_r", 180)):
            if tem(p + "1" + lado):
                B[p + "1" + lado] = {"rotation": [f"math.cos({d} + {fase}) * 30 * {s}", 0, 0]}
                B[p + "2" + lado] = {"rotation": [f"{'-' if p == 'frente' else ''}math.max(0, math.sin({d} + {fase})) * 30 * {s}", 0, 0]}
        if tem("pe_r"):
            B["pe_r"] = {"rotation": [f"math.cos({d}) * 30 * {s}", 0, 0]}
            B["pe_l"] = {"rotation": [f"-math.cos({d}) * 30 * {s}", 0, 0]}
        B["corpo"] = {"position": [0, f"math.abs(math.sin({d})) * 0.6 * {s}", 0]}
    elif tipo == "arach":
        for k in range(4):
            for lado, sg in (("r", 1), ("l", -1)):
                fase = 0 if (k % 2 == 0) == (lado == "r") else 180
                B[f"perna{k}_{lado}"] = {"rotation": [0, f"math.cos({d} * 1.4 + {fase}) * 20 * {s} * {sg}",
                                                      f"math.max(0, math.sin({d} * 1.4 + {fase})) * 16 * {s} * {sg}"]}
        B["corpo"] = {"position": [0, f"math.abs(math.sin({d} * 2.8)) * 0.4 * {s}", 0]}
    A[f"{pre}.anda"] = {"loop": True, "bones": B}

    # --- golpe (v.attack_time de 0 a 1) ---------------------------------------
    at = "math.sin(v.attack_time * 180)"
    B = {}
    if tipo in ("bipede", "espectro", "sereia"):
        B["braco_r"] = {"rotation": [f"{at} * -110", f"{at} * 20", 0]}
        B["antebraco_r"] = {"rotation": [f"{at} * -30", 0, 0]}
        B["braco_l"] = {"rotation": [f"{at} * -50", 0, 0]}
        B["torso"] = {"rotation": [f"{at} * 12", f"{at} * -18", 0]}
        if tem("mandibula"):
            B["mandibula"] = {"rotation": [f"{at} * 22", 0, 0]}
    else:
        B["cabeca"] = {"rotation": [f"{at} * 22", 0, 0]}
        if tem("mandibula"):
            B["mandibula"] = {"rotation": [f"{at} * 34", 0, 0]}
        if tem("pescoco"):
            B["pescoco"] = {"rotation": [f"{at} * 12", 0, 0]}
        if tem("pinca_r"):
            B["pinca_r"] = {"rotation": [0, f"{at} * -40", 0]}
            B["pinca_l"] = {"rotation": [0, f"{at} * 40", 0]}
            B["cauda0"] = {"rotation": [f"{at} * -25", 0, 0]}
            B["cauda5"] = {"rotation": [f"{at} * -40", 0, 0]}
        if tem("frente1_r"):
            B["frente1_r"] = {"rotation": [f"{at} * -40", 0, 0]}
    A[f"{pre}.golpe"] = {"loop": True, "bones": B}

    # --- voo (asas) -----------------------------------------------------------
    if E.get("asas_braco"):
        B = {}
        for lado, sg in (("_r", -1), ("_l", 1)):
            B["braco" + lado] = {"rotation": [-20, 0, f"{sg} * (75 + math.sin({t} * 420) * 45)"]}
            B["antebraco" + lado] = {"rotation": [14, 0, f"{sg} * math.sin({t} * 420 - 40) * 15"]}
            B["coxa" + lado] = {"rotation": [40, 0, 0]}
            B["canela" + lado] = {"rotation": [-40, 0, 0]}
        B["raiz"] = {"position": [0, f"math.sin({t} * 420 + 60) * 1.2", 0]}
        A[f"{pre}.voo"] = {"loop": True, "bones": B}
    if E.get("asas_morcego"):
        B = {}
        for lado, sg in (("_r", -1), ("_l", 1)):
            B["asa" + lado] = {"rotation": [0, 0, f"{-sg} * math.sin({t} * 520) * 40"]}
            B["asa2" + lado] = {"rotation": [0, 0, f"{-sg} * math.sin({t} * 520 - 50) * 30"]}
        B["corpo"] = {"position": [0, f"math.sin({t} * 520 + 60) * 1.2 + 6", 0]}
        A[f"{pre}.voo"] = {"loop": True, "bones": B}
    if E.get("asas_costas"):
        B = {}
        for lado, sg in (("_r", -1), ("_l", 1)):
            B["asa" + lado] = {"rotation": [0, f"{sg} * math.sin({t} * 60) * 6", 0]}
        A[f"{pre}.asas"] = {"loop": True, "bones": B}

    # --- chefes: rugido (poder 2) e conjuração (poder 3) -----------------------
    if mon.get("chefe"):
        B = {"cabeca": {"rotation": [-28, f"math.sin({t} * 900) * 4", 0]}}
        if tem("mandibula"):
            B["mandibula"] = {"rotation": [f"34 + math.sin({t} * 1500) * 4", 0, 0]}
        if tem("braco_r"):
            B["braco_r"] = {"rotation": [-35, 0, -55]}
            B["braco_l"] = {"rotation": [-35, 0, 55]}
        if tem("torso"):
            B["torso"] = {"rotation": [-12, 0, 0]}
        if tem("corpo"):
            B["corpo"] = {"rotation": [-14, 0, 0]}
        if tipo == "arach":
            for k in (0, 1):
                B[f"perna{k}_r"] = {"rotation": [0, 0, f"-40 + math.sin({t} * 1200) * 6"]}
                B[f"perna{k}_l"] = {"rotation": [0, 0, f"40 - math.sin({t} * 1200) * 6"]}
        if E.get("asas_costas"):
            B["asa_r"] = {"rotation": [0, 35, 0]}
            B["asa_l"] = {"rotation": [0, -35, 0]}
        A[f"{pre}.rugido"] = {"loop": True, "bones": B}
        B = {"cabeca": {"rotation": [-12, 0, 0]}}
        if tem("braco_r"):
            B["braco_r"] = {"rotation": [f"-150 + math.sin({t} * 720) * 8", 0, -18]}
            B["braco_l"] = {"rotation": [f"-150 - math.sin({t} * 720) * 8", 0, 18]}
        if tipo == "arach":
            B["abdomen"] = {"rotation": [f"-20 + math.sin({t} * 600) * 5", 0, 0]}
            B["corpo"] = {"position": [0, f"math.sin({t} * 600) * 0.6", 0]}
        A[f"{pre}.conjura"] = {"loop": True, "bones": B}
    return A


def cliente(mon):
    """(animations, animate) para a entidade do cliente."""
    eid = mon["id"]
    E = ESPECIES[eid]
    pre = f"animation.sp.cri.{eid}"
    anims = {"vivo": f"{pre}.vivo", "anda": f"{pre}.anda", "golpe": f"{pre}.golpe"}
    animate = ["vivo", "golpe"]
    if E.get("asas_braco") or E.get("asas_morcego"):
        anims["voo"] = f"{pre}.voo"
        animate += [{"anda": "q.is_on_ground"}, {"voo": "!q.is_on_ground"}]
    else:
        animate.append("anda")
    if E.get("asas_costas"):
        anims["asas"] = f"{pre}.asas"
        animate.append("asas")
    if mon.get("chefe"):
        anims["rugido"] = f"{pre}.rugido"
        anims["conjura"] = f"{pre}.conjura"
        animate += [{"rugido": "q.property('sp:poder') == 2"}, {"conjura": "q.property('sp:poder') == 3"}]
    return anims, animate


def preview(g, img, pose=None, az=30, el=15, alvo_px=300):
    return _preview_geo(g, img, pose=pose, az=az, el=el, alvo_px=alvo_px)
