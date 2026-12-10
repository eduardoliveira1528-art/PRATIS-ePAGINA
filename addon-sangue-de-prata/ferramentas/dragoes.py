#!/usr/bin/env python3
"""Dracônicos articulados: dragão ancião, serpe, basilisco e grifo.

Em vez de caixas inteiras (corpo, "bico" e asas chapadas), cada criatura tem um esqueleto de verdade:
pescoço em vértebras, cabeça com mandíbula que abre, chifres curvos em três partes, cauda em segmentos
que ondulam em sequência, patas com coxa, canela, pé e garras, e asas com braço, antebraço, mão e dedos
com membranas recortadas entre eles (recorte por transparência, então a asa tem forma de asa).

A textura é pintada com o dobro da resolução normal (2 pixels por unidade do modelo), o que permite
escamas pequenas, placas no ventre, veias nas membranas e chifres com anéis.
"""
import math
import random

from PIL import Image

from modelos import hex_rgb, mix, mul

S = 2  # pixels de textura por unidade do modelo


# ---------------------------------------------------------------------------
# geometria
# ---------------------------------------------------------------------------

class Geo:
    def __init__(self, ident):
        self.ident = ident
        self.ordem = []
        self.ossos = {}
        self.cubos = []

    def osso(self, nome, pai, pivo, rot=None):
        b = {"name": nome, "pivot": [round(v, 3) for v in pivo]}
        if pai:
            b["parent"] = pai
        if rot and any(rot):
            b["rotation"] = [round(v, 2) for v in rot]
        self.ossos[nome] = b
        self.ordem.append(nome)
        return nome

    def cubo(self, osso, o, s, papel, rot=None, piv=None, inflate=0.0, faces=None, mascara=None, t=0.0):
        """faces: papel diferente por face ({"baixo": "ventre"}); mascara(x, y, z) -> bool recorta pixels."""
        s = [max(0, int(round(v))) for v in s]
        c = {"osso": osso, "origin": [round(v, 3) for v in o], "size": s, "papel": papel,
             "faces": faces or {}, "mascara": mascara, "t": t}
        if rot and any(rot):
            c["rotation"] = [round(v, 2) for v in rot]
            c["pivot"] = [round(v, 3) for v in (piv or o)]
        if inflate:
            c["inflate"] = inflate
        self.cubos.append(c)
        return c

    def empacotar(self):
        regs = [(2 * (c["size"][0] + c["size"][2]), c["size"][1] + c["size"][2], c) for c in self.cubos]
        largura = 64
        while any(r[0] > largura for r in regs):
            largura *= 2
        area = sum(r[0] * r[1] for r in regs)
        while area > largura * largura * 0.6:
            largura *= 2
        x = y = linha = 0
        for rw, rh, c in sorted(regs, key=lambda r: (-r[1], -r[0])):
            if x + rw > largura:
                x, y, linha = 0, y + linha, 0
            c["uv"] = [x, y]
            x += rw
            linha = max(linha, rh)
        alt = 32
        while alt < y + linha:
            alt *= 2
        self.tw, self.th = largura, alt
        return largura, alt

    def geometria_json(self):
        bones = []
        idx = {}
        for nome in self.ordem:
            b = dict(self.ossos[nome])
            b["cubes"] = []
            bones.append(b)
            idx[nome] = b
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for c in self.cubos:
            j = {"origin": c["origin"], "size": c["size"], "uv": c["uv"]}
            for k in ("rotation", "pivot", "inflate"):
                if k in c:
                    j[k] = c[k]
            idx[c["osso"]]["cubes"].append(j)
            for i in range(3):
                lo[i] = min(lo[i], c["origin"][i])
                hi[i] = max(hi[i], c["origin"][i] + c["size"][i])
        for b in bones:
            if not b["cubes"]:
                del b["cubes"]
        larg = max(hi[0] - lo[0], hi[2] - lo[2]) / 16.0
        alt = (hi[1] - min(0, lo[1])) / 16.0
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": self.ident, "texture_width": self.tw, "texture_height": self.th,
                            "visible_bounds_width": round(larg + 4, 1), "visible_bounds_height": round(alt + 4, 1),
                            "visible_bounds_offset": [0, round(alt / 2, 2), 0]},
            "bones": bones}]}


# ---------------------------------------------------------------------------
# criaturas
# ---------------------------------------------------------------------------
# Frente = -z, cima = +y, lado direito = -x (mesma convenção dos outros monstros). O modelo é montado
# "esticado" (pescoço, cauda e asas retos) e a pose natural vem das rotações de cada osso.

ESPECIES = {
    # k: escala geral; pernas: 4 ou 2 (a serpe se apoia nas asas); asas: membrana / penas / None
    "dragao_anciao": dict(k=1.0, pernas=4, asas="membrana", cabeca="dragao", pescoco=5, cauda=9, ponta="pa",
                          chifres=3, espinhos=True, crista=False, envergadura=1.0, bate=260),
    "serpe": dict(k=0.6, pernas=2, asas="membrana", cabeca="dragao", pescoco=4, cauda=8, ponta="ferrao",
                  chifres=2, espinhos=True, crista=False, envergadura=1.05, bate=380),
    "basilisco": dict(k=0.62, pernas=4, asas=None, cabeca="dragao", pescoco=3, cauda=9, ponta="fina",
                      chifres=0, espinhos=False, crista=True, envergadura=0, bate=0, baixo=True),
    "grifo": dict(k=0.62, pernas=4, asas="penas", cabeca="aguia", pescoco=3, cauda=5, ponta="tufo",
                  chifres=0, espinhos=False, crista=False, envergadura=0.95, bate=330, felino=True),
}


def _lado(nome, s):
    return nome + ("_r" if s < 0 else "_l")


class Montador:
    def __init__(self, g, E):
        self.g = g
        self.E = E
        self.k = E["k"]

    def n(self, v):
        """posição escalada (meia unidade)"""
        return round(v * self.k * 2) / 2

    def t(self, v, minimo=1):
        """tamanho escalado (inteiro)"""
        return max(minimo, int(round(v * self.k)))

    def P(self, *vs):
        return [self.n(v) for v in vs]

    def T(self, *vs):
        return [self.t(v) for v in vs]


def construir(ident, eid):
    E = ESPECIES[eid]
    g = Geo(ident)
    M = Montador(g, E)
    n, t, P, T = M.n, M.t, M.P, M.T
    baixo = E.get("baixo")
    felino = E.get("felino")
    escama = "pelo" if felino else "escama"

    g.osso("raiz", None, [0, 0, 0])
    # ---------------- tronco ----------------
    yc = 20  # altura do centro do tronco (antes da escala)
    g.osso("corpo", "raiz", P(0, yc, 0))
    if E["pernas"] == 2:
        # serpe: tronco mais curto e inclinado sobre as patas de trás
        g.cubo("corpo", P(-8, yc - 6, -12), T(16, 13, 22), escama, faces={"baixo": "ventre"})
        g.cubo("corpo", P(-7, yc - 7, -15), T(14, 12, 5), escama, faces={"baixo": "ventre", "frente": "ventre"})
    else:
        g.cubo("corpo", P(-9, yc - 6, -13), T(18, 14, 24), escama, faces={"baixo": "ventre"})
        g.cubo("corpo", P(-8, yc - 8, -18), T(16, 13, 7), escama, faces={"baixo": "ventre", "frente": "ventre"})
    g.cubo("corpo", P(-7, yc - 7, -12), [t(14), 0, t(23)], "ventre")
    if E["asas"]:
        for s in (-1, 1):
            g.cubo("corpo", P(-10 if s < 0 else 5, yc + 3, -13), T(5, 5, 8), escama)
    g.osso("quadril", "corpo", P(0, yc + 1, 10))
    g.cubo("quadril", P(-8, yc - 5, 9), T(16, 12, 9), escama, faces={"baixo": "ventre"})
    if E["espinhos"]:
        for i, z in enumerate((-16, -11, -6, -1, 4)):
            alt = 5 if 0 < i < 4 else 4
            g.cubo("corpo", P(-1, yc + 7, z), [t(2), t(alt), t(3)], "chifre", rot=[-32, 0, 0],
                   piv=P(0, yc + 8, z + 1.5), t=0.3)
        for z in (10, 14):
            g.cubo("quadril", P(-1, yc + 6, z), [t(2), t(4), t(3)], "chifre", rot=[-32, 0, 0], piv=P(0, yc + 7, z + 1.5), t=0.3)
    if felino:
        # peito emplumado do grifo
        g.cubo("corpo", P(-7, yc - 9, -19), T(14, 14, 5), "pena", inflate=0.3)

    # ---------------- pescoço ----------------
    npes = E["pescoco"]
    seg = 6
    larg = [9, 8.5, 8, 7.5, 7, 7]
    zp = -15
    yp = yc + 3
    curva = {5: [-34, -16, -2, 12, 22], 4: [-30, -14, 8, 22], 3: [-26, 0, 18]}[npes]
    if baixo:
        curva = [-8, 2, 6]
    pai = "corpo"
    for i in range(npes):
        w = larg[i] * (0.9 if felino else 1)
        nome = f"pescoco{i}"
        g.osso(nome, pai, P(0, yp, zp - i * seg), [curva[i], 0, 0])
        z0 = zp - i * seg - seg - 1
        g.cubo(nome, P(-w / 2, yp - w / 2, z0), [t(w), t(w), t(seg + 1)], "pena" if felino else escama,
               faces={"baixo": "pena" if felino else "ventre"})
        if E["espinhos"]:
            g.cubo(nome, P(-0.5, yp + w / 2 - 0.5, z0 + 3), [t(1), t(3.5 - i * 0.3), t(2)], "chifre", rot=[-30, 0, 0],
                   piv=P(0, yp + w / 2, z0 + 4), t=0.3)
        pai = nome
    zc = zp - npes * seg  # base da cabeça

    # ---------------- cabeça ----------------
    g.osso("cabeca", pai, P(0, yp, zc), [-curva[-1] * 0.4 if not baixo else 0, 0, 0])
    if E["cabeca"] == "aguia":
        _cabeca_aguia(g, M, yp, zc)
    else:
        _cabeca_dragao(g, M, yp, zc, E)

    # ---------------- patas ----------------
    if E["pernas"] == 4:
        for s in (-1, 1):
            _pata_frente(g, M, s, yc, felino or E["cabeca"] == "aguia")
    for s in (-1, 1):
        _pata_tras(g, M, s, yc)

    # ---------------- cauda ----------------
    _cauda(g, M, E, yc)

    # ---------------- asas ----------------
    if E["asas"]:
        for s in (-1, 1):
            _asa(g, M, s, yc, E)
    return g


def _cabeca_dragao(g, M, yp, zc, E):
    n, t, P, T = M.n, M.t, M.P, M.T
    y0 = yp - 4  # base do crânio
    # crânio, focinho (em dois degraus, afinando) e ponte do nariz
    g.cubo("cabeca", P(-5.5, y0 + 1, zc - 9), T(11, 8, 10), "escama", faces={"baixo": "ventre"})
    g.cubo("cabeca", P(-4, y0 + 2, zc - 15), T(8, 5, 7), "escama", faces={"baixo": "boca"})
    g.cubo("cabeca", P(-3.5, y0 + 2, zc - 20), T(7, 4, 6), "escama", faces={"baixo": "boca", "frente": "nariz"})
    g.cubo("cabeca", P(-2.5, y0 + 6, zc - 17), T(5, 1, 9), "escama2")
    # narinas e sobrancelhas (arcos sobre os olhos)
    for s in (-1, 1):
        g.cubo("cabeca", P(-3.5 if s < 0 else 1.5, y0 + 5, zc - 20.5), T(2, 1, 2), "escama2")
        g.cubo("cabeca", P(-6.3 if s < 0 else 2.3, y0 + 8, zc - 10), T(4, 2, 6), "escama2",
               rot=[0, 0, 14 * -s], piv=P(-4 * -s, y0 + 8, zc - 7))
        g.cubo("cabeca", P(-5.8 if s < 0 else 4.8, y0 + 5, zc - 8), T(1, 2, 3), "olho")
        # espinhos das bochechas
        g.cubo("cabeca", P(-6.5 if s < 0 else 5.5, y0 + 2, zc - 3), T(1, 2, 6), "chifre",
               rot=[0, 22 * s, 0], piv=P(-6 * -s, y0 + 3, zc - 3), t=0.4)
    # dentes de cima (presas maiores na frente)
    for s in (-1, 1):
        x = -3.1 if s < 0 else 2.1
        for i, z in enumerate((-19.5, -17, -14.5, -12)):
            alto = 2 if i == 0 else 1
            g.cubo("cabeca", P(x, y0 + 2 - alto, zc + z), [t(1), t(alto), t(1)], "dente")
    # mandíbula
    g.osso("mandibula", "cabeca", P(0, y0 + 2, zc - 2), [6, 0, 0])
    g.cubo("mandibula", P(-3.5, y0 - 1, zc - 19), T(7, 3, 17), "escama", faces={"topo": "boca", "baixo": "ventre"})
    g.cubo("mandibula", P(-4.5, y0 - 1.5, zc - 7), T(9, 3, 6), "escama", faces={"topo": "boca", "baixo": "ventre"})
    for s in (-1, 1):
        x = -3 if s < 0 else 2
        for z in (-18.5, -16, -13.5):
            g.cubo("mandibula", P(x, y0 + 2, zc + z), T(1, 1, 1), "dente")
    if E["espinhos"]:
        for i, z in enumerate((-10, -6)):
            g.cubo("mandibula", P(-0.5, y0 - 3, zc + z), T(1, 2, 3), "chifre", rot=[28, 0, 0], piv=P(0, y0 - 1, zc + z), t=0.5)
    # chifres curvos em três partes
    nc = E["chifres"]
    if nc:
        for s in (-1, 1):
            xb = -3.5 if s < 0 else 3.5
            pai = "cabeca"
            z = zc - 3
            dims = [(3, 6), (2, 6), (1, 5)][:nc]
            rots = [(28, 14 * -s), (-6, 6 * -s), (-30, 0)]
            for i, (w, L) in enumerate(dims):
                nome = _lado(f"chifre{i}", s)
                g.osso(nome, pai, P(xb, y0 + 8, z), [rots[i][0], rots[i][1], 0])
                g.cubo(nome, P(xb - w / 2, y0 + 8 - w / 2, z), [t(w), t(w), t(L)], "chifre", t=0.25 + i * 0.35)
                pai = nome
                z += L
            # chifres menores atrás
            g.cubo("cabeca", P(xb - 0.5 - s * 1.5, y0 + 6, zc - 1), T(1, 1, 4), "chifre", rot=[20, -s * 30, 0],
                   piv=P(xb, y0 + 6.5, zc - 1), t=0.6)
    if E.get("crista"):
        # crista do basilisco: leque fino recortado, do alto do crânio até a nuca
        cr = g.cubo("cabeca", P(0, y0 + 8.5, zc - 11), [0, t(6), t(14)], "crista")
        cy, cz = cr["origin"][1], cr["origin"][2]
        h, d = cr["size"][1], cr["size"][2]

        def leque(x, y, z, cy=cy, cz=cz, h=h, d=d):
            u = (z - cz) / d
            v = (y - cy) / h
            topo = 0.35 + 0.65 * math.sin(math.pi * min(1, u * 1.05)) - 0.18 * abs(math.sin(u * math.pi * 5))
            return v <= topo
        cr["mascara"] = leque
        for s in (-1, 1):
            b = g.cubo("cabeca", P(-6 if s < 0 else 6, y0 + 1, zc - 7), [0, t(5), t(7)], "crista",
                       rot=[0, 25 * s, 0], piv=P(-6 * -s, y0 + 1, zc - 7))
            b["mascara"] = (lambda x, y, z, oy=b["origin"][1], oz=b["origin"][2], h=b["size"][1], d=b["size"][2]:
                            (y - oy) / h <= 0.2 + 0.8 * ((z - oz) / d) - 0.15 * abs(math.sin((z - oz) / d * 9)))


def _cabeca_aguia(g, M, yp, zc):
    n, t, P, T = M.n, M.t, M.P, M.T
    y0 = yp - 4
    g.cubo("cabeca", P(-5, y0 + 1, zc - 9), T(10, 9, 10), "pena", faces={"frente": "pena_clara"})
    g.cubo("cabeca", P(-5.5, y0 + 7, zc - 3), T(11, 4, 5), "pena", inflate=0.3)  # penas da nuca
    for s in (-1, 1):
        g.cubo("cabeca", P(-5.3 if s < 0 else 4.3, y0 + 6, zc - 8), T(1, 2, 2), "olho")
        g.cubo("cabeca", P(-5.8 if s < 0 else 2.8, y0 + 8, zc - 9.5), T(3, 1, 4), "pena", rot=[0, 0, 12 * -s],
               piv=P(-4 * -s, y0 + 8, zc - 7))
        # tufos das "orelhas"
        g.cubo("cabeca", P(-4.5 if s < 0 else 2.5, y0 + 10, zc - 4), T(2, 4, 2), "pena", rot=[-25, 0, 10 * -s],
               piv=P(-3.5 * -s, y0 + 10, zc - 3))
    # bico de cima, curvo (três degraus) e bico de baixo na mandíbula
    g.cubo("cabeca", P(-2.5, y0 + 2, zc - 14), T(5, 6, 5), "bico", t=0.2)
    g.cubo("cabeca", P(-2, y0 + 1, zc - 17), T(4, 6, 3), "bico", t=0.6)
    g.cubo("cabeca", P(-1.5, y0 - 1, zc - 19), T(3, 5, 2), "bico", t=1.0)
    g.cubo("cabeca", P(-2.5, y0 + 2, zc - 14), [t(5), 0, t(5)], "boca")
    g.osso("mandibula", "cabeca", P(0, y0 + 2, zc - 8), [4, 0, 0])
    g.cubo("mandibula", P(-2, y0, zc - 16), T(4, 2, 8), "bico", faces={"topo": "boca"}, t=0.5)


def _pata_frente(g, M, s, yc, aguia=False):
    n, t, P, T = M.n, M.t, M.P, M.T
    x = -8 if s < 0 else 8
    ys = yc + 1
    a = _lado("braco_f", s)
    g.osso(a, "corpo", P(x, ys, -13), [16, 0, 0])
    g.cubo(a, P(x - 2.5, ys - 11, -16), T(5, 12, 6), "pena" if aguia else "escama")
    b = _lado("antebraco_f", s)
    g.osso(b, a, P(x, ys - 10, -13), [-30, 0, 0])
    g.cubo(b, P(x - 2, ys - 19, -15), T(4, 10, 4), "bico" if aguia else "escama", t=0.1)
    c = _lado("mao_f", s)
    g.osso(c, b, P(x, ys - 18.5, -13), [14, 0, 0])
    g.cubo(c, P(x - 2.5, ys - 21, -16.5), T(5, 3, 6), "bico" if aguia else "escama", faces={"baixo": "ventre"}, t=0.2)
    for i in range(3):
        cx = x - 2 + i * 1.6
        g.cubo(c, P(cx - 0.5, ys - 21, -19), T(1, 2, 3), "garra", rot=[22, 0, 0], piv=P(cx, ys - 20, -16.5))
    if aguia:
        g.cubo(c, P(x - 0.5, ys - 21, -14), T(1, 2, 3), "garra", rot=[-22, 0, 0], piv=P(x, ys - 20, -13.5))


def _pata_tras(g, M, s, yc):
    n, t, P, T = M.n, M.t, M.P, M.T
    x = -9 if s < 0 else 9
    yq = yc + 2
    a = _lado("coxa_t", s)
    g.osso(a, "quadril", P(x, yq, 12), [-28, 0, 0])
    g.cubo(a, P(x - 3.5 if s < 0 else x - 3.5, yq - 11, 7), T(7, 14, 10), "escama" if not M.E.get("felino") else "pelo")
    b = _lado("canela_t", s)
    g.osso(b, a, P(x, yq - 10, 12), [58, 0, 0])
    g.cubo(b, P(x - 2, yq - 19, 10), T(4, 10, 4), "escama" if not M.E.get("felino") else "pelo")
    c = _lado("pe_t", s)
    g.osso(c, b, P(x, yq - 18, 12), [-34, 0, 0])
    g.cubo(c, P(x - 1.5, yq - 24, 10.5), T(3, 7, 3), "escama" if not M.E.get("felino") else "pelo")
    d = _lado("dedos_t", s)
    g.osso(d, c, P(x, yq - 23.5, 12), [4, 0, 0])
    g.cubo(d, P(x - 2.5, yq - 25.5, 8), T(5, 2, 6), "escama" if not M.E.get("felino") else "pelo", faces={"baixo": "ventre"})
    for i in range(3):
        cx = x - 2 + i * 1.6
        g.cubo(d, P(cx - 0.5, yq - 25.5, 5.5), T(1, 2, 3), "garra", rot=[22, 0, 0], piv=P(cx, yq - 24.5, 8))


def _cauda(g, M, E, yc):
    n, t, P, T = M.n, M.t, M.P, M.T
    nc = E["cauda"]
    seg = 6
    zq = 16
    yq = yc + 1
    pai = "quadril"
    curvas_x = [-14, -10, -4, 2, 5, 6, 5, 4, 3]
    curvas_y = [0, 5, 8, 6, 0, -6, -9, -7, -4]
    if E.get("felino"):
        curvas_x = [-35, -18, -6, 10, 14]
        curvas_y = [0, 8, 10, 6, 0]
    for i in range(nc):
        f = 1 - i / (nc + 1.5)
        w = max(2, 8 * f) if not E.get("felino") else max(2, 3.5 - i * 0.3)
        nome = f"cauda{i}"
        g.osso(nome, pai, P(0, yq, zq + i * seg), [curvas_x[i % len(curvas_x)], curvas_y[i % len(curvas_y)], 0])
        g.cubo(nome, P(-w / 2, yq - w / 2, zq + i * seg - 0.5), [t(w), t(w), t(seg + 1)],
               "pelo" if E.get("felino") else "escama", faces={"baixo": "ventre"} if not E.get("felino") else None)
        if E["espinhos"] and w > 2.5:
            g.cubo(nome, P(-0.5, yq + w / 2 - 0.5, zq + i * seg + 2), [t(1), t(max(1.5, 3.2 - i * 0.25)), t(2)], "chifre",
                   rot=[-34, 0, 0], piv=P(0, yq + w / 2, zq + i * seg + 3), t=0.3)
        pai = nome
    zf = zq + nc * seg
    ponta = E["ponta"]
    if ponta == "pa":
        # ponta em forma de pá (losango achatado com nervura)
        g.cubo(pai, P(-3, yq - 0.5, zf - 2), T(6, 1, 6), "chifre", rot=[0, 45, 0], piv=P(0, yq, zf + 1), t=0.5)
        g.cubo(pai, P(-0.5, yq - 1, zf - 3), T(1, 2, 9), "chifre", t=0.8)
    elif ponta == "ferrao":
        g.cubo(pai, P(-1, yq - 1, zf - 1), T(2, 2, 4), "veneno")
        g.cubo(pai, P(-0.5, yq - 0.5, zf + 2), T(1, 1, 4), "garra", rot=[-20, 0, 0], piv=P(0, yq, zf + 2))
    elif ponta == "tufo":
        g.cubo(pai, P(-2, yq - 2, zf - 1), T(4, 4, 5), "pena_escura", inflate=0.4)


def _asa(g, M, s, yc, E):
    """Braço, antebraço e mão com quatro dedos; membrana recortada entre os dedos (ou penas, no grifo)."""
    n, t, P, T = M.n, M.t, M.P, M.T
    k = M.k * E["envergadura"]
    penas = E["asas"] == "penas"
    mem = "pena_asa" if penas else "membrana"

    def Z(v):
        return round(v * k * 2) / 2

    def L(v):
        return max(1, int(round(v * k)))

    ya = M.n(yc + 7)
    za = Z(-10)
    ombro = [9 * s * M.k, ya, za]
    # direita (-x): s = -1; todos os comprimentos crescem para s * x
    b1 = _lado("asa", s)
    g.osso(b1, "corpo", ombro)
    l1, l2 = 13 * k, 17 * k
    x1 = ombro[0] + s * l1
    x2 = x1 + s * l2

    def faixa(osso, xa, xb, y, z, larg, alt, papel, tt=0.0):
        lo, hi = min(xa, xb), max(xa, xb)
        g.cubo(osso, [lo, y - alt / 2, z - larg / 2], [max(1, int(round(hi - lo))), max(1, int(round(alt))), max(1, int(round(larg)))],
               papel, t=tt)

    faixa(b1, ombro[0], x1, ya, za, max(2, 3 * k), max(2, 3 * k), "escama" if not penas else "pena")
    b2 = _lado("asa2", s)
    g.osso(b2, b1, [x1, ya, za])
    faixa(b2, x1, x2, ya, za, max(1, 2 * k), max(1, 2 * k), "escama" if not penas else "pena")
    # garra do polegar no "pulso"
    if not penas:
        g.cubo(b2, [x2 - L(2) if s > 0 else x2, ya - 0.5, za - L(3)], [L(2), 1, L(3)], "garra")
    b3 = _lado("asa3", s)
    g.osso(b3, b2, [x2, ya, za])
    # dedos: ângulo a partir da direção da asa, abrindo para trás (+z)
    angs = [6, 26, 48, 72] if not penas else [4, 22, 42, 64]
    comps = [27, 25, 21, 15] if not penas else [22, 21, 19, 15]
    comps = [c * k for c in comps]
    espessura = max(1, round(1 * k))
    pontas = []
    for i, (a, c) in enumerate(zip(angs, comps)):
        if not penas:
            # dedo: barra fina girada no plano da asa
            ox = x2 if s > 0 else x2 - c
            g.cubo(b3, [ox, ya - espessura / 2, za - espessura / 2], [L(c / k), espessura, espessura], "osso_asa",
                   rot=[0, a * s, 0], piv=[x2, ya, za])
        r = math.radians(a)
        pontas.append((x2 + s * c * math.cos(r), za + c * math.sin(r)))

    # membranas entre dedos consecutivos (no osso da mão): retângulo no plano da asa, girado junto com o
    # dedo da frente, recortado em triângulo com a borda de fuga levemente curva
    for i in range(len(angs) - 1):
        a, b = math.radians(angs[i]), math.radians(angs[i + 1])
        ca, cb = comps[i], comps[i + 1]
        d = b - a
        tip_b = (cb * math.cos(d), cb * math.sin(d))  # no referencial do dedo a (u para fora, v para trás)
        U = max(ca, tip_b[0]) + 0.5
        V = tip_b[1] + 0.5
        ox = x2 if s > 0 else x2 - math.ceil(U)
        c = g.cubo(b3, [ox, ya, za], [math.ceil(U), 0, math.ceil(V)], mem, rot=[0, angs[i] * s, 0], piv=[x2, ya, za])
        c["mascara"] = _mascara_setor(x2, za, s, ca, tip_b, penas)
    # membrana do antebraço até o último dedo e o corpo; e do braço até o corpo
    ult = pontas[-1]
    zfuga = Z(10)
    ox = min(x1, ult[0])
    lx = abs(ult[0] - x1)
    if s > 0:
        ox = x1
    c = g.cubo(b2, [ox, ya, za], [int(math.ceil(lx)), 0, int(math.ceil(max(ult[1], zfuga) - za))], mem)
    c["mascara"] = _mascara_poligono([(x2, za), ult, (x1, zfuga), (x1, za)], s, penas, borda=(1, 2))
    ox = min(ombro[0], x1)
    zcorpo = Z(14)
    c = g.cubo(b1, [ox, ya, za], [int(math.ceil(abs(x1 - ombro[0]))), 0, int(math.ceil(zcorpo - za))], mem)
    c["mascara"] = _mascara_poligono([(x1, za), (x1, zfuga), (ombro[0], zcorpo), (ombro[0], za)], s, penas, borda=(1, 2))


def _mascara_setor(x2, za, s, ca, tip_b, penas):
    """Recorte do painel entre dois dedos, em coordenadas do modelo antes da rotação do cubo."""
    bx, bz = tip_b

    def f(x, y, z):
        u = (x - x2) * s  # para fora ao longo do dedo da frente
        v = z - za        # para trás
        if u < 0 or v < 0:
            return False
        # dentro do ângulo entre os dedos
        if v * bx > u * bz + 0.3:
            return False
        # borda de fuga entre as pontas (ca, 0) -> (bx, bz), com curva para dentro
        ex, ez = bx - ca, bz
        lado = (u - ca) * ez - v * ex  # > 0 fora
        comp = math.hypot(ex, ez)
        tpar = ((u - ca) * ex + v * ez) / (comp * comp)
        if penas:
            # penas: pontas serrilhadas
            cava = 1.2 * abs(math.sin(tpar * math.pi * 5))
        else:
            cava = 0.16 * comp * math.sin(math.pi * max(0, min(1, tpar)))
        return lado / comp <= -cava + 0.3
    return f


def _mascara_poligono(pts, s, penas, borda=(1, 2)):
    """Polígono convexo (em x, z); a aresta 'borda' (índices) é a borda de fuga, curva para dentro."""
    def dentro(x, z):
        sinal = None
        for i in range(len(pts)):
            ax, az = pts[i]
            bx, bz = pts[(i + 1) % len(pts)]
            cr = (bx - ax) * (z - az) - (bz - az) * (x - ax)
            if abs(cr) < 1e-9:
                continue
            sg = cr > 0
            if sinal is None:
                sinal = sg
            elif sg != sinal:
                return False
        return True

    (ax, az), (bx, bz) = pts[borda[0]], pts[borda[1]]
    comp = math.hypot(bx - ax, bz - az) or 1

    def f(x, y, z):
        if not dentro(x, z):
            return False
        tpar = ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / (comp * comp)
        dist = abs((bx - ax) * (z - az) - (bz - az) * (x - ax)) / comp
        if penas:
            cava = 1.2 * abs(math.sin(tpar * math.pi * 4))
        else:
            cava = 0.14 * comp * math.sin(math.pi * max(0, min(1, tpar)))
        return dist >= cava - 0.2
    return f


# ---------------------------------------------------------------------------
# textura
# ---------------------------------------------------------------------------

def _faces(c):
    """(nome, x0, y0, largura, altura em px, cantos sup-esq / sup-dir / inf-dir) de cada face do cubo,
    com a mesma orientação do box-UV do jogo."""
    u, v = c["uv"]
    w, h, d = c["size"]
    ox, oy, oz = c["origin"]
    x0, x1, y0, y1, z0, z1 = ox, ox + w, oy, oy + h, oz, oz + d
    return [
        ("frente", u + d, v + d, w, h, (x1, y1, z0), (x0, y1, z0), (x0, y0, z0)),
        ("tras", u + 2 * d + w, v + d, w, h, (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)),
        ("leste", u, v + d, d, h, (x1, y1, z1), (x1, y1, z0), (x1, y0, z0)),
        ("oeste", u + d + w, v + d, d, h, (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)),
        ("topo", u + d, v, w, d, (x1, y1, z1), (x0, y1, z1), (x0, y1, z0)),
        ("baixo", u + d + w, v, w, d, (x1, y0, z0), (x0, y0, z0), (x0, y0, z1)),
    ]


SOMBRA = {"frente": 1.0, "tras": 0.86, "leste": 0.92, "oeste": 0.92, "topo": 1.1, "baixo": 0.72}


def paleta(cores, eid):
    base, sec, det, olho = (hex_rgb(c) for c in cores)
    ventre = mul(mix(det, base, 0.55), 0.9)
    return {
        "escama": base, "escama2": mul(sec, 1.15), "ventre": ventre, "dorso": mul(sec, 0.9),
        "chifre0": mix(mul(sec, 0.7), (60, 45, 35), 0.4), "chifre1": (226, 214, 186),
        "dente": (236, 230, 210), "garra": (52, 44, 40), "olho": olho, "boca": (120, 34, 38),
        "membrana": mix(sec, base, 0.4), "veia": mul(sec, 0.6),
        "pena": base, "pena_clara": mix(sec, (250, 245, 235), 0.3), "pena_escura": mul(base, 0.6),
        "pena_asa": mix(base, det, 0.2), "bico": det, "pelo": mix(base, det, 0.25),
        "crista": olho, "veneno": (120, 200, 60), "osso_asa": mul(sec, 0.85),
    }


def pintar(g, cores, eid):
    pal = paleta(cores, eid)
    img = Image.new("RGBA", (g.tw * S, g.th * S), (0, 0, 0, 0))
    px = img.load()
    rng = random.Random(sum(ord(ch) * (i + 3) for i, ch in enumerate(eid)))
    for c in g.cubos:
        for (face, fu, fv, fw, fh, tl, tr, br) in _faces(c):
            if fw <= 0 or fh <= 0:
                continue
            papel = c["faces"].get(face, c["papel"])
            W, H = fw * S, fh * S
            for j in range(H):
                for i in range(W):
                    a = (i + 0.5) / W
                    b = (j + 0.5) / H
                    pt = tuple(tl[q] + (tr[q] - tl[q]) * a + (br[q] - tr[q]) * b for q in range(3))
                    if c["mascara"] and not c["mascara"](*pt):
                        continue
                    cor = _cor(papel, face, i, j, W, H, c, pal, rng)
                    if cor is None:
                        continue
                    px[fu * S + i, fv * S + j] = cor + (255,)
    return img


def _cor(papel, face, i, j, W, H, c, pal, rng):
    sh = SOMBRA[face] * (1 + rng.uniform(-0.05, 0.05))
    vert = j / max(1, H - 1)
    lateral = face in ("frente", "tras", "leste", "oeste")
    if papel in ("escama", "escama2"):
        base = pal[papel]
        if lateral and papel == "escama":
            # dorso mais escuro, flancos mais claros perto do ventre
            base = mix(pal["dorso"], base, min(1, 0.35 + vert * 0.9))
        elif face == "topo":
            base = mix(pal["dorso"], base, 0.35)
        # escamas: células 4x3 alternadas, com brilho em cima e sombra na borda de baixo
        lin = j // 3
        cx = (i + (lin % 2) * 2) % 4
        cy = j % 3
        # cada escama é um "U": brilho no meio, contorno escuro só nas laterais e no fundo do U
        f = (1.12, 1.03, 0.97)[cy]
        if cx == 0 and cy >= 1:
            f *= 0.74
        elif cy == 2 and cx == 1:
            f *= 0.86
        if rng.random() < 0.05:
            f *= 1.12
        return mul(base, f * sh)
    if papel == "ventre":
        base = pal["ventre"]
        f = 0.74 if j % 4 == 3 else (1.06 if j % 4 == 0 else 1.0)
        if i % 9 == 0 and face == "baixo":
            f *= 0.92
        return mul(base, f * sh)
    if papel == "chifre":
        # gradiente da base escura para a ponta clara, com anéis
        tt = c["t"]
        comprimento = max(W, H)
        pos = (i if W >= H else j) / max(1, comprimento - 1)
        if face in ("leste", "oeste", "topo", "baixo"):
            pos = 1 - pos if face in ("leste", "topo") else pos
        q = min(1, max(0, tt * 0.7 + pos * 0.4))
        base = mix(pal["chifre0"], pal["chifre1"], q)
        f = 0.82 if (i + j * 0 if W >= H else j) % 3 == 0 else 1.0
        return mul(base, f * sh)
    if papel == "dente":
        return mul(pal["dente"], sh * (0.9 if j == H - 1 else 1.0))
    if papel == "garra":
        return mul(mix(pal["garra"], (210, 200, 180), j / max(1, H) * 0.5), sh)
    if papel == "olho":
        base = pal["olho"]
        meio = W // 2
        if face in ("leste", "oeste"):
            if i == meio or (i == meio - 1 and W > 3):
                return (20, 12, 8) if 0 < j < H - 1 else mul(base, 0.6)
            if j == 0 and i == 1:
                return (255, 250, 220)
            return mul(base, 1.0 if j < H / 2 else 0.85)
        return mul(base, 0.5)
    if papel == "boca":
        f = 0.8 + 0.2 * (1 - vert)
        if i % 5 == 0:
            f *= 0.85
        return mul(pal["boca"], f)
    if papel == "nariz":
        base = mix(pal["dorso"], pal["escama"], 0.6)
        if j < H * 0.45 and (W * 0.12 < i < W * 0.3 or W * 0.7 < i < W * 0.88):
            return (18, 10, 10)
        return mul(base, sh)
    if papel == "membrana":
        base = pal["membrana"]
        f = 0.9 + 0.15 * math.sin(i * 0.9) * 0.3
        # veias: linhas finas em diagonal
        if (i + j) % 11 == 0 or (i - j * 2) % 23 == 0:
            return mul(pal["veia"], sh)
        if face == "baixo":
            base = mix(base, pal["ventre"], 0.25)
        return mul(base, f * (0.98 if face == "topo" else 1.0) * (1 + rng.uniform(-0.04, 0.04)))
    if papel in ("pena", "pena_clara", "pena_escura", "pena_asa", "pelo"):
        base = pal[papel]
        if papel == "pelo":
            f = 1.0 if (i * 3 + j * 5) % 7 else 0.84
            if rng.random() < 0.1:
                f *= 1.1
            return mul(base, f * sh)
        # penas: escamas largas em V
        # penas: pontas arredondadas sobrepostas, cada fileira cobrindo a de baixo
        lin = j // 4
        cx = (i + (lin % 2) * 3) % 6
        cy = j % 4
        f = 1.1 - 0.05 * cy
        borda = abs(cx - 2.5) / 2.5  # 0 no centro da pena, 1 nas laterais
        if cy == 3 and borda < 0.7:
            f *= 0.82
        elif cy >= 2 and borda > 0.8:
            f *= 0.86
        if cx == 2 and cy < 3:
            f *= 0.94  # haste da pena
        if papel == "pena_asa":
            if i % 4 == 0:
                f *= 0.82
            base = mix(base, pal["pena_escura"], min(1, b_lin(j, H) * 0.7))
        return mul(base, f * sh)
    if papel == "bico":
        tt = c["t"]
        base = mix(pal["bico"], mul(pal["bico"], 0.55), tt * 0.6)
        return mul(base, sh * (1.05 if j % 5 else 0.9))
    if papel == "crista":
        base = pal["crista"]
        f = 0.75 + 0.35 * (1 - vert)
        if i % 3 == 0:
            f *= 0.8
        return mul(base, f)
    if papel == "veneno":
        return mul(pal["veneno"], sh * (1.15 if (i + j) % 3 == 0 else 0.9))
    if papel == "osso_asa":
        return mul(pal["osso_asa"], sh * (1.08 if j % 2 == 0 else 0.92))
    return mul(pal.get(papel, (200, 0, 200)), sh)


def b_lin(j, H):
    return j / max(1, H - 1)


def gerar(mon):
    g = construir("geometry.sp." + mon["id"], mon["id"])
    g.empacotar()
    img = pintar(g, mon["cores"], mon["id"])
    return g, img


# ---------------------------------------------------------------------------
# animações (Molang): ondas que correm pelo pescoço e pela cauda, passada, voo e mordida
# ---------------------------------------------------------------------------

def _soma(*partes):
    p = [x for x in partes if x not in (0, "0", None, "")]
    return " + ".join(f"({x})" for x in p) if p else 0


def animacoes(mon):
    eid = mon["id"]
    E = ESPECIES[eid]
    pre = f"animation.sp.drag.{eid}"
    t = "q.life_time"
    d = "q.modified_distance_moved * 30"
    s = "q.modified_move_speed"
    A = {}

    # --- sempre: respiração, olhar e ondulação da cauda ---
    ossos = {}
    npes = E["pescoco"]
    for i in range(npes):
        ossos[f"pescoco{i}"] = {"rotation": [
            f"math.sin({t} * 80 - {i * 25}) * 1.6 + q.target_x_rotation * {0.35 / npes:.3f}",
            f"q.target_y_rotation * {0.6 / npes:.3f}", 0]}
    ossos["cabeca"] = {"rotation": [f"math.sin({t} * 80 - {npes * 25}) * 2 + q.target_x_rotation * 0.5",
                                    "q.target_y_rotation * 0.4", 0]}
    ossos["mandibula"] = {"rotation": [f"math.max(0, math.sin({t} * 80)) * 4", 0, 0]}
    for i in range(E["cauda"]):
        amp = 3 + i * 1.1
        ossos[f"cauda{i}"] = {"rotation": [f"math.sin({t} * 55 - {i * 28}) * 1.5",
                                           f"math.sin({t} * 70 - {i * 32}) * {amp:.1f}", 0]}
    ossos["corpo"] = {"scale": [f"1 + math.sin({t} * 80) * 0.012", f"1 + math.sin({t} * 80) * 0.018", 1]}
    A[f"{pre}.vivo"] = {"loop": True, "bones": ossos}

    # --- passada no chão ---
    ossos = {}
    if E["pernas"] == 4:
        pares = (("f", "_r", 0), ("t", "_l", 0), ("f", "_l", 180), ("t", "_r", 180))
    else:
        pares = (("t", "_r", 0), ("t", "_l", 180))
    for pata, lado, fase in pares:
        if pata == "f":
            ossos["braco_f" + lado] = {"rotation": [f"math.cos({d} + {fase}) * 26 * {s}", 0, 0]}
            ossos["antebraco_f" + lado] = {"rotation": [f"-math.max(0, math.sin({d} + {fase})) * 34 * {s}", 0, 0]}
            ossos["mao_f" + lado] = {"rotation": [f"math.max(0, math.sin({d} + {fase})) * 20 * {s}", 0, 0]}
        else:
            ossos["coxa_t" + lado] = {"rotation": [f"math.cos({d} + {fase}) * 28 * {s}", 0, 0]}
            ossos["canela_t" + lado] = {"rotation": [f"math.max(0, math.sin({d} + {fase})) * 30 * {s}", 0, 0]}
            ossos["pe_t" + lado] = {"rotation": [f"-math.max(0, math.sin({d} + {fase})) * 20 * {s}", 0, 0]}
    ossos["corpo"] = {"rotation": [0, 0, f"math.cos({d}) * 3 * {s}"],
                      "position": [0, f"math.abs(math.sin({d})) * 0.8 * {s}", 0]}
    ossos["pescoco0"] = {"rotation": [0, f"math.sin({d}) * 4 * {s}", 0]}
    for i in range(E["cauda"]):
        ossos[f"cauda{i}"] = {"rotation": [0, f"math.sin({d} - {i * 40}) * {4 + i}* {s}", 0]}
    A[f"{pre}.anda"] = {"loop": True, "bones": ossos}

    # --- mordida (v.attack_time vai de 0 a 1 durante o golpe) ---
    ossos = {"mandibula": {"rotation": ["math.sin(v.attack_time * 180) * 38", 0, 0]},
             "cabeca": {"rotation": ["math.sin(v.attack_time * 180) * -14", 0, 0]},
             f"pescoco{npes - 1}": {"rotation": ["math.sin(v.attack_time * 180) * 16", 0, 0]},
             "pescoco0": {"rotation": ["math.sin(v.attack_time * 180) * 10", 0, 0]}}
    A[f"{pre}.morde"] = {"loop": True, "bones": ossos}

    if E["asas"]:
        W = E["bate"]
        ossos = {}
        for lado, sg in (("_r", 1), ("_l", -1)):
            # bater de asas: braço, antebraço e mão com atraso crescente (a ponta "chicoteia")
            ossos["asa" + lado] = {"rotation": [0, f"math.cos({t} * {W}) * 6 * {sg}",
                                                f"math.sin({t} * {W}) * 40 * {sg} + {6 * sg}"]}
            ossos["asa2" + lado] = {"rotation": [0, f"math.cos({t} * {W} - 30) * 8 * {sg}",
                                                 f"math.sin({t} * {W} - 50) * 24 * {sg}"]}
            ossos["asa3" + lado] = {"rotation": [0, 0, f"math.sin({t} * {W} - 100) * 22 * {sg}"]}
            if E["pernas"] == 4:
                ossos["braco_f" + lado] = {"rotation": [48, 0, 0]}
                ossos["antebraco_f" + lado] = {"rotation": [-60, 0, 0]}
            ossos["coxa_t" + lado] = {"rotation": [48, 0, 0]}
            ossos["canela_t" + lado] = {"rotation": [-10, 0, 0]}
            ossos["pe_t" + lado] = {"rotation": [30, 0, 0]}
        ossos["raiz"] = {"position": [0, f"math.sin({t} * {W} + 60) * 1.4", 0]}
        ossos["corpo"] = {"rotation": [f"math.sin({t} * {W} + 60) * 2", 0, 0]}
        ossos["pescoco0"] = {"rotation": [20, 0, 0]}
        ossos["pescoco1"] = {"rotation": [8, 0, 0]}
        ossos["cabeca"] = {"rotation": [-12, 0, 0]}
        ossos["cauda0"] = {"rotation": [12, 0, 0]}
        ossos["cauda1"] = {"rotation": [6, 0, 0]}
        A[f"{pre}.voo"] = {"loop": True, "bones": ossos}
        # asas recolhidas no chão (braço para cima e para trás, antebraço dobrado junto ao corpo)
        ossos = {}
        for lado, sg in (("_r", 1), ("_l", -1)):
            ossos["asa" + lado] = {"rotation": [0, f"{-65 * sg}", f"{-40 * sg} + math.sin({t} * 80) * 2 * {sg}"]}
            ossos["asa2" + lado] = {"rotation": [0, f"{155 * sg}", f"{15 * sg}"]}
            ossos["asa3" + lado] = {"rotation": [0, f"{-160 * sg}", 0]}
        A[f"{pre}.recolhe"] = {"loop": True, "bones": ossos}
    if mon.get("fogo"):
        A[f"{pre}.sopro"] = {"loop": True, "bones": {
            "mandibula": {"rotation": [f"40 + math.sin({t} * 1400) * 3", 0, 0]},
            "cabeca": {"rotation": [-18, 0, 0]},
            "pescoco0": {"rotation": [14, 0, 0]},
            f"pescoco{npes - 1}": {"rotation": [12, 0, 0]},
        }}
    if mon.get("chefe"):
        # rugido da troca de fase: cabeça para o alto, boca escancarada, asas abertas e tremendo
        ossos = {"mandibula": {"rotation": [f"42 + math.sin({t} * 1800) * 4", 0, 0]},
                 "cabeca": {"rotation": [-30, f"math.sin({t} * 600) * 4", 0]},
                 "pescoco0": {"rotation": [-18, 0, 0]}, "pescoco1": {"rotation": [-10, 0, 0]},
                 "corpo": {"rotation": [-8, 0, 0]}}
        if E["asas"]:
            for lado, sg in (("_r", 1), ("_l", -1)):
                ossos["asa" + lado] = {"rotation": [0, f"{-10 * sg}", f"{-30 * sg} + math.sin({t} * 1500) * 3"]}
                ossos["asa2" + lado] = {"rotation": [0, 0, f"{-10 * sg}"]}
        A[f"{pre}.rugido"] = {"loop": True, "bones": ossos}
    return A


def controlador(mon):
    eid = mon["id"]
    pre = f"animation.sp.drag.{eid}"
    return {f"controller.animation.sp.drag.{eid}": {
        "initial_state": "chao",
        "states": {
            "chao": {"animations": ["anda", "recolhe"], "transitions": [{"voo": "!q.is_on_ground"}], "blend_transition": 0.4},
            "voo": {"animations": ["voo"], "transitions": [{"chao": "q.is_on_ground"}], "blend_transition": 0.4},
        }}}, pre


def cliente(mon):
    """(animations, animate) para a entidade do cliente."""
    eid = mon["id"]
    E = ESPECIES[eid]
    pre = f"animation.sp.drag.{eid}"
    anims = {"vivo": f"{pre}.vivo", "anda": f"{pre}.anda", "morde": f"{pre}.morde"}
    animate = ["vivo", "morde"]
    if E["asas"]:
        anims.update(voo=f"{pre}.voo", recolhe=f"{pre}.recolhe", movimento=f"controller.animation.sp.drag.{eid}")
        animate.append("movimento")
    else:
        animate.append("anda")
    if mon.get("fogo"):
        anims["sopro"] = f"{pre}.sopro"
        animate.append({"sopro": "q.property('sp:poder') == 1"})
    if mon.get("chefe"):
        anims["rugido"] = f"{pre}.rugido"
        animate.append({"rugido": "q.property('sp:poder') == 2"})
    return anims, animate


# ---------------------------------------------------------------------------
# pré-visualização 3D (rasterização simples por "pontos" de textura, com z-buffer)
# ---------------------------------------------------------------------------

def _rot(r):
    """Matriz de rotação de um osso/cubo, na mesma convenção do jogo (x e y invertidos, ordem ZYX)."""
    ax, ay, az = (math.radians(v) for v in (-r[0], -r[1], r[2]))
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = [[1, 0, 0], [0, cx, -sx], [0, sx, cx]]
    Ry = [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]
    Rz = [[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]
    return _mm(_mm(Rz, Ry), Rx)


def _mm(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _mv(m, v):
    return [sum(m[i][k] * v[k] for k in range(3)) for i in range(3)]


def _transf(R, piv, base):
    """compõe: p -> base(piv + R (p - piv))"""
    Rb, tb = base

    def f(p):
        q = _mv(R, [p[i] - piv[i] for i in range(3)])
        q = [q[i] + piv[i] for i in range(3)]
        return [a + b for a, b in zip(_mv(Rb, q), tb)]
    # representa como (matriz, translação)
    M = _mm(Rb, R)
    t = [a - b for a, b in zip(_mv(Rb, piv), _mv(M, piv))]
    t = [t[i] + tb[i] for i in range(3)]
    return (M, t)


def preview(g, img, pose=None, az=35, el=20, alvo_px=520):
    pose = pose or {}
    ident = ([[1, 0, 0], [0, 1, 0], [0, 0, 1]], [0, 0, 0])
    mundo = {}
    for nome in g.ordem:
        b = g.ossos[nome]
        r = list(b.get("rotation", [0, 0, 0]))
        if nome in pose:
            r = [r[i] + pose[nome][i] for i in range(3)]
        base = mundo[b["parent"]] if b.get("parent") else ident
        mundo[nome] = _transf(_rot(r), b["pivot"], base)
    a, e = math.radians(az), math.radians(el)
    frente = [math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)]  # da cena para a câmera
    direita = [-math.cos(a), 0, -math.sin(a)]
    cima = [frente[1] * direita[2] - frente[2] * direita[1], frente[2] * direita[0] - frente[0] * direita[2],
            frente[0] * direita[1] - frente[1] * direita[0]]
    if cima[1] < 0:
        cima = [-v for v in cima]
    src = img.load()
    pts = []
    luz = [-0.5, 0.8, -0.4]
    for c in g.cubos:
        M, t = mundo[c["osso"]]
        if "rotation" in c:
            M, t = _transf(_rot(c["rotation"]), c["pivot"], (M, t))
        for (face, fu, fv, fw, fh, tl, tr, br) in _faces(c):
            if fw <= 0 or fh <= 0:
                continue
            W, H = fw * S, fh * S
            # normal da face no mundo (para luz)
            du = [tr[i] - tl[i] for i in range(3)]
            dv = [br[i] - tr[i] for i in range(3)]
            nrm = [du[1] * dv[2] - du[2] * dv[1], du[2] * dv[0] - du[0] * dv[2], du[0] * dv[1] - du[1] * dv[0]]
            nw = _mv(M, nrm)
            nw[0] = -nw[0]
            ln = math.sqrt(sum(v * v for v in nw)) or 1
            dif = abs(sum(nw[i] * luz[i] for i in range(3)) / ln)
            k = 0.62 + 0.5 * dif
            for j in range(H):
                for i in range(W):
                    px = src[fu * S + i, fv * S + j]
                    if px[3] < 128:
                        continue
                    aa, bb = (i + 0.5) / W, (j + 0.5) / H
                    p = [tl[q] + du[q] * aa + dv[q] * bb for q in range(3)]
                    w = [x + y for x, y in zip(_mv(M, p), t)]
                    w[0] = -w[0]  # o jogo espelha x
                    pts.append((sum(w[q] * direita[q] for q in range(3)), sum(w[q] * cima[q] for q in range(3)),
                                sum(w[q] * frente[q] for q in range(3)), tuple(min(255, int(v * k)) for v in px[:3])))
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    larg, alt = max(xs) - min(xs), max(ys) - min(ys)
    esc = alvo_px / max(larg, alt)
    Wt, Ht = int(larg * esc) + 8, int(alt * esc) + 8
    zb = [[-1e9] * Wt for _ in range(Ht)]
    out = Image.new("RGBA", (Wt, Ht), (0, 0, 0, 0))
    po = out.load()
    rad = max(1, int(math.ceil(esc / S * 0.75)))
    x0, y1 = min(xs), max(ys)
    for (x, y, z, cor) in pts:
        X = int((x - x0) * esc) + 4
        Y = int((y1 - y) * esc) + 4
        for yy in range(Y - rad + 1, Y + rad):
            if 0 <= yy < Ht:
                linha = zb[yy]
                for xx in range(X - rad + 1, X + rad):
                    if 0 <= xx < Wt and z > linha[xx]:
                        linha[xx] = z
                        po[xx, yy] = cor + (255,)
    return out
