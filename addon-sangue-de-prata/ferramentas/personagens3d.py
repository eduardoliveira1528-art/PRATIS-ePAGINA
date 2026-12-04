#!/usr/bin/env python3
"""Modelos 3D dos personagens (bruxos, mestres, magas, arquimaga, reis e rainhas, guardas, Elowen, mercador).

Cada personagem usa o corpo do jogador (mesmos ossos e a pele 64x64 no canto da textura, com a camada
externa) e ganha por cima peças de verdade em volume: armadura da escola e duas espadas nas costas,
mantos, coroas, elmos, tabardos, escudos, vestes longas, golas altas, chapéus, mochilas...

A textura final tem 128 de largura: a pele fica em (0, 0) e as peças extras são empacotadas abaixo dela.
"""
import math
import random

from PIL import Image

import armaduras3d
from modelos import Modelo, hex_rgb

# ossos do corpo do jogador (os nomes que as animações e os itens na mão usam)
OSSOS = [
    ("body", None, [0, 24, 0]),
    ("head", "body", [0, 24, 0]),
    ("rightArm", "body", [-5, 22, 0]),
    ("leftArm", "body", [5, 22, 0]),
    ("rightLeg", "body", [-1.9, 12, 0]),
    ("leftLeg", "body", [1.9, 12, 0]),
    ("rightItem", "rightArm", [-6, 15, 1]),
    ("leftItem", "leftArm", [6, 15, 1]),
]

# cubos da pele (uv fixo no 64x64 do jogador): osso, origem, tamanho, uv, inflate
PELE = [
    ("head", [-4, 24, -4], [8, 8, 8], [0, 0], 0), ("head", [-4, 24, -4], [8, 8, 8], [32, 0], 0.5),
    ("body", [-4, 12, -2], [8, 12, 4], [16, 16], 0), ("body", [-4, 12, -2], [8, 12, 4], [16, 32], 0.25),
    ("rightArm", [-8, 12, -2], [4, 12, 4], [40, 16], 0), ("rightArm", [-8, 12, -2], [4, 12, 4], [40, 32], 0.25),
    ("leftArm", [4, 12, -2], [4, 12, 4], [32, 48], 0), ("leftArm", [4, 12, -2], [4, 12, 4], [48, 48], 0.25),
    ("rightLeg", [-3.9, 0, -2], [4, 12, 4], [0, 16], 0), ("rightLeg", [-3.9, 0, -2], [4, 12, 4], [0, 32], 0.25),
    ("leftLeg", [-0.1, 0, -2], [4, 12, 4], [16, 48], 0), ("leftLeg", [-0.1, 0, -2], [4, 12, 4], [0, 48], 0.25),
]


def _m(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _faces(c):
    u, v = c["uv"]
    w, h, d = c["size"]
    return {"leste": (u, v + d, d, h, 0.86), "norte": (u + d, v + d, w, h, 1.0), "oeste": (u + d + w, v + d, d, h, 0.86),
            "sul": (u + 2 * d + w, v + d, w, h, 0.8), "cima": (u + d, v, w, d, 1.12), "baixo": (u + d + w, v, w, d, 0.62)}


class Peca:
    """Ajuda a acrescentar cubos "x_" ao modelo."""

    def __init__(self, m):
        self.m = m

    def __call__(self, osso, origem, tamanho, papel, inflate=0.0, rot=None, pivo=None):
        c = self.m.cubo(osso, origem, tamanho, "x_" + papel, inflate=inflate)
        if rot:
            c["extra"] = {"rotation": rot, "pivot": pivo or [origem[0] + tamanho[0] / 2, origem[1] + tamanho[1] / 2, origem[2] + tamanho[2] / 2]}
        return c


# ---------------------------------------------------------------------------
# peças por figura
# ---------------------------------------------------------------------------

def _espadas_costas(p):
    """Duas espadas cruzadas nas costas: aço com o punho sobre o ombro direito, prata sobre o esquerdo."""
    for lado, papel in ((1, "aco"), (-1, "prata")):
        rot = [0, 0, -26 * lado]
        piv = [0, 15, 3.6]
        x = -0.5
        p("body", [x, 4, 3.2], [1, 15, 1], papel, rot=rot, pivo=piv)          # lâmina
        p("body", [x - 1.5, 19, 2.9], [4, 1, 1.6], "guarda", rot=rot, pivo=piv)
        p("body", [x, 20, 3.1], [1, 4, 1.2], "cabo", rot=rot, pivo=piv)
        p("body", [x - 0.25, 24, 3.0], [1.5, 1, 1.5], "pomo", rot=rot, pivo=piv)
    p("body", [-4, 18, -2.4], [8, 1, 4.8], "correia", inflate=0.7, rot=[0, 0, 32], pivo=[0, 18.5, 0])  # tiracolo


def _medalhao(p, grande=False):
    if grande:
        p("body", [-1.5, 15.5, -3.3], [3, 3, 1], "medalhao")
    else:
        p("body", [-1, 16, -3.2], [2, 2, 1], "medalhao")
    p("body", [-2.5, 19, -3.0], [5, 1, 1], "corrente", inflate=-0.3)


def _veste_longa(p, ate=0, larga=0.0, papel="veste"):
    """Saia/veste presa ao tronco (não balança com as pernas, que andam pouco por dentro)."""
    p("body", [-4.4, max(ate, 2), -2.6], [8.8, 12 - max(ate, 2), 5.2], papel, inflate=0.15 + larga)
    if ate <= 2:
        p("body", [-4.9, ate, -3.1], [9.8, 3, 6.2], papel + "_barra", inflate=0.1 + larga)


def _manto(p, comprimento=22, papel="manto", gola="arminho"):
    p("body", [-4.8, 23 - comprimento, 2.4], [9.6, comprimento, 1], papel, inflate=0.15)
    p("body", [-5.4, 23 - comprimento, 2.2], [1, comprimento - 2, 1.4], papel, inflate=0.05)
    p("body", [4.4, 23 - comprimento, 2.2], [1, comprimento - 2, 1.4], papel, inflate=0.05)
    if gola:
        p("body", [-4.5, 20.5, -2.5], [9, 2, 5], gola, inflate=0.7)
        p("body", [-4.5, 21.5, 0.5], [9, 3, 2], gola, inflate=0.75)   # sobe só atrás do pescoço


def construir(tipo, ident, esc_id=None, opc=None):
    """Modelo 3D completo de um tipo de personagem."""
    opc = opc or {}
    m = Modelo(f"geometry.sp.pers_{ident}")
    for nome, pai, piv in OSSOS:
        m.bone(nome, pai, piv)
    p = Peca(m)
    veste = False

    if tipo in ("bruxo", "mestre"):
        for peca in ("peitoral", "calcas", "botas"):
            a = armaduras3d.construir(peca, esc_id)
            for c in a.cubos:
                if c["papel"] == "bainha" or c["papel"].startswith("x_"):
                    continue
                m.cubos.append(dict(c))
        _espadas_costas(p)
        _medalhao(p, grande=tipo == "mestre")
        if tipo == "mestre":
            _manto(p, 21, "manto_escola", "pelo_escola")
            p("body", [-4.6, 6, -2.8], [9.2, 6, 1], "manto_escola", inflate=0.3)  # aba da sobreveste
        else:
            p("body", [-3.5, 19.5, 2.4], [7, 3, 2], "capuz_caido")                # capuz abaixado
            p("body", [3.6, 10, -1.6], [1.6, 2.5, 3], "bolsa")                    # bolsa de ervas
            p("body", [-5.2, 10.5, -1.2], [1.4, 2.5, 2.4], "frasco")               # frascos no cinto

    elif tipo == "mercador":
        p("head", [-6.5, 31.4, -6.5], [13, 1, 13], "aba_chapeu")
        p("head", [-4, 32, -4], [8, 3, 8], "chapeu", inflate=0.35)
        p("head", [-4, 32, -4], [8, 1, 8], "fita", inflate=0.5)
        p("head", [2.8, 32.5, -2], [1, 4, 1], "pena", rot=[0, 0, -20])
        p("body", [-3.5, 13, 2.2], [7, 9, 4], "mochila")
        p("body", [-4.5, 22, 2.8], [9, 3, 3], "manta")
        p("body", [3.6, 14, 3.6], [2, 2, 2], "panela")
        p("body", [-5.4, 15, 3.2], [1.5, 6, 1.5], "lampiao_haste")
        p("body", [-3.2, 3, -2.7], [6.4, 10, 1], "avental", inflate=0.1)
        p("body", [-4, 12, -2], [8, 1, 4], "cinto", inflate=0.65)
        p("body", [-4.2, 10.2, -3.1], [2.2, 2, 1.2], "bolsa")
        p("body", [2.0, 10.2, -3.1], [2.2, 2, 1.2], "bolsa_moedas")

    elif tipo in ("maga", "arquimaga"):
        veste = True
        _veste_longa(p, 0, 0.1 if tipo == "arquimaga" else 0.0)
        p("body", [-4, 12, -2], [8, 1.5, 4], "faixa", inflate=0.75)
        p("body", [-1, 9.6, -3.2], [2, 3, 1], "faixa")                       # ponta da faixa
        for osso, x0 in (("rightArm", -8.6), ("leftArm", 3.4)):
            p(osso, [x0, 10.5, -2.6], [5.2, 5, 5.2], "manga_sino")          # mangas largas
            p(osso, [x0, 10.5, -2.6], [5.2, 1, 5.2], "veste_barra", inflate=0.15)
        p("body", [-4, 22.5, 1.4], [8, 4, 1], "gola_alta")
        p("body", [-4.6, 22.5, -2.2], [1, 3, 3.6], "gola_alta")
        p("body", [3.6, 22.5, -2.2], [1, 3, 3.6], "gola_alta")
        p("body", [-1, 18, -3.1], [2, 2, 1], "lua")                          # broche da lua
        p("body", [4.4, 9.5, -1.6], [1.2, 3.4, 3.2], "livro")
        if tipo == "arquimaga":
            p("body", [-5.5, 21, 4.6], [11, 10, 1], "leque")                # gola em leque atrás da cabeça
            p("body", [-5, 0, 3.0], [10, 2, 4], "veste_barra")               # cauda
            p("head", [-4, 29.5, -4], [8, 1, 8], "ouro", inflate=0.55)        # diadema
            p("head", [-0.5, 30, -5], [1, 1.5, 1], "gema_violeta")
            for osso, x0 in (("rightArm", -9), ("leftArm", 3.5)):
                p(osso, [x0, 20.5, -2.8], [5.5, 2.5, 5.6], "ombreira_tecido")
        else:
            p("body", [-3.5, 19.5, 2.3], [7, 3.5, 2], "capuz_caido")

    elif tipo in ("rei", "rainha"):
        veste = True
        if tipo == "rainha":
            _veste_longa(p, 0, 0.1, "vestido")
            p("head", [-4, 31.6, -4], [8, 1, 8], "ouro", inflate=0.6)
            p("head", [-1, 32.6, -4.7], [2, 2, 1], "ouro")
            p("head", [-0.5, 33.6, -4.9], [1, 1, 1], "gema")
            p("head", [-3.2, 32.6, -4.6], [1, 1, 1], "ouro")
            p("head", [2.2, 32.6, -4.6], [1, 1, 1], "ouro")
        else:
            _veste_longa(p, 4, 0.0, "tunica")
            p("head", [-4, 32, -4], [8, 2, 8], "ouro", inflate=0.45)
            for (x, z) in ((-0.5, -4.6), (-0.5, 3.6), (-4.6, -0.5), (3.6, -0.5), (-4.4, -4.4), (3.4, -4.4), (-4.4, 3.4), (3.4, 3.4)):
                alto = 2 if abs(x) < 1 or abs(z) < 1 else 1
                p("head", [x, 34, z], [1, alto, 1], "ouro")
            p("head", [-0.5, 32.5, -5.1], [1, 1, 1], "gema")
            p("head", [-4, 34, -4], [8, 1, 8], "veludo", inflate=-0.5)        # veludo dentro da coroa
        _manto(p, 23, "manto_real", "arminho")
        p("body", [-4, 12, -2], [8, 1, 4], "ouro", inflate=0.65)              # cinto de ouro
        p("body", [-1, 17, -3.1], [2, 2, 1], "gema")                          # broche

    elif tipo == "guarda":
        p("head", [-4, 28, -4], [8, 4, 8], "metal", inflate=0.75)             # chapéu de ferro
        p("head", [-6, 28.2, -6], [12, 1, 12], "metal_aba")
        p("head", [-0.5, 33, -2.5], [1, 3, 6], "pluma")
        p("head", [-4, 24, 2.5], [8, 4, 2], "malha", inflate=0.6)             # coifa de malha na nuca
        p("body", [-3, 3, -2.95], [6, 19, 1], "tabardo")
        p("body", [-3, 3, 1.95], [6, 19, 1], "tabardo")
        p("body", [-4.2, 7, -2.4], [8.4, 5.5, 4.8], "malha", inflate=0.2)
        p("body", [-4, 12, -2], [8, 1, 4], "cinto", inflate=0.7)
        p("body", [-3.5, 9, 2.8], [7, 10, 1.2], "escudo")
        p("body", [-0.5, 12, 3.8], [1, 4, 0.6], "escudo_bossa")
        for osso, x0, dx in (("rightArm", -8.6, -0.5), ("leftArm", 3.6, 0.5)):
            p(osso, [x0 + dx * 0.2, 19.5, -2.5], [5, 3, 5], "metal", inflate=0.3)
            p(osso, [x0, 10.5, -2.4], [4.8, 3, 4.8], "luva")
        for osso, x0 in (("rightLeg", -3.9), ("leftLeg", -0.1)):
            p(osso, [x0, 0, -2], [4, 5, 4], "bota", inflate=0.5)
            p(osso, [x0, 5, -2.6], [4, 4, 1], "metal", inflate=0.3)

    elif tipo == "elowen":
        _manto(p, 19, "capa_viagem", None)
        p("body", [-3.8, 19.8, 2.2], [7.6, 3.5, 2.6], "capa_viagem")         # capuz caído
        p("body", [-0.5, 22, -2.9], [1, 1, 1], "ouro")                       # fecho da capa
        p("head", [-1, 20.5, 3.8], [2, 8, 1.5], "cabelo")                    # trança
        p("head", [-1.2, 20, 3.9], [2.4, 1, 1.6], "fita_cabelo")
        p("body", [-4.4, 5, -2.6], [8.8, 7, 5.2], "vestido_curto", inflate=0.15)
        p("body", [-4, 12, -2], [8, 1, 4], "cinto", inflate=0.6)
        p("body", [3.6, 8.5, -1.6], [1.6, 3, 3.2], "bolsa")
        p("body", [-4, 17, -2.4], [8, 1, 4.8], "correia", inflate=0.55, rot=[0, 0, -34], pivo=[0, 17.5, 0])
        for osso, x0 in (("rightLeg", -3.9), ("leftLeg", -0.1)):
            p(osso, [x0, 0, -2], [4, 6, 4], "bota", inflate=0.45)

    # empacota as peças extras numa faixa de 128 de largura e as põe abaixo da pele
    m.empacotar()
    if m.tw < 128:
        m._reempacotar(128)
    elif m.tw > 128:
        raise ValueError(f"peças largas demais em {ident}")
    for c in m.cubos:
        c["uv"] = [c["uv"][0], c["uv"][1] + 64]
    alt = 64 + m.th
    th = 128
    while th < alt:
        th *= 2
    m.tw, m.th = 128, th
    for osso, o, s, uv, inf in PELE:
        m.cubos.append({"bone": osso, "origin": [float(x) for x in o], "size": s, "papel": "pele_" + osso, "olhos": None,
                        "inflate": inf, "uv": uv})
    m.veste = veste
    return m


# ---------------------------------------------------------------------------
# pintura das peças extras
# ---------------------------------------------------------------------------

def paleta(tipo, cores):
    """cores: (escura, média, destaque) em hex."""
    c1, c2, c3 = (hex_rgb(c) for c in cores)
    ouro = (222, 184, 80)
    base = {
        "aco": ((150, 156, 168), "lamina"), "prata": ((214, 220, 228), "lamina"), "guarda": ((176, 180, 190), "metal"),
        "cabo": ((150, 104, 62), "cabo"), "pomo": ((222, 184, 80), "ouro"), "correia": ((70, 48, 32), "couro"),
        "medalhao": (_mix((200, 200, 206), c3, 0.35), "joia"), "corrente": ((170, 170, 176), "metal"),
        "capuz_caido": (c1, "tecido"), "bolsa": ((96, 66, 40), "couro"), "frasco": ((90, 170, 120), "vidro"),
        "manto_escola": (_m(c1, 1.05), "tecido"), "pelo_escola": (armaduras3d.ESTILO.get(tipo, {}).get("pelo", (150, 150, 146)), "pelo"),
        "aba_chapeu": ((92, 64, 40), "feltro"), "chapeu": ((92, 64, 40), "feltro"), "fita": ((150, 40, 32), "tecido"),
        "pena": ((210, 200, 120), "pena"), "mochila": ((110, 76, 44), "couro"), "manta": ((140, 50, 40), "listras"),
        "panela": ((70, 70, 74), "metal"), "lampiao_haste": ((80, 56, 36), "madeira"), "avental": ((176, 160, 130), "tecido"),
        "cinto": ((64, 44, 30), "couro"), "bolsa_moedas": ((150, 110, 50), "couro"),
        "veste": (c2, "tecido"), "veste_barra": (c3, "bordado"), "faixa": (c3, "tecido"), "manga_sino": (c2, "tecido"),
        "gola_alta": (c1, "bordado"), "lua": ((230, 226, 200), "joia"), "livro": ((90, 40, 40), "livro"),
        "leque": (_m(c2, 1.5), "leque"), "ouro": (ouro, "ouro"), "gema_violeta": ((170, 110, 255), "gema"),
        "ombreira_tecido": (c3, "bordado"), "vestido": (c2, "tecido"), "vestido_barra": (c3, "bordado"),
        "tunica": (c2, "tecido"), "tunica_barra": (c3, "bordado"), "gema": (c3 if sum(c3) < 600 else (200, 30, 40), "gema"),
        "veludo": (_m(c1, 0.8), "tecido"), "manto_real": (c1, "veludo"), "arminho": ((236, 234, 228), "arminho"),
        "metal": ((150, 156, 166), "metal"), "metal_aba": ((136, 142, 152), "metal"), "pluma": (c3, "pena"),
        "malha": ((130, 134, 142), "malha"), "tabardo": (c1, "tabardo"), "escudo": (c1, "escudo"), "escudo_bossa": ((170, 170, 176), "metal"),
        "luva": ((80, 60, 44), "couro"), "bota": ((60, 44, 32), "couro"),
        "capa_viagem": ((74, 90, 70), "tecido"), "cabelo": ((184, 184, 188), "cabelo"), "fita_cabelo": ((120, 170, 110), "tecido"),
        "vestido_curto": ((88, 104, 80), "tecido"),
        "bainha": ((58, 40, 28), "couro"), "fivela": ((200, 180, 110), "ouro"), "capuz_manto": (c1, "tecido"),
        "faixa_escola": (c3, "tecido"),
    }
    base["_c1"], base["_c2"], base["_c3"] = (c1, ""), (c2, ""), (c3, "")
    return base


def pintar(m, pele, tipo, cores, esc_id=None, seed=1):
    """Textura final: a pele 64x64 em (0, 0) e as peças pintadas abaixo."""
    img = Image.new("RGBA", (m.tw, m.th), (0, 0, 0, 0))
    img.paste(pele.convert("RGBA").crop((0, 0, 64, 64)), (0, 0))
    if esc_id:
        armaduras3d.pintar(m, esc_id, cores, img)
    return pintar_extras(m, img, tipo, cores, esc_id, seed)


def pintar_extras(m, img, tipo, cores, esc_id=None, seed=1):
    """Pinta os cubos "x_..." sobre img."""
    P = paleta(esc_id or tipo, cores)
    c1, c2, c3 = P["_c1"][0], P["_c2"][0], P["_c3"][0]
    rng = random.Random(seed)
    px = img.load()

    def ruido(c, a):
        return tuple(max(0, min(255, int(v + rng.uniform(-a, a)))) for v in c)

    def cor(papel, face, i, j, fw, fh, s):
        base, padrao = P.get(papel, ((255, 0, 255), "liso"))
        k = _m(base, s)
        if padrao == "tecido":
            k = ruido(_m(base, s * (0.9 + 0.1 * math.sin(i * 1.5 + j * 0.2))), 5)
            if face in ("norte", "sul", "leste", "oeste") and i % 3 == 0 and j > fh // 3:
                k = _m(k, 0.88)  # pregas
            return k
        if padrao == "veludo":
            k = ruido(_m(base, s * (0.85 + 0.15 * math.sin(i * 0.9))), 4)
            if j >= fh - 2:
                return _m((222, 184, 80), s)  # barra dourada
            return k
        if padrao == "bordado":
            k = ruido(k, 4)
            if (i + j) % 4 == 0:
                return _m(_mix(base, (240, 220, 140), 0.5), s)
            return k
        if padrao == "leque":
            if j == 0 or i in (0, fw - 1):
                return _m((222, 184, 80), s)
            return ruido(_m(base, s * (0.85 + 0.15 * ((i // 2) % 2))), 4)
        if padrao in ("metal", "lamina"):
            k = ruido(_m(base, s * (0.92 + 0.08 * ((i + j) % 2))), 3)
            if padrao == "lamina" and face in ("norte", "sul"):
                return _m(base, s * (1.15 if i == 0 else 0.95))
            if (i in (0, fw - 1) or j in (0, fh - 1)) and face not in ("cima", "baixo"):
                return _m(base, s * 1.15)
            if papel == "metal" and (i * 3 + j) % 7 == 0:
                return _m(base, s * 0.75)  # rebites e marcas
            return k
        if padrao == "malha":
            return _m(base, s * (1.15 if (i + j) % 2 == 0 else 0.7))
        if padrao == "ouro":
            k = _m(base, s * (0.95 + 0.12 * ((i + j) % 3 == 0)))
            return k
        if padrao == "gema":
            return (250, 250, 250) if (i == 0 and j == 0) else _m(base, s * 1.1)
        if padrao == "joia":
            if (i, j) == (0, 0):
                return (255, 255, 255)
            return _m(base, s * (1.0 if (i + j) % 2 else 0.85))
        if padrao in ("couro", "feltro"):
            k = ruido(_m(base, s), 6 if padrao == "couro" else 3)
            if padrao == "couro" and (i in (0, fw - 1)) and face not in ("cima", "baixo"):
                return _m(k, 0.8)
            return k
        if padrao == "pelo":
            return ruido(_m(base, s * (0.8 + 0.2 * ((i * 7 + j * 3) % 5) / 4)), 12)
        if padrao == "arminho":
            if (i * 5 + j * 3) % 9 == 0:
                return (24, 24, 24)
            return ruido(_m(base, s), 6)
        if padrao == "pena":
            return _m(base, s * (0.8 + 0.3 * (j % 2)))
        if padrao == "listras":
            return ruido(_m(base if (j // 1) % 3 else (220, 200, 160), s), 4)
        if padrao == "madeira":
            return ruido(_m(base, s * (0.9 + 0.1 * (j % 2))), 4)
        if padrao == "vidro":
            if j == 0:
                return (120, 90, 60)
            return _m(base, s * (1.2 if i == 0 else 1.0))
        if padrao == "livro":
            if face in ("leste", "oeste") and 0 < j < fh - 1:
                return (232, 222, 196)  # folhas
            return ruido(_m(base, s), 4)
        if padrao == "tabardo":
            k = ruido(_m(base, s * (0.92 + 0.08 * math.sin(j * 0.8))), 4)
            if face == "norte" and fw >= 6:
                cx, cy = fw / 2 - 0.5, fh * 0.35
                if abs(i - cx) < 1 and abs(j - cy) < 3.5 or abs(j - cy) < 0.6 and abs(i - cx) < 2.2:
                    return _m(c3, s)  # emblema da nação
            if i in (0, fw - 1) or j == fh - 1:
                return _m(c3, s * 0.85)
            return k
        if padrao == "escudo":
            if face in ("sul", "norte") and fw >= 6:
                if i in (0, fw - 1) or j in (0, fh - 1):
                    return _m((150, 150, 156), s)
                cx = fw / 2 - 0.5
                if abs(i - cx) < 1 or abs(j - fh * 0.42) < 1:
                    return _m(c3, s)
            return ruido(_m(base, s), 4)
        if padrao == "cabo":
            return _m(base, s * (1.0 if j % 2 else 0.6))  # couro enrolado no cabo
        if padrao == "cabelo":
            return _m(base, s * (0.85 + 0.15 * ((i + j) % 2)))
        return k

    for c in m.cubos:
        if not c["papel"].startswith("x_"):
            continue
        papel = c["papel"][2:]
        for face, (x0, y0, fw, fh, s) in _faces(c).items():
            for j in range(fh):
                for i in range(fw):
                    k = cor(papel, face, i, j, fw, fh, s)
                    if k is not None and 0 <= x0 + i < m.tw and 0 <= y0 + j < m.th:
                        px[x0 + i, y0 + j] = tuple(k) + (255,)
    return img
