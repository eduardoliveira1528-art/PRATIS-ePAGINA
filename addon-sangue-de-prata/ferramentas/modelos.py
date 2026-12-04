# -*- coding: utf-8 -*-
"""Geração procedural de modelos (geometria Bedrock) e texturas dos monstros.

Cada monstro usa um "esqueleto" (rig) — bípede, quadrúpede, aracnídeo ou
espectro — com proporções próprias. As texturas são pintadas cubo a cubo
seguindo o layout "box UV" do Bedrock, então o resultado é sempre coerente
com a geometria.
"""
import random
from PIL import Image

# ----------------------------------------------------------------------------
# utilidades de cor
# ----------------------------------------------------------------------------

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mul(c, f):
    return tuple(max(0, min(255, int(round(v * f)))) for v in c)


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


# ----------------------------------------------------------------------------
# Modelo
# ----------------------------------------------------------------------------

class Modelo:
    def __init__(self, ident):
        self.ident = ident
        self.bones = {}
        self.ordem = []
        self.cubos = []  # (bone, origin, size, papel, extras)

    def bone(self, nome, pai, pivot, rot=None):
        b = {"name": nome, "pivot": [float(p) for p in pivot], "cubes": []}
        if pai:
            b["parent"] = pai
        if rot:
            b["rotation"] = rot
        self.bones[nome] = b
        self.ordem.append(nome)
        return nome

    def cubo(self, bone, origem, tamanho, papel="pele", olhos=None, inflate=0.0):
        tamanho = [max(1, int(round(t))) for t in tamanho]
        c = {"bone": bone, "origin": [float(o) for o in origem], "size": tamanho,
             "papel": papel, "olhos": olhos, "inflate": inflate}
        self.cubos.append(c)
        return c

    # ------------------------------------------------------------------
    def empacotar(self):
        """Shelf-packing das regiões box-UV de cada cubo."""
        regs = []
        for c in self.cubos:
            w, h, d = c["size"]
            regs.append((2 * (w + d), h + d, c))
        largura = 64
        while any(r[0] > largura for r in regs):
            largura *= 2
        # ordena por altura para empacotar melhor
        ordem = sorted(regs, key=lambda r: -r[1])
        x = y = altura_linha = 0
        for rw, rh, c in ordem:
            if x + rw > largura:
                x = 0
                y += altura_linha
                altura_linha = 0
            c["uv"] = [x, y]
            x += rw
            altura_linha = max(altura_linha, rh)
        total = y + altura_linha
        altura = 32
        while altura < total:
            altura *= 2
        if altura > largura * 2:
            # tenta uma textura mais larga para não ficar alta demais
            self_l = largura * 2
            return self._reempacotar(self_l)
        self.tw, self.th = largura, altura
        return largura, altura

    def _reempacotar(self, largura):
        regs = [(2 * (c["size"][0] + c["size"][2]), c["size"][1] + c["size"][2], c) for c in self.cubos]
        ordem = sorted(regs, key=lambda r: -r[1])
        x = y = altura_linha = 0
        for rw, rh, c in ordem:
            if x + rw > largura:
                x = 0
                y += altura_linha
                altura_linha = 0
            c["uv"] = [x, y]
            x += rw
            altura_linha = max(altura_linha, rh)
        total = y + altura_linha
        altura = 32
        while altura < total:
            altura *= 2
        self.tw, self.th = largura, altura
        return largura, altura

    # ------------------------------------------------------------------
    def geometria_json(self):
        bones = []
        for nome in self.ordem:
            b = dict(self.bones[nome])
            b["cubes"] = []
            bones.append(b)
        idx = {b["name"]: b for b in bones}
        minx = miny = minz = 1e9
        maxx = maxy = maxz = -1e9
        for c in self.cubos:
            cj = {"origin": c["origin"], "size": c["size"], "uv": c["uv"]}
            if c["inflate"]:
                cj["inflate"] = c["inflate"]
            if c.get("extra"):
                cj.update(c["extra"])
            idx[c["bone"]]["cubes"].append(cj)
            o, s = c["origin"], c["size"]
            minx, miny, minz = min(minx, o[0]), min(miny, o[1]), min(minz, o[2])
            maxx, maxy, maxz = max(maxx, o[0] + s[0]), max(maxy, o[1] + s[1]), max(maxz, o[2] + s[2])
        for b in bones:
            if not b["cubes"]:
                del b["cubes"]
        largura = max(maxx - minx, maxz - minz) / 16.0
        altura = (maxy - min(0, miny)) / 16.0
        return {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": self.ident,
                    "texture_width": self.tw,
                    "texture_height": self.th,
                    "visible_bounds_width": round(largura + 3, 1),
                    "visible_bounds_height": round(altura + 3, 1),
                    "visible_bounds_offset": [0, round(altura / 2, 2), 0],
                },
                "bones": bones,
            }],
        }


# ----------------------------------------------------------------------------
# Rigs
# ----------------------------------------------------------------------------

def rig_biped(m, P):
    LH = P.get("leg_h", 12)
    LW = P.get("leg_w", 4)
    BW, BH, BD = P.get("body", (8, 12, 4))
    AW, AH = P.get("arm", (4, 12))
    HW, HH, HD = P.get("head", (8, 8, 8))
    HF = P.get("head_fwd", 0)
    top = LH + BH

    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, LH, 0])
    m.cubo("body", [-BW / 2, LH, -BD / 2], [BW, BH, BD], "pele")
    if P.get("capa"):
        m.cubo("body", [-BW / 2 - 0.5, max(1, LH - 8), BD / 2], [BW + 1, BH + 8 - (0 if LH > 8 else 8 - LH), 1], "pele2")
    if P.get("fins"):
        m.cubo("body", [-1, LH + 2, BD / 2], [2, BH - 3, 2], "detalhe")

    m.bone("head", "body", [0, top, -HF])
    m.cubo("head", [-HW / 2, top, -HD / 2 - HF], [HW, HH, HD], "cabeca",
           olhos="um" if P.get("one_eye") else "dois")
    if P.get("snout"):
        SW, SH, SD = P["snout"]
        m.cubo("head", [-SW / 2, top, -HD / 2 - HF - SD], [SW, SH, SD], "pele2")
    if P.get("ears"):
        m.cubo("head", [-HW / 2 - 1, top + HH - 3, -1 - HF], [2, 4, 1], "pele2")
        m.cubo("head", [HW / 2 - 1, top + HH - 3, -1 - HF], [2, 4, 1], "pele2")
    if P.get("horns"):
        m.cubo("head", [-HW / 2, top + HH, -1 - HF], [1, 3, 1], "osso")
        m.cubo("head", [HW / 2 - 1, top + HH, -1 - HF], [1, 3, 1], "osso")
    if P.get("galhos"):
        y = top + HH
        for sx in (-1, 1):
            x0 = sx * (HW / 2 - 1.5) - 0.5
            m.cubo("head", [x0, y, -1], [1, 7, 1], "madeira")
            m.cubo("head", [x0 + (sx * 1 if sx > 0 else -3), y + 4, -1], [3, 1, 1], "madeira")
            m.cubo("head", [x0 + sx * 3, y + 4, -1], [1, 5, 1], "madeira")
            m.cubo("head", [x0 + sx * 1, y + 7, -1], [1, 4, 1], "madeira")
        m.cubo("head", [-HW / 2 - 0.5, top + HH - 2, -HD / 2 - 0.5], [HW + 1, 2, HD + 1], "detalhe")

    # braços
    ay = top - AH
    m.bone("arm_r", "body", [-(BW / 2 + AW / 2), top - 2, 0])
    m.cubo("arm_r", [-(BW / 2 + AW), ay, -AW / 2], [AW, AH, AW], "pele")
    m.bone("arm_l", "body", [BW / 2 + AW / 2, top - 2, 0])
    m.cubo("arm_l", [BW / 2, ay, -AW / 2], [AW, AH, AW], "pele")
    if AH >= 12:
        # garras
        m.cubo("arm_r", [-(BW / 2 + AW), ay - 1, -AW / 2], [AW, 1, 1], "osso")
        m.cubo("arm_l", [BW / 2, ay - 1, -AW / 2], [AW, 1, 1], "osso")

    # pernas
    lx = max(LW / 2, BW / 4)
    m.bone("leg_r", "root", [-lx, LH, 0])
    m.cubo("leg_r", [-lx - LW / 2, 0, -LW / 2], [LW, LH, LW], "pele2")
    m.bone("leg_l", "root", [lx, LH, 0])
    m.cubo("leg_l", [lx - LW / 2, 0, -LW / 2], [LW, LH, LW], "pele2")

    if P.get("tail"):
        TL = P["tail"]
        m.bone("tail", "body", [0, LH + 2, BD / 2])
        m.cubo("tail", [-1, LH + 1, BD / 2], [2, 2, TL], "pele2")
    if P.get("wings"):
        WS, WH = P["wings"]
        m.bone("wing_r", "body", [-BW / 2, top - 1, BD / 2])
        m.cubo("wing_r", [-BW / 2 - WS, top - WH, BD / 2], [WS, WH, 1], "asa")
        m.bone("wing_l", "body", [BW / 2, top - 1, BD / 2])
        m.cubo("wing_l", [BW / 2, top - WH, BD / 2], [WS, WH, 1], "asa")


def rig_quad(m, P):
    LH = P.get("leg_h", 6)
    LW = P.get("leg_w", 3)
    BW, BH, BL = P.get("body", (8, 7, 14))
    HW, HH, HD = P.get("head", (7, 6, 7))
    NK = P.get("neck", 0)
    HY = P.get("head_y", 1)
    top = LH + BH

    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, LH, 0])
    m.cubo("body", [-BW / 2, LH, -BL / 2], [BW, BH, BL], "pele")

    hz = -BL / 2 - NK
    m.bone("head", "body", [0, top - 2, -BL / 2])
    if NK:
        nw = max(3, HW - 3)
        m.cubo("head", [-nw / 2, top - nw - 1 + HY, -BL / 2 - NK], [nw, nw, NK + 1], "pele")
    hy = top - HH + HY
    m.cubo("head", [-HW / 2, hy, hz - HD], [HW, HH, HD], "cabeca", olhos="dois")
    if P.get("snout"):
        SW, SH, SD = P["snout"]
        m.cubo("head", [-SW / 2, hy, hz - HD - SD], [SW, SH, SD], "pele2" if SW > 3 else "detalhe")
    if P.get("ears"):
        m.cubo("head", [-HW / 2, hy + HH, hz - 3], [2, 3, 1], "pele2")
        m.cubo("head", [HW / 2 - 2, hy + HH, hz - 3], [2, 3, 1], "pele2")
    if P.get("horns"):
        hl = max(3, HD // 2)
        m.cubo("head", [-HW / 2, hy + HH - 2, hz - 2], [1, 2, hl], "osso")
        m.cubo("head", [HW / 2 - 1, hy + HH - 2, hz - 2], [1, 2, hl], "osso")

    lx = BW / 2 - LW / 2
    lz = BL / 2 - LW / 2 - 1
    for nome, sx, sz in (("leg_fr", -1, -1), ("leg_fl", 1, -1), ("leg_br", -1, 1), ("leg_bl", 1, 1)):
        m.bone(nome, "root", [sx * lx, LH, sz * lz])
        m.cubo(nome, [sx * lx - LW / 2, 0, sz * lz - LW / 2], [LW, LH, LW], "pele2")

    if P.get("tail"):
        TL = P["tail"]
        tw = max(2, BW // 4)
        m.bone("tail", "body", [0, top - 2, BL / 2])
        m.cubo("tail", [-tw / 2, top - tw - 1, BL / 2], [tw, tw, TL], "pele")
        m.cubo("tail", [-tw / 2 - 0.5, top - tw - 1.5, BL / 2 + TL - 2], [tw + 1, tw + 1, 3], "detalhe")
    if P.get("wings"):
        WS, WD = P["wings"]
        wz = -BL / 2 + 2
        m.bone("wing_r", "body", [-BW / 2, top - 1, wz])
        m.cubo("wing_r", [-BW / 2 - WS, top - 1, wz], [WS, 1, WD], "asa")
        m.bone("wing_l", "body", [BW / 2, top - 1, wz])
        m.cubo("wing_l", [BW / 2, top - 1, wz], [WS, 1, WD], "asa")


def rig_arach(m, P):
    TW, TH, TL = P.get("thorax", (8, 5, 8))
    AW, AH, AL = P.get("abdomen", (10, 8, 10))
    HW, HH, HD = P.get("head", (6, 5, 5))
    L1 = P.get("leg_len", 8)
    LH = P.get("leg_h", 5)

    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, LH, 0])
    m.cubo("body", [-TW / 2, LH, -TL / 2], [TW, TH, TL], "pele")
    m.cubo("body", [-AW / 2, LH - 1, TL / 2], [AW, AH, AL], "pele2")
    m.bone("head", "body", [0, LH + TH / 2, -TL / 2])
    m.cubo("head", [-HW / 2, LH, -TL / 2 - HD], [HW, HH, HD], "cabeca", olhos="aranha")
    if P.get("coroa"):
        for i, x in enumerate((-HW / 2, -1, HW / 2 - 1)):
            m.cubo("head", [x, LH + HH, -TL / 2 - HD + 1], [1, 3 + (i == 1) * 2, 1], "detalhe")

    ly = LH + TH / 2 - 1
    passo = TL / 4.0
    for lado, sx in (("r", -1), ("l", 1)):
        for i in range(4):
            z = -TL / 2 + passo * i + passo / 2 - 1
            nome = f"leg{i}_{lado}"
            m.bone(nome, "body", [sx * TW / 2, ly + 1, z + 1])
            comp = L1 + (2 if i in (1, 2) else 0)
            if sx < 0:
                m.cubo(nome, [-TW / 2 - comp, ly, z], [comp, 2, 2], "pele2")
                m.cubo(nome, [-TW / 2 - comp, 0, z], [2, ly, 2], "pele2")
            else:
                m.cubo(nome, [TW / 2, ly, z], [comp, 2, 2], "pele2")
                m.cubo(nome, [TW / 2 + comp - 2, 0, z], [2, ly, 2], "pele2")

    if P.get("pincas"):
        for lado, sx in (("r", -1), ("l", 1)):
            nome = f"arm_{lado}"
            x0 = sx * (TW / 2 - 1)
            m.bone(nome, "body", [x0, LH + 2, -TL / 2])
            bx = x0 - 2 if sx < 0 else x0 - 1
            m.cubo(nome, [bx, LH + 1, -TL / 2 - 5], [3, 2, 5], "pele")
            m.cubo(nome, [bx - (1 if sx < 0 else 0), LH, -TL / 2 - 9], [4, 3, 4], "detalhe")
    if P.get("cauda"):
        zb = TL / 2 + AL
        y0 = LH + AH - 2
        m.bone("tail", "body", [0, y0, zb])
        m.cubo("tail", [-2, y0, zb - 1], [4, 4, 4], "pele")
        m.cubo("tail", [-1.5, y0 + 3, zb + 1], [3, 5, 3], "pele")
        m.cubo("tail", [-1.5, y0 + 7, zb - 1], [3, 3, 3], "pele")
        m.cubo("tail", [-1.5, y0 + 9, zb - 4], [3, 3, 4], "pele")
        m.cubo("tail", [-0.5, y0 + 8, zb - 6], [1, 2, 2], "detalhe")


def rig_specter(m, P):
    m.bone("root", None, [0, 0, 0])
    m.bone("body", "root", [0, 14, 0])
    if P.get("cauda_peixe"):
        m.cubo("body", [-3, 6, -2], [6, 8, 4], "pele2")
        m.cubo("body", [-2, 2, -1], [4, 4, 3], "pele2")
        m.cubo("body", [-4, 0, 0], [8, 2, 2], "detalhe")
    else:
        m.cubo("body", [-4, 1, -2], [8, 7, 4], "trapo")
        m.cubo("body", [-5, 8, -3], [10, 8, 6], "pele2")
    m.cubo("body", [-4, 16, -2], [8, 10, 4], "pele")
    m.bone("head", "body", [0, 26, 0])
    m.cubo("head", [-4, 26, -4], [8, 8, 8], "cabeca", olhos="fenda")
    m.cubo("head", [-4.5, 29, -4.5], [9, 6, 9], "pele2", inflate=0.0)
    if P.get("cabelo"):
        m.cubo("head", [-4, 18, 4], [8, 14, 2], "pele2")
    m.bone("arm_r", "body", [-5, 25, 0])
    m.cubo("arm_r", [-7, 12, -1.5], [3, 14, 3], "pele")
    m.bone("arm_l", "body", [5, 25, 0])
    m.cubo("arm_l", [4, 12, -1.5], [3, 14, 3], "pele")
    if P.get("foice"):
        m.cubo("arm_r", [-6, 12, -9], [1, 1, 10], "madeira")
        m.cubo("arm_r", [-6, 6, -10], [1, 7, 2], "metal")
    if P.get("wings"):
        WS, WH = P["wings"]
        m.bone("wing_r", "body", [-4, 25, 2])
        m.cubo("wing_r", [-4 - WS, 25 - WH, 2], [WS, WH, 1], "asa")
        m.bone("wing_l", "body", [4, 25, 2])
        m.cubo("wing_l", [4, 25 - WH, 2], [WS, WH, 1], "asa")


RIGS = {"biped": rig_biped, "quad": rig_quad, "arach": rig_arach, "specter": rig_specter}


# ----------------------------------------------------------------------------
# Pintura
# ----------------------------------------------------------------------------

PAPEIS = {
    # papel -> (índice de cor, multiplicador)
    "pele": (0, 1.0), "cabeca": (0, 1.05), "pele2": (1, 1.0), "detalhe": (2, 1.0),
    "osso": (None, 1.0), "madeira": (None, 1.0), "metal": (None, 1.0), "asa": (1, 0.9),
    "trapo": (1, 0.85),
}
FIXAS = {"osso": hex_rgb("#e3dcc6"), "madeira": hex_rgb("#5b4128"), "metal": hex_rgb("#c8ced6")}


def _ruido(rng, amp):
    return 1.0 + rng.uniform(-amp, amp)


def pintar_face(img, rng, x0, y0, w, h, base, sec, det, sombra, padrao, alfa, face):
    px = img.load()
    for j in range(h):
        for i in range(w):
            c = base
            t = j / max(1, h - 1)
            f = sombra * _ruido(rng, 0.07)
            if face in ("frente", "tras", "lado"):
                f *= 1.08 - 0.22 * t
            a = alfa
            if padrao == "escamas":
                if (i + (j // 2) % 2) % 3 == 0 and j % 2 == 0:
                    c = mix(c, sec, 0.45)
            elif padrao == "pelo":
                if (i * 7 + j * 3) % 5 == 0 or rng.random() < 0.12:
                    c = mix(c, sec, 0.5)
            elif padrao == "podre":
                if rng.random() < 0.16:
                    c = mix(c, sec, 0.7)
                elif rng.random() < 0.04:
                    c = mix(c, det, 0.6)
            elif padrao == "penas":
                if j % 3 == 2:
                    c = mix(c, sec, 0.35)
                if (i + j) % 4 == 0:
                    f *= 1.08
            elif padrao == "quitina":
                if j % 4 == 0:
                    c = mix(c, det, 0.35)
                f *= 1.0 + 0.1 * ((i % 4) == 0)
            elif padrao == "pedra":
                if rng.random() < 0.2:
                    c = mix(c, sec, 0.6)
                if rng.random() < 0.05:
                    c = mix(c, det, 0.8)
            elif padrao == "runas":
                if rng.random() < 0.2:
                    c = mix(c, sec, 0.6)
                if face == "frente" and (i == w // 2 or j == h // 2) and w > 3 and h > 3:
                    c = det
                    f = 1.0
            elif padrao == "fogo":
                c = mix(det, base, min(1.0, t * 1.3 + rng.uniform(-0.2, 0.2)))
                if rng.random() < 0.15:
                    c = sec
            elif padrao == "gelo":
                if (i + j) % 5 == 0:
                    c = mix(c, det, 0.5)
                elif rng.random() < 0.15:
                    c = mix(c, sec, 0.5)
            elif padrao == "madeira":
                if i % 3 == 0:
                    c = mix(c, sec, 0.55)
                if rng.random() < 0.08:
                    c = mix(c, det, 0.8)
            elif padrao == "trapos":
                if rng.random() < 0.12:
                    c = mix(c, sec, 0.6)
                if face != "topo" and j >= h - 2 and rng.random() < 0.5:
                    a = 0
            elif padrao == "nobre":
                if j % 6 == 0:
                    c = mix(c, det, 0.4)
            elif padrao == "pele":
                if rng.random() < 0.08:
                    c = mix(c, sec, 0.5)
            col = mul(c, f)
            px[x0 + i, y0 + j] = col + (a,)


def pintar_cubo(img, rng, c, cores, padrao, alfa):
    u, v = c["uv"]
    w, h, d = c["size"]
    papel = c["papel"]
    idx, fm = PAPEIS.get(papel, (0, 1.0))
    if idx is None:
        base = FIXAS[papel]
    else:
        base = mul(cores[idx], fm)
    sec = mul(base, 0.72) if papel not in ("pele", "cabeca") else cores[1]
    det = cores[2]
    pad = padrao
    if papel in ("osso", "metal"):
        pad = "pele"
    if papel == "madeira":
        pad = "madeira"
        sec = hex_rgb("#3a2918")
        det = hex_rgb("#6e9a3c")
    if papel == "detalhe":
        pad = "pele"
    a = alfa
    if papel == "asa":
        a = min(255, alfa if alfa < 255 else 235)
    faces = [
        ("topo", u + d, v, w, d, 1.12),
        ("baixo", u + d + w, v, w, d, 0.7),
        ("lado", u, v + d, d, h, 0.9),
        ("frente", u + d, v + d, w, h, 1.0),
        ("lado", u + d + w, v + d, d, h, 0.9),
        ("tras", u + 2 * d + w, v + d, w, h, 0.85),
    ]
    for face, x0, y0, fw, fh, s in faces:
        if fw <= 0 or fh <= 0:
            continue
        pintar_face(img, rng, x0, y0, fw, fh, base, sec, det, s, pad, a, face)
    # olhos
    olhos = c.get("olhos")
    if olhos:
        px = img.load()
        olho = cores[3]
        fx, fy = u + d, v + d
        if olhos == "dois":
            ey = fy + max(1, int(h * 0.35))
            for ex in (fx + max(1, w // 4) - (1 if w >= 8 else 0), fx + w - max(1, w // 4) - (1 if w < 8 else 0)):
                ex = min(max(ex, fx), fx + w - 1)
                px[ex, ey] = olho + (255,)
                if w >= 8:
                    px[min(ex + 1, fx + w - 1), ey] = mul(olho, 0.8) + (255,)
            # boca
            by = min(fy + h - 2, ey + max(2, h // 3))
            for i in range(max(2, w // 2)):
                bx = fx + w // 4 + i
                if bx < fx + w:
                    px[bx, by] = (25, 12, 12, 255)
                    if i % 2 == 0 and by + 1 < fy + h:
                        px[bx, by + 1] = (230, 225, 210, 255)
        elif olhos == "um":
            ey = fy + int(h * 0.3)
            cx = fx + w // 2 - 1
            for dx in range(3):
                for dy in range(2):
                    px[cx + dx, ey + dy] = (250, 250, 240, 255)
            px[cx + 1, ey] = olho + (255,)
            px[cx + 1, ey + 1] = (20, 10, 5, 255)
            by = fy + int(h * 0.7)
            for i in range(w // 2):
                px[fx + w // 4 + i, by] = (40, 15, 10, 255)
        elif olhos == "fenda":
            ey = fy + int(h * 0.45)
            for ex in (fx + 1, fx + 2, fx + w - 3, fx + w - 2):
                px[ex, ey] = olho + (255,)
            # rosto escuro dentro do capuz
            for j in range(1, h - 1):
                for i in range(1, w - 1):
                    if not (j == int(h * 0.45) and i in (1, 2, w - 3, w - 2)):
                        r, g, b, aa = px[fx + i, fy + j]
                        px[fx + i, fy + j] = (r // 3, g // 3, b // 3, aa)
        elif olhos == "aranha":
            ey = fy + 1
            for k, ex in enumerate(range(fx + 1, fx + w - 1, 2)):
                px[ex, ey] = olho + (255,)
                if k % 2 == 0 and ey + 2 < fy + h:
                    px[ex, ey + 2] = olho + (255,)


def gerar_monstro(mon):
    ident = "geometry.sp." + mon["id"]
    m = Modelo(ident)
    RIGS[mon["rig"]](m, mon.get("P", {}))
    tw, th = m.empacotar()
    img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    rng = random.Random(hash(mon["id"]) & 0xFFFF)
    rng.seed(sum(ord(ch) * (i + 1) for i, ch in enumerate(mon["id"])))
    cores = [hex_rgb(c) for c in mon["cores"]]
    alfa = mon.get("alfa", 255)
    for c in m.cubos:
        pintar_cubo(img, rng, c, cores, mon.get("padrao", "pele"), alfa)
    return m, img


# ----------------------------------------------------------------------------
# Pré-visualização (vista frontal 3/4 simplificada) para o README
# ----------------------------------------------------------------------------

def preview(m, img, escala=6):
    """Renderiza vistas frontal e lateral ortográficas (pintor por profundidade)."""
    cubos = m.cubos
    minx = min(c["origin"][0] for c in cubos)
    maxx = max(c["origin"][0] + c["size"][0] for c in cubos)
    miny = min(c["origin"][1] for c in cubos)
    maxy = max(c["origin"][1] + c["size"][1] for c in cubos)
    minz = min(c["origin"][2] for c in cubos)
    maxz = max(c["origin"][2] + c["size"][2] for c in cubos)
    W1 = int((maxx - minx) + 2)
    W2 = int((maxz - minz) + 2)
    H = int(maxy - min(0, miny) + 2)
    tela = Image.new("RGBA", ((W1 + W2 + 4) * escala, H * escala), (0, 0, 0, 0))
    src = img.load()

    def face(c, nome):
        u, v = c["uv"]
        w, h, d = c["size"]
        if nome == "frente":
            return (u + d, v + d, w, h)
        if nome == "lado":  # lado direito (x+) visto de +x
            return (u + d + w, v + d, d, h)

    # vista frontal: olha de -z para +z; desenha primeiro os mais distantes (z maior)
    for c in sorted(cubos, key=lambda c: -(c["origin"][2])):
        fx, fy, fw, fh = face(c, "frente")
        ox = c["origin"][0] - minx + 1
        oy = H - 1 - (c["origin"][1] - min(0, miny)) - c["size"][1]
        for j in range(fh):
            for i in range(fw):
                p = src[fx + i, fy + j]
                if p[3] == 0:
                    continue
                x0 = int((ox + i) * escala)
                y0 = int((oy + j) * escala)
                for a in range(escala):
                    for b in range(escala):
                        tela.putpixel((x0 + a, y0 + b), p)
    # vista lateral: olha de +x; z cresce para a direita (frente do monstro à esquerda)
    base_x = W1 + 4
    for c in sorted(cubos, key=lambda c: c["origin"][0] + c["size"][0]):
        fx, fy, fw, fh = face(c, "lado")
        oz = c["origin"][2] - minz + 1
        oy = H - 1 - (c["origin"][1] - min(0, miny)) - c["size"][1]
        for j in range(fh):
            for i in range(fw):
                p = src[fx + i, fy + j]
                if p[3] == 0:
                    continue
                x0 = int((base_x + oz + (fw - 1 - i)) * escala) if False else int((base_x + oz + i) * escala)
                y0 = int((oy + j) * escala)
                for a in range(escala):
                    for b in range(escala):
                        if 0 <= x0 + a < tela.width and 0 <= y0 + b < tela.height:
                            tela.putpixel((x0 + a, y0 + b), p)
    return tela
