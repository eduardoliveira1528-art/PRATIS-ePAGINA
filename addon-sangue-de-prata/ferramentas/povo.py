#!/usr/bin/env python3
"""Moradores de Ermeria: modelo próprio, 10 ofícios x 4 aparências, roupas e animações.

O corpo segue as proporções de um humano do jogo (cabeça 8, tronco 8x12x4), mas tem peças
a mais: nariz, cabelo em casca, cabelo longo, trança, coque, barba, pálpebras (piscar e dormir),
saia ou aba da túnica, avental, peitilho, capa, cinto, bolsa, seis chapéus e objetos de ofício.
Cada textura é pintada à mão, por código, peça a peça, no layout "box UV" do Bedrock.

Índices: ofício = q.skin_id (0..9), aparência = q.variant (0..3); aparências ímpares são mulheres.
"""
import math
import random

from PIL import Image

from modelos import Modelo

OFICIOS = ["campones", "taverneiro", "ferreiro", "padeiro", "herbalista", "escriba", "tecela", "pescador", "sacerdote", "crianca"]
NOMES_OFICIO = {
    "campones": ("Camponês", "Camponesa"), "taverneiro": ("Taverneiro", "Taverneira"), "ferreiro": ("Ferreiro", "Ferreira"),
    "padeiro": ("Padeiro", "Padeira"), "herbalista": ("Herbanário", "Herbanária"), "escriba": ("Escriba", "Escriba"),
    "tecela": ("Tecelão", "Tecelã"), "pescador": ("Pescador", "Pescadora"), "sacerdote": ("Irmão da Capela", "Irmã da Capela"),
    "crianca": ("Menino", "Menina"),
}
N_VAR = 4

PELES = [(232, 190, 160), (214, 168, 132), (190, 140, 102), (150, 104, 72), (120, 82, 58), (240, 204, 178)]
CABELOS = [(54, 36, 24), (92, 60, 34), (150, 104, 56), (196, 160, 96), (120, 46, 26), (30, 26, 26), (170, 166, 160), (220, 214, 200)]
OLHOS = [(70, 100, 60), (60, 90, 140), (90, 60, 36), (110, 110, 120), (50, 40, 32)]

# paleta por ofício: roupa principal, camisa/segunda cor, calça, avental, chapéu e objetos por aparência
LINHO = (214, 204, 176)
COURO = (104, 66, 38)
PROF = {
    "campones": {"roupa": [(118, 96, 62), (150, 74, 46), (92, 104, 62), (96, 104, 124)], "camisa": LINHO,
                 "calca": [(96, 80, 56), (70, 62, 52), (110, 96, 70)],
                 "chapeu": ["palha", "lenco", None, "palha"], "maos": [("foice", "cesto"), (None, "cesto"), ("foice", None), (None, "cesto")]},
    "taverneiro": {"roupa": [(130, 42, 34), (60, 80, 60), (86, 60, 40), (120, 70, 100)], "camisa": (226, 218, 194),
                   "calca": [(60, 50, 44), (80, 64, 48)], "avental": (224, 216, 196),
                   "chapeu": [None, "lenco", "gorro", None], "maos": [("caneca", None), ("caneca", None), ("caneca", "pano"), (None, "pano")],
                   "careca": [0]},
    "ferreiro": {"roupa": [(66, 58, 54), (84, 62, 46), (58, 60, 66), (96, 72, 52)], "camisa": (150, 138, 120),
                 "calca": [(54, 48, 44), (70, 56, 44)], "avental": COURO, "peitilho": True, "mangas_curtas": True,
                 "chapeu": [None, "lenco", "gorro", None], "maos": [("martelo", None), ("martelo", None), ("martelo", "pinca"), ("martelo", None)],
                 "fuligem": True},
    "padeiro": {"roupa": [(200, 188, 160), (186, 150, 110), (214, 204, 180), (176, 120, 90)], "camisa": (236, 230, 214),
                "calca": [(150, 130, 100), (120, 100, 80)], "avental": (240, 236, 226), "peitilho": True,
                "chapeu": ["gorro", "lenco", "gorro", "lenco"], "maos": [(None, "pao"), (None, "pao"), ("pa", None), (None, "pao")],
                "farinha": True},
    "herbalista": {"roupa": [(74, 92, 56), (96, 84, 60), (60, 78, 70), (110, 96, 64)], "camisa": (190, 180, 150),
                   "calca": [(70, 62, 48), (60, 56, 46)], "capa": True,
                   "chapeu": ["capuz", "capuz", "capuz", None], "maos": [("erva", None), ("erva", "cesto"), ("erva", None), ("erva", None)]},
    "escriba": {"roupa": [(48, 58, 100), (110, 40, 52), (40, 70, 64), (70, 50, 90)], "camisa": (210, 200, 176),
                "calca": [(40, 40, 50)], "robe": True,
                "chapeu": ["boina", "boina", "feltro", None], "maos": [("pena", "livro"), ("pena", "livro"), (None, "livro"), ("pena", "livro")]},
    "tecela": {"roupa": [(150, 80, 110), (64, 100, 140), (184, 146, 62), (140, 60, 60)], "camisa": (226, 220, 200),
               "calca": [(90, 80, 70)], "avental": (210, 196, 160),
               "chapeu": [None, "lenco", "feltro", "lenco"], "maos": [(None, "fuso"), (None, "fuso"), (None, "fuso"), ("tesoura", "fuso")],
               "bordado": True},
    "pescador": {"roupa": [(70, 92, 104), (104, 112, 92), (60, 70, 86), (120, 104, 80)], "camisa": (190, 182, 160),
                 "calca": [(80, 76, 64), (60, 66, 70)], "botas_altas": True,
                 "chapeu": ["gorro", "lenco", "feltro", "gorro"], "maos": [(None, "peixe"), (None, "peixe"), ("rede", None), (None, "peixe")]},
    "sacerdote": {"roupa": [(110, 100, 90), (70, 56, 46), (200, 196, 186), (60, 64, 80)], "camisa": (200, 196, 186),
                  "calca": [(70, 60, 50)], "robe": True, "capa": True,
                  "chapeu": [None, "lenco", "capuz", "lenco"], "maos": [(None, "livro"), (None, "livro"), ("vela", "livro"), (None, "livro")],
                  "careca": [0]},
    "crianca": {"roupa": [(150, 90, 50), (180, 100, 120), (80, 110, 150), (200, 170, 80)], "camisa": LINHO,
                "calca": [(100, 86, 64), (80, 70, 60)],
                "chapeu": [None, None, "gorro", "lenco"], "maos": [("espada_madeira", None), (None, "boneca"), (None, None), ("flor", None)]},
}

CHAPEUS = ["palha", "lenco", "gorro", "boina", "capuz", "feltro"]
OBJETOS_D = ["foice", "caneca", "martelo", "pa", "erva", "pena", "tesoura", "rede", "vela", "espada_madeira", "flor"]
OBJETOS_E = ["cesto", "pano", "pinca", "pao", "livro", "fuso", "peixe", "boneca"]


def fem(v):
    return v % 2 == 1


def idx(p, v):
    return p * N_VAR + v


# ---------------------------------------------------------------------------
# geometria
# ---------------------------------------------------------------------------

def construir():
    m = Modelo("geometry.sp.povo")
    m.bone("root", None, [0, 0, 0])
    m.bone("quadril", "root", [0, 12, 0])
    m.bone("corpo", "quadril", [0, 12, 0])
    m.cubo("corpo", [-4, 12, -2], [8, 12, 4], "torso")
    m.cubo("corpo", [-4, 12, -2], [8, 1, 4], "cinto", inflate=0.3)
    m.cubo("corpo", [3.7, 9.5, -1.5], [2, 3, 3], "bolsa")
    m.bone("peitilho", "corpo", [0, 18, -2])
    m.cubo("peitilho", [-3, 13, -2.6], [6, 6, 1], "peitilho")
    m.bone("capa", "corpo", [0, 24, 0])
    m.cubo("capa", [-4, 19, -2], [8, 5, 4], "capa", inflate=0.6)
    # cabeça
    m.bone("cabeca", "corpo", [0, 24, 0])
    m.cubo("cabeca", [-4, 24, -4], [8, 8, 8], "cabeca")
    m.cubo("cabeca", [-1, 26, -5], [2, 2, 1], "nariz")
    m.cubo("cabeca", [-4, 24, -4], [8, 8, 8], "cabelo", inflate=0.45)
    m.cubo("cabeca", [-4, 21, -4.75], [8, 6, 1], "barba", inflate=0.2)
    m.bone("cabelo_longo", "cabeca", [0, 25, 4])
    m.cubo("cabelo_longo", [-4, 17, 2.6], [8, 8, 2], "cabelo_longo", inflate=0.45)
    m.bone("tranca", "cabeca", [0, 26, 4.5])
    m.cubo("tranca", [-1, 15, 4.2], [2, 11, 2], "tranca")
    m.bone("coque", "cabeca", [0, 29, 4.5])
    m.cubo("coque", [-2, 27, 4.2], [4, 4, 2], "coque", inflate=0.2)
    m.bone("palpebras", "cabeca", [0, 27, -4])
    m.cubo("palpebras", [-3, 27, -4.15], [6, 1, 1], "palpebra", inflate=0.02)
    # chapéus
    m.bone("chapeu_palha", "cabeca", [0, 31, 0], [-4, 0, 3])
    m.cubo("chapeu_palha", [-7.5, 31, -7.5], [15, 1, 15], "palha")
    m.cubo("chapeu_palha", [-4.5, 31.5, -4.5], [9, 3, 9], "palha_copa", inflate=0.1)
    m.bone("chapeu_lenco", "cabeca", [0, 28, 0])
    m.cubo("chapeu_lenco", [-4, 26, -4], [8, 6, 8], "lenco", inflate=0.62)
    m.cubo("chapeu_lenco", [-1, 24, 4.4], [2, 2, 1], "lenco_no")
    m.bone("chapeu_gorro", "cabeca", [0, 30, 0])
    m.cubo("chapeu_gorro", [-4, 29.5, -4], [8, 3, 8], "gorro", inflate=0.6)
    m.cubo("chapeu_gorro", [-4, 29.2, -4], [8, 1, 8], "gorro_dobra", inflate=0.85)
    m.cubo("chapeu_gorro", [-2.5, 32.4, -1], [5, 2, 6], "gorro", inflate=0.3)
    m.bone("chapeu_boina", "cabeca", [0, 32, 0], [6, 0, -10])
    m.cubo("chapeu_boina", [-4.5, 31.2, -4.5], [9, 2, 9], "boina")
    m.cubo("chapeu_boina", [-0.5, 33.4, -0.5], [1, 1, 1], "boina")
    m.bone("chapeu_capuz", "cabeca", [0, 28, 0])
    m.cubo("chapeu_capuz", [-4, 23.5, -4], [8, 9, 8], "capuz", inflate=0.9)
    m.cubo("chapeu_capuz", [-2, 26, 4.6], [4, 5, 2], "capuz_ponta", inflate=0.3)
    m.bone("chapeu_feltro", "cabeca", [0, 31, 0], [-6, 0, 0])
    m.cubo("chapeu_feltro", [-6.5, 30.6, -6.5], [13, 1, 13], "feltro")
    m.cubo("chapeu_feltro", [-4.3, 31.2, -4.3], [9, 4, 9], "feltro_copa")
    # braços (mãos com objetos)
    for lado, sx in (("d", -1), ("e", 1)):
        nome = "braco_" + lado
        m.bone(nome, "corpo", [sx * 5, 22, 0])
        x0 = -8 if sx < 0 else 4
        m.cubo(nome, [x0, 12, -2], [4, 12, 4], "braco")
        m.cubo(nome, [x0, 16, -2], [4, 1, 4], "punho", inflate=0.28)
        m.bone("mao_" + lado, nome, [sx * 6, 13, 0])
    # objetos da mão direita (pendurados ou à frente da mão)
    def obj(nome, mao, cubos):
        m.bone(nome, mao, [-6 if mao == "mao_d" else 6, 13, 0])
        for o, s, papel in cubos:
            m.cubo(nome, o, s, papel)
    obj("foice", "mao_d", [([-6.5, 11, -1], [1, 3, 1], "cabo"), ([-6.5, 13, -5], [1, 1, 5], "lamina"), ([-6.5, 12, -6], [1, 1, 1], "lamina")])
    obj("caneca", "mao_d", [([-7.5, 10, -4], [3, 4, 3], "caneca"), ([-6.5, 11, -1.2], [1, 2, 1], "caneca_alca"),
                            ([-7.5, 13.6, -4], [3, 1, 3], "espuma")])
    obj("martelo", "mao_d", [([-6.5, 3, -0.5], [1, 11, 1], "cabo"), ([-7.5, 2, -2.5], [3, 2, 4], "ferro")])
    obj("pa", "mao_d", [([-6.5, 1, -0.5], [1, 14, 1], "cabo"), ([-8, -1, -1.5], [4, 3, 1], "tabua")])
    obj("erva", "mao_d", [([-7, 8, -2.5], [2, 5, 2], "erva"), ([-7, 12, -2.5], [2, 1, 2], "barbante")])
    obj("pena", "mao_d", [([-6.5, 11, -2.5], [1, 5, 1], "pena")])
    obj("tesoura", "mao_d", [([-6.5, 10, -3], [1, 1, 3], "ferro"), ([-7, 11, -1.5], [2, 1, 1], "ferro")])
    obj("rede", "mao_d", [([-7.5, 4, -2.5], [3, 8, 3], "rede")])
    obj("vela", "mao_d", [([-6.5, 12, -3], [1, 3, 1], "vela"), ([-6.5, 15, -3], [1, 1, 1], "chama"),
                          ([-7.5, 11, -4], [3, 1, 3], "ferro")])
    obj("espada_madeira", "mao_d", [([-6.5, 12.5, -10], [1, 1, 9], "tabua"), ([-7.5, 12.5, -2.5], [3, 1, 1], "tabua")])
    obj("flor", "mao_d", [([-6.5, 12, -3], [1, 3, 1], "caule"), ([-7, 14.5, -3.5], [2, 2, 2], "flor")])
    obj("cesto", "mao_e", [([3.5, 4, -2.5], [5, 4, 5], "cesto"), ([4.5, 7.6, -1.5], [3, 1, 3], "produto"),
                           ([5.5, 8, -0.5], [1, 5, 1], "cesto")])
    obj("pano", "mao_e", [([5.5, 7, -1.5], [1, 5, 3], "linho")])
    obj("pinca", "mao_e", [([5.5, 11, -6], [1, 1, 6], "ferro"), ([5.5, 10, -7], [1, 1, 2], "brasa")])
    obj("pao", "mao_e", [([4.5, 10, -5], [3, 2, 5], "pao")])
    obj("livro", "mao_e", [([4, 10, -5], [4, 5, 2], "livro")])
    obj("fuso", "mao_e", [([5.5, 6, -1], [1, 14, 1], "cabo"), ([4.5, 16, -2], [3, 4, 3], "la")])
    obj("peixe", "mao_e", [([4.5, 3, -1], [3, 8, 1], "peixe")])
    obj("boneca", "mao_e", [([5, 8, -2.5], [2, 4, 2], "boneca"), ([5, 12, -2.5], [2, 2, 2], "boneca_cabeca")])
    # quadril: aba da túnica, saia, avental
    m.bone("aba", "quadril", [0, 12, 0])
    m.cubo("aba", [-4, 8, -2], [8, 4, 4], "aba", inflate=0.4)
    m.bone("saia", "quadril", [0, 12, 0])
    m.cubo("saia", [-4, 6, -2], [8, 6, 4], "saia_alta", inflate=0.6)
    m.cubo("saia", [-4.5, 0.6, -2.5], [9, 6, 5], "saia_baixa", inflate=0.6)
    m.bone("avental", "quadril", [0, 12, -2.6])
    m.cubo("avental", [-3, 3, -3.3], [6, 9, 1], "avental")
    # pernas
    for lado, sx in (("d", -1), ("e", 1)):
        nome = "perna_" + lado
        m.bone(nome, "root", [sx * 2, 12, 0])
        x0 = -4 if sx < 0 else 0
        m.cubo(nome, [x0, 0, -2], [4, 12, 4], "perna")
        m.cubo(nome, [x0, 0, -2], [4, 4, 4], "bota", inflate=0.3)
    return m


# ---------------------------------------------------------------------------
# pintura
# ---------------------------------------------------------------------------

def _r(rng, c, a):
    return tuple(max(0, min(255, int(v + rng.uniform(-a, a)))) for v in c[:3])


def _m(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def _mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def faces(c):
    u, v = c["uv"]
    w, h, d = c["size"]
    # nome: (x0, y0, largura, altura, sombra)
    return {"leste": (u, v + d, d, h, 0.88), "norte": (u + d, v + d, w, h, 1.0), "oeste": (u + d + w, v + d, d, h, 0.88),
            "sul": (u + 2 * d + w, v + d, w, h, 0.82), "cima": (u + d, v, w, d, 1.08), "baixo": (u + d + w, v, w, d, 0.7)}


class Pintor:
    def __init__(self, m, ofi, var, seed):
        self.m = m
        self.img = Image.new("RGBA", (m.tw, m.th), (0, 0, 0, 0))
        self.px = self.img.load()
        self.rng = random.Random(seed)
        rng = self.rng
        P = PROF[ofi]
        self.ofi, self.var, self.fem = ofi, var, fem(var)
        self.pele = PELES[(seed * 7 + var * 3) % len(PELES)]
        cab = CABELOS[(seed * 5 + var * 11) % len(CABELOS)]
        if ofi in ("sacerdote",) and var == 0:
            cab = CABELOS[6]
        if ofi == "crianca":
            cab = CABELOS[[2, 3, 0, 4][var]]
        self.cab = cab
        self.olho = OLHOS[(seed + var * 2) % len(OLHOS)]
        self.roupa = P["roupa"][var % len(P["roupa"])]
        self.camisa = P["camisa"]
        self.calca = P["calca"][var % len(P["calca"])]
        self.avental = P.get("avental", LINHO)
        self.careca = (not self.fem) and var in P.get("careca", [])
        self.barba = None if self.fem or ofi == "crianca" else (
            "cheia" if var == 0 and ofi in ("taverneiro", "ferreiro", "pescador", "sacerdote", "campones") else
            "bigode" if var == 2 and ofi in ("escriba", "padeiro", "ferreiro", "pescador", "taverneiro") else
            "rala" if var == 2 else None)
        self.chapeu = P["chapeu"][var]
        cores_chapeu = {"palha": (206, 176, 104), "lenco": [(178, 60, 50), (230, 224, 210), (80, 100, 140), (150, 140, 70)][(seed + var) % 4],
                        "gorro": [(120, 40, 36), (70, 80, 110), (230, 226, 214), (90, 100, 70)][(seed + var) % 4],
                        "boina": [(30, 30, 40), (110, 30, 40), (40, 50, 90)][var % 3], "capuz": _m(self.roupa, 0.8),
                        "feltro": [(70, 56, 40), (50, 50, 56), (96, 74, 50)][var % 3]}
        if ofi == "padeiro":
            cores_chapeu["gorro"] = cores_chapeu["lenco"] = (238, 234, 222)
        if ofi == "sacerdote":
            cores_chapeu["lenco"] = (234, 232, 226) if var == 1 else (40, 40, 48)
            cores_chapeu["capuz"] = _m(self.roupa, 0.85)
        self.cor_chapeu = cores_chapeu.get(self.chapeu, (100, 100, 100)) if self.chapeu else None
        self.P = P

    # ---- primitivas
    def put(self, x, y, c, a=255):
        if c is None:
            return
        self.px[x, y] = tuple(c[:3]) + (a,)

    def face(self, c, nome, fn):
        x0, y0, fw, fh, s = faces(c)[nome]
        for j in range(fh):
            for i in range(fw):
                cor = fn(i, j, fw, fh, s)
                if cor is not None:
                    self.put(x0 + i, y0 + j, cor)

    def todas(self, c, fn, exceto=()):
        for nome in ("leste", "norte", "oeste", "sul", "cima", "baixo"):
            if nome not in exceto:
                self.face(c, nome, lambda i, j, fw, fh, s, n=nome: fn(n, i, j, fw, fh, s))

    def tecido(self, base, s, i, j, a=7, dobra=0.0):
        f = s * (1.0 - dobra * (0.5 + 0.5 * math.sin(i * 1.9 + j * 0.2)))
        return _r(self.rng, _m(base, f), a)

    # ---- peças
    def pintar(self):
        for c in self.m.cubos:
            getattr(self, "p_" + c["papel"], self.p_generico)(c)
        return self.img

    def p_generico(self, c):
        cores = {"cabo": (112, 80, 50), "lamina": (170, 176, 184), "ferro": (88, 90, 98), "tabua": (150, 112, 70),
                 "barbante": (180, 160, 110), "linho": (226, 220, 204), "brasa": (230, 110, 40), "vela": (232, 222, 190),
                 "chama": (255, 210, 90), "caule": (70, 120, 50), "flor": (220, 90, 120), "boneca": (170, 80, 70),
                 "boneca_cabeca": (226, 200, 170), "caneca_alca": (110, 76, 46), "espuma": (244, 240, 228)}
        base = cores.get(c["papel"], (255, 0, 255))
        self.todas(c, lambda n, i, j, fw, fh, s: _r(self.rng, _m(base, s), 6))

    def p_cabeca(self, c):
        pele = self.pele
        sombra_cab = _m(self.cab, 0.8)

        def fn(n, i, j, fw, fh, s):
            cor = _r(self.rng, _m(pele, s), 4)
            if n == "norte":
                if j == 3 and i in (1, 2, 5, 6):
                    return _mix(sombra_cab, pele, 0.15)
                if j == 4:
                    if i in (1, 6):
                        return (238, 236, 230)
                    if i in (2, 5):
                        return self.olho
                if j == 5 and i in (1, 2, 5, 6):
                    return _m(pele, 0.93)
                if j == 5 and i in (0, 7):
                    return _mix(cor, (200, 110, 100), 0.25)  # bochechas
                if j == 6 and i in (3, 4):
                    return _mix(_m(pele, 0.72), (150, 60, 60), 0.35)
                if j == 6 and i in (2, 5) and self.var % 3 == 0:
                    return _m(pele, 0.88)
                if j <= 1 and not self.careca:
                    return _r(self.rng, self.cab, 6)
            if n in ("leste", "oeste"):
                if j in (4, 5) and i in (3, 4):
                    return _m(cor, 0.85)  # orelha
            if n == "cima" and not self.careca:
                return _r(self.rng, self.cab, 6)
            if n == "sul" and not self.careca and j < 6:
                return _r(self.rng, self.cab, 6)
            if self.careca and n == "cima":
                return _mix(cor, (255, 230, 210), 0.15)
            if self.ofi == "ferreiro" and self.P.get("fuligem") and n == "norte" and self.rng.random() < 0.08:
                return _m(cor, 0.8)
            return cor
        self.todas(c, fn)

    def p_nariz(self, c):
        self.todas(c, lambda n, i, j, fw, fh, s: _r(self.rng, _m(self.pele, s * (0.9 if n == "baixo" else 1.0)), 3))

    def p_palpebra(self, c):
        def fn(n, i, j, fw, fh, s):
            if n != "norte":
                return _m(self.pele, 0.95)
            if i in (0, 1, 4, 5):
                return _m(self.pele, 0.82)
            return _m(self.pele, 0.97)
        self.todas(c, fn)

    def _fio(self, i, j, base):
        f = 0.86 + 0.14 * math.sin(i * 2.3 + (i % 3)) - 0.06 * (j % 2)
        return _r(self.rng, _m(base, f), 5)

    def p_cabelo(self, c):
        cab = self.cab
        careca, longo = self.careca, self.fem
        mulher_lenco = self.chapeu in ("lenco", "capuz")

        def fn(n, i, j, fw, fh, s):
            if n == "baixo":
                return None
            if careca:
                # coroa de cabelo ao redor da nuca
                if n == "sul" and 2 <= j <= 5:
                    return self._fio(i, j, _m(cab, s))
                if n == "leste" and 3 <= j <= 5 and i <= 3:
                    return self._fio(i, j, _m(cab, s))
                if n == "oeste" and 3 <= j <= 5 and i >= 4:
                    return self._fio(i, j, _m(cab, s))
                return None
            if n == "cima":
                return self._fio(i, j, _m(cab, s))
            if n == "norte":
                if j == 0:
                    return self._fio(i, j, _m(cab, s))
                if j == 1 and (i not in (3, 4) or self.var % 2 == 0):
                    return self._fio(i, j, _m(cab, s * 0.95))
                if j == 2 and (i in (0, 7) or (i in (5, 6) and self.var == 0)):
                    return self._fio(i, j, _m(cab, s * 0.9))
                if longo and i in (0, 7) and j <= 5 and not mulher_lenco:
                    return self._fio(i, j, _m(cab, s * 0.9))
                return None
            if n == "sul":
                lim = 8 if longo else 6 + (self.var % 2)
                return self._fio(i, j, _m(cab, s)) if j < lim else None
            # laterais: coluna 0 do leste e 7 do oeste ficam na nuca
            tras = i <= 4 if n == "leste" else i >= 3
            if j <= 2:
                return self._fio(i, j, _m(cab, s))
            if tras and j <= (7 if longo else 5):
                return self._fio(i, j, _m(cab, s))
            if longo and j <= 6 and (i == 7 if n == "leste" else i == 0):
                return self._fio(i, j, _m(cab, s))
            if j <= 4 and (i == 7 if n == "leste" else i == 0) and not careca:
                return self._fio(i, j, _m(cab, s * 0.9))  # costeleta
            return None
        self.todas(c, fn)

    def p_cabelo_longo(self, c):
        if not self.fem:
            return
        self.todas(c, lambda n, i, j, fw, fh, s: None if n == "baixo" else self._fio(i, j, _m(self.cab, s)))

    def p_tranca(self, c):
        if not (self.fem and self.var == 1):
            return
        def fn(n, i, j, fw, fh, s):
            if j >= fh - 1:
                return (180, 40, 40) if n != "baixo" else _m(self.cab, 0.8)
            if j >= fh - 3 and n not in ("cima",):
                return self._fio(i, j, _m(self.cab, s * 0.95))
            return _m(self.cab, s * (0.8 if (i + j) % 2 else 1.0))
        self.todas(c, fn)

    def p_coque(self, c):
        if not (self.fem and self.var == 3):
            return
        self.todas(c, lambda n, i, j, fw, fh, s: _m(self.cab, s * (0.85 if (i + j) % 3 == 0 else 1.0)))

    def p_barba(self, c):
        tipo = self.barba
        cab = _mix(self.cab, (200, 170, 130), 0.12) if self.cab != CABELOS[6] else self.cab

        def fn(n, i, j, fw, fh, s):
            if not tipo:
                return None
            cor = self._fio(i, j, _m(cab, s))
            if n != "norte":
                if tipo != "cheia":
                    return None
                return cor if n in ("leste", "oeste", "baixo") else None
            if tipo == "bigode":
                if j == 0 and 2 <= i <= 5:
                    return cor
                if j == 1 and i in (1, 2, 5, 6) and self.var % 4 == 2:
                    return cor
                return None
            if tipo == "rala":
                if j >= 2 and 2 <= i <= 5 and j <= 3:
                    return _mix(cor, self.pele, 0.35)
                return None
            # cheia
            if j == 0:
                return cor if i not in (3, 4) else cor
            if j == 1:
                return None if i in (3, 4) else cor
            if j <= 3:
                return cor
            if j == 4:
                return cor if 1 <= i <= 6 else None
            return cor if 2 <= i <= 5 else None
        self.todas(c, fn)

    def p_torso(self, c):
        roupa, camisa, pele = self.roupa, self.camisa, self.pele
        fem_, ofi = self.fem, self.ofi
        robe = self.P.get("robe")

        def fn(n, i, j, fw, fh, s):
            if n == "norte":
                if j == 0 and 2 <= i <= 5:
                    return _m(pele, 0.95)
                if j == 1 and i in (3, 4):
                    return _m(pele, 0.9)
                if robe:
                    if i in (3, 4) and 1 <= j <= 9:
                        return self.tecido(_m(roupa, 0.85), s, i, j)
                    if j == 0 and i in (1, 6):
                        return self.tecido(camisa, s, i, j)
                    return self.tecido(roupa, s, i, j, dobra=0.08)
                if fem_:
                    # corpete amarrado sobre a camisa
                    if j <= 3:
                        return self.tecido(camisa, s, i, j)
                    if i in (3, 4) and j % 2 == 0:
                        return (60, 46, 36)
                    return self.tecido(roupa, s, i, j, dobra=0.06)
                # homens: colete ou túnica
                if self.var % 2 == 0 and ofi in ("taverneiro", "campones", "pescador", "escriba"):
                    if 2 <= i <= 5:
                        if i in (3, 4) and j in (3, 6, 9) and ofi == "taverneiro":
                            return (200, 170, 80)
                        return self.tecido(camisa, s, i, j)
                    return self.tecido(roupa, s, i, j, dobra=0.05)
                if i in (3, 4) and 1 <= j <= 3:
                    return (70, 52, 40) if (i + j) % 2 else self.tecido(camisa, s, i, j)
                return self.tecido(roupa, s, i, j, dobra=0.06)
            if n == "cima":
                return self.tecido(roupa if not fem_ else camisa, s, i, j)
            if n == "sul" and self.P.get("bordado") and j == 2:
                return (220, 180, 70) if i % 2 else _m(roupa, 0.7)
            return self.tecido(roupa, s, i, j, dobra=0.06)
        self.todas(c, fn)

    def p_cinto(self, c):
        def fn(n, i, j, fw, fh, s):
            if n == "norte" and i in (3, 4):
                return (196, 170, 96) if i == 3 else (150, 130, 70)
            return _r(self.rng, _m(COURO, s * 0.9), 5)
        self.todas(c, fn)

    def p_bolsa(self, c):
        def fn(n, i, j, fw, fh, s):
            if n == "cima":
                return _m(COURO, 0.7)
            if j == 0:
                return _m(COURO, s * 0.75)
            return _r(self.rng, _m((124, 84, 50), s), 6)
        self.todas(c, fn)

    def p_peitilho(self, c):
        av = self.avental
        def fn(n, i, j, fw, fh, s):
            if n == "norte" and j == 0 and i in (0, 5):
                return _m(av, 0.7)
            return self._manchas(av, s, i, j)
        self.todas(c, fn)

    def _manchas(self, base, s, i, j):
        cor = _r(self.rng, _m(base, s * (0.96 + 0.04 * math.sin(i * 1.3 + j * 0.7))), 3 if base == COURO else 6)
        if self.P.get("farinha") and self.rng.random() < 0.18:
            cor = _mix(cor, (250, 248, 240), 0.5)
        if self.P.get("fuligem") and self.rng.random() < 0.06:
            cor = _m(cor, 0.85)
        if self.ofi in ("taverneiro",) and self.rng.random() < 0.06:
            cor = _mix(cor, (150, 90, 60), 0.4)
        return cor

    def p_avental(self, c):
        av = self.avental
        def fn(n, i, j, fw, fh, s):
            if n == "norte":
                if j == 0:
                    return _m(av, 0.8)
                if 4 <= j <= 6 and 1 <= i <= 4 and self.ofi != "ferreiro":
                    if j == 4:
                        return _m(av, 0.82)  # bolso
                if j == fh - 1:
                    return _m(av, 0.85)
                if self.avental == COURO and (i in (0, fw - 1) or j == fh - 2) and (i + j) % 2 == 0:
                    return _m(av, 1.25)  # costura
            return self._manchas(av, s, i, j)
        self.todas(c, fn)

    def p_capa(self, c):
        cor = _m(self.roupa, 0.82) if self.ofi != "sacerdote" else (_m(self.roupa, 0.7) if self.var != 2 else (70, 60, 52))
        def fn(n, i, j, fw, fh, s):
            if n == "baixo":
                return None
            if n == "norte" and i in (3, 4) and j >= 1:
                return None
            if j == fh - 1 and n != "cima":
                return _m(cor, s * 0.8)
            return self.tecido(cor, s, i, j, dobra=0.1)
        self.todas(c, fn)

    def p_braco(self, c):
        roupa, camisa, pele = self.roupa, self.camisa, self.pele
        curtas = self.P.get("mangas_curtas")
        manga = camisa if (self.fem or self.P.get("robe") is None and self.var % 2 == 0 and self.ofi in ("taverneiro", "campones", "pescador")) else roupa
        if self.P.get("robe"):
            manga = roupa
        lim = 4 if curtas else 9

        def fn(n, i, j, fw, fh, s):
            if n == "baixo":
                return _m(pele, 0.85)
            if n == "cima":
                return self.tecido(manga, s, i, j)
            if j < lim:
                return self.tecido(manga, s, i, j, dobra=0.08)
            if j == fh - 1 and n == "norte":
                return _m(pele, 0.82)
            cor = _r(self.rng, _m(pele, s), 4)
            if curtas and j == lim:
                cor = _m(cor, 0.9)
            return cor
        self.todas(c, fn)

    def p_punho(self, c):
        curtas = self.P.get("mangas_curtas")
        cor = _m(self.camisa, 0.92) if not self.P.get("robe") else _m(self.roupa, 0.8)
        # o punho fica em y16-17 (linha 7 do braço); mangas curtas: arregaçada mais alta é só pele
        def fn(n, i, j, fw, fh, s):
            if n in ("cima", "baixo"):
                return None
            if curtas:
                return None
            return self.tecido(cor, s, i, j)
        self.todas(c, fn)

    def p_perna(self, c):
        cal = self.calca if not self.fem else (_m(self.roupa, 0.7) if self.ofi != "crianca" else (220, 214, 196))
        def fn(n, i, j, fw, fh, s):
            if n == "norte" and j in (5, 6) and i in (1, 2) and not self.fem:
                return self.tecido(_m(cal, 0.88), s, i, j)  # joelho
            return self.tecido(cal, s, i, j, dobra=0.08)
        self.todas(c, fn)

    def p_bota(self, c):
        couro = (78, 52, 34) if self.var % 2 == 0 else (98, 64, 40)
        if self.ofi == "pescador":
            couro = (58, 50, 44)
        def fn(n, i, j, fw, fh, s):
            if n == "cima":
                return None
            if n == "baixo":
                return (40, 30, 24)
            if j == fh - 1:
                return (44, 34, 28)
            if j == 0:
                return _m(couro, s * 1.15)
            if n == "norte" and j == fh - 2:
                return _m(couro, s * 1.1)
            return _r(self.rng, _m(couro, s), 5)
        self.todas(c, fn)

    def p_aba(self, c):
        cor = self.roupa
        def fn(n, i, j, fw, fh, s):
            if n in ("cima", "baixo"):
                return None if n == "cima" else _m(cor, 0.6)
            if j == fh - 1:
                return _m(cor, s * 0.78)
            if n == "norte" and i in (3, 4) and j >= 2:
                return _m(cor, 0.7)
            return self.tecido(cor, s, i, j, dobra=0.12)
        self.todas(c, fn)

    def _saia(self, c, baixa):
        cor = self.roupa
        if self.ofi == "sacerdote" or self.P.get("robe"):
            cor = self.roupa
        def fn(n, i, j, fw, fh, s):
            if n == "cima":
                return None if baixa else self.tecido(cor, s, i, j)
            if n == "baixo":
                return _m(cor, 0.55)
            f = 0.86 if (i // 2) % 2 else 1.0
            if baixa and j == fh - 1:
                return _m(cor, s * 0.7)
            if baixa and j == fh - 2 and self.P.get("bordado"):
                return (220, 184, 80) if i % 2 else (160, 50, 50)
            if baixa and j == fh - 2 and self.fem and self.ofi in ("campones", "taverneiro", "crianca"):
                return _m(cor, s * 0.85)
            if self.P.get("robe") and n == "norte" and i in (3, 4) and not self.fem:
                return _m(cor, 0.82)
            return _r(self.rng, _m(cor, s * f), 5)
        self.todas(c, fn)

    def p_saia_alta(self, c):
        self._saia(c, False)

    def p_saia_baixa(self, c):
        self._saia(c, True)

    # chapéus
    def p_palha(self, c):
        base = (206, 176, 104)
        def fn(n, i, j, fw, fh, s):
            if n in ("cima", "baixo"):
                dx, dy = i - (fw - 1) / 2, j - (fw - 1) / 2
                r = math.hypot(dx, dy)
                if r > fw / 2 + 0.3:
                    return None
                f = 0.9 + 0.1 * math.sin(r * 2.6) - (0.12 if n == "baixo" else 0)
                return _r(self.rng, _m(base, s * f), 8)
            return _r(self.rng, _m(base, s * 0.9), 6)
        self.todas(c, fn)

    def p_palha_copa(self, c):
        base = (206, 176, 104)
        def fn(n, i, j, fw, fh, s):
            if n not in ("cima", "baixo") and j == fh - 1:
                return (120, 50, 36)  # fita
            return _r(self.rng, _m(base, s * (0.88 + 0.12 * ((i + j) % 2))), 6)
        self.todas(c, fn)

    def p_lenco(self, c):
        cor = self.cor_chapeu or (200, 200, 200)
        def fn(n, i, j, fw, fh, s):
            if n == "baixo":
                return None
            if n == "norte":
                if j <= 1:
                    return self.tecido(cor, s, i, j)
                if i in (0, 7) and j <= 4:
                    return self.tecido(cor, s * 0.95, i, j)
                return None
            if n in ("leste", "oeste") and j >= 5:
                return None
            borda = j == 1 and n != "cima" and self.ofi not in ("sacerdote", "padeiro")
            cor2 = (_m(cor, 0.8) if borda else cor)
            if n == "cima" and (i + j) % 4 == 0 and self.ofi in ("campones", "tecela"):
                cor2 = _mix(cor, (240, 230, 210), 0.5)
            return self.tecido(cor2, s, i, j)
        self.todas(c, fn)

    def p_lenco_no(self, c):
        cor = self.cor_chapeu or (200, 200, 200)
        self.todas(c, lambda n, i, j, fw, fh, s: self.tecido(_m(cor, 0.9), s, i, j))

    def p_gorro(self, c):
        cor = self.cor_chapeu or (120, 40, 36)
        def fn(n, i, j, fw, fh, s):
            if n == "baixo":
                return None
            return _r(self.rng, _m(cor, s * (0.9 if (i % 2) else 1.0)), 5)
        self.todas(c, fn)

    def p_gorro_dobra(self, c):
        cor = self.cor_chapeu or (120, 40, 36)
        self.todas(c, lambda n, i, j, fw, fh, s: None if n in ("cima", "baixo") else _r(self.rng, _m(cor, s * 0.85), 4))

    def p_boina(self, c):
        cor = self.cor_chapeu or (30, 30, 40)
        self.todas(c, lambda n, i, j, fw, fh, s: _r(self.rng, _m(cor, s), 4))

    def p_capuz(self, c):
        cor = self.cor_chapeu or (80, 80, 60)
        def fn(n, i, j, fw, fh, s):
            if n == "baixo":
                return None
            if n == "norte":
                if j == 0 or i == 0 or i == fw - 1:
                    return _m(cor, 0.75)
                return None
            return self.tecido(cor, s, i, j, dobra=0.14)
        self.todas(c, fn)

    def p_capuz_ponta(self, c):
        cor = self.cor_chapeu or (80, 80, 60)
        self.todas(c, lambda n, i, j, fw, fh, s: self.tecido(_m(cor, 0.92), s, i, j))

    def p_feltro(self, c):
        cor = self.cor_chapeu or (70, 56, 40)
        def fn(n, i, j, fw, fh, s):
            if n in ("cima", "baixo"):
                dx, dy = i - (fw - 1) / 2, j - (fw - 1) / 2
                if math.hypot(dx, dy) > fw / 2 + 0.2:
                    return None
            return _r(self.rng, _m(cor, s), 4)
        self.todas(c, fn)

    def p_feltro_copa(self, c):
        cor = self.cor_chapeu or (70, 56, 40)
        fita = [(140, 40, 40), (200, 180, 120), (40, 40, 40)][self.var % 3]
        def fn(n, i, j, fw, fh, s):
            if n not in ("cima", "baixo") and j == fh - 2:
                return fita
            return _r(self.rng, _m(cor, s * 1.05), 4)
        self.todas(c, fn)

    # objetos
    def p_caneca(self, c):
        def fn(n, i, j, fw, fh, s):
            if n == "cima":
                return (244, 240, 228)
            if j in (0, fh - 1) and n != "baixo":
                return (90, 92, 98)
            return _r(self.rng, _m((130, 90, 54), s * (0.9 if i % 2 else 1.0)), 5)
        self.todas(c, fn)

    def p_cesto(self, c):
        def fn(n, i, j, fw, fh, s):
            f = 0.82 if (i + j) % 2 else 1.0
            return _r(self.rng, _m((170, 130, 72), s * f), 6)
        self.todas(c, fn)

    def p_produto(self, c):
        cores = [(190, 40, 40), (110, 160, 60), (230, 180, 60), (150, 90, 160)]
        self.todas(c, lambda n, i, j, fw, fh, s: _m(cores[(i * 3 + j * 5 + self.var) % 4], s))

    def p_pao(self, c):
        def fn(n, i, j, fw, fh, s):
            if n == "cima" and j % 2 == 1 and 0 < i < fw - 1:
                return (226, 190, 120)
            return _r(self.rng, _m((180, 120, 56), s), 8)
        self.todas(c, fn)

    def p_livro(self, c):
        capa = [(110, 40, 36), (50, 60, 100), (60, 80, 50), (90, 60, 40)][self.var]
        def fn(n, i, j, fw, fh, s):
            if n in ("leste", "cima", "baixo") and 0 < (j if n == "leste" else i) < 3:
                return (232, 222, 196) if j % 2 or n != "leste" else (214, 204, 180)
            if n == "norte" and (i == 1 or i == fw - 2) and 0 < j < fh - 1:
                return (200, 170, 80)
            return _r(self.rng, _m(capa, s), 5)
        self.todas(c, fn)

    def p_la(self, c):
        cor = [(236, 232, 222), (200, 160, 110), (160, 80, 100), (90, 110, 150)][self.var]
        self.todas(c, lambda n, i, j, fw, fh, s: _r(self.rng, _m(cor, s * (0.9 + 0.1 * ((i * j) % 3) / 2)), 8))

    def p_peixe(self, c):
        def fn(n, i, j, fw, fh, s):
            if n in ("norte", "sul"):
                if j <= 1:  # cauda
                    return (90, 110, 120) if (i == 1 or j == 1) else None
                if j == fh - 2 and i == (0 if n == "norte" else fw - 1):
                    return (20, 20, 24)
                if j == fh - 1 and i == 1:
                    return None
                barriga = i == (fw - 1 if n == "norte" else 0)
                cor = (214, 222, 226) if barriga else (128, 150, 164)
                return _m(cor, s * (0.9 if (i + j) % 2 else 1.0))
            if j <= 1:
                return (90, 110, 120) if j == 1 else None
            return _m((134, 156, 170), s)
        self.todas(c, fn)

    def p_erva(self, c):
        def fn(n, i, j, fw, fh, s):
            if self.rng.random() < 0.12:
                return (200, 120, 200) if self.var % 2 else (240, 220, 90)
            return _r(self.rng, _m((80, 130, 60), s * (0.85 if (i + j) % 2 else 1.0)), 10)
        self.todas(c, fn)

    def p_pena(self, c):
        def fn(n, i, j, fw, fh, s):
            if j == fh - 1:
                return (40, 30, 30)
            return _r(self.rng, _m((236, 234, 226), s), 4)
        self.todas(c, fn)

    def p_rede(self, c):
        def fn(n, i, j, fw, fh, s):
            if (i + j) % 2 == 0:
                return _m((190, 170, 120), s)
            return _m((150, 130, 90), s * 0.85)
        self.todas(c, fn)


def pintar(m, ofi, var, seed):
    return Pintor(m, ofi, var, seed).pintar()


# ---------------------------------------------------------------------------
# visibilidade das peças (render controller)
# ---------------------------------------------------------------------------

def visibilidade():
    """Devolve {osso: expressão molang} — v.idx = ofício*4 + aparência."""
    conj = {}

    def add(osso, p, v):
        conj.setdefault(osso, set()).add(idx(p, v))

    for p, ofi in enumerate(OFICIOS):
        P = PROF[ofi]
        for v in range(N_VAR):
            ch = P["chapeu"][v]
            if ch:
                add("chapeu_" + ch, p, v)
            d, e = P["maos"][v]
            if d:
                add(d, p, v)
            if e:
                add(e, p, v)
            saia = fem(v) or P.get("robe")
            add("saia" if saia else "aba", p, v)
            if P.get("avental"):
                add("avental", p, v)
            if P.get("peitilho"):
                add("peitilho", p, v)
            if P.get("capa"):
                add("capa", p, v)
            if fem(v):
                add("cabelo_longo", p, v)
            if fem(v) and v == 1:
                add("tranca", p, v)
            if fem(v) and v == 3 and ch not in ("lenco", "capuz"):
                add("coque", p, v)
    expr = {}
    todos = set(range(len(OFICIOS) * N_VAR))
    for osso, s in conj.items():
        if s == todos:
            continue
        expr[osso] = " || ".join(f"v.idx == {i}" for i in sorted(s))
    for osso in CHAPEUS:
        expr.setdefault("chapeu_" + osso, "false")
    for o in OBJETOS_D + OBJETOS_E + ["saia", "aba", "avental", "peitilho", "capa", "cabelo_longo", "tranca", "coque"]:
        expr.setdefault(o, "false")
    # piscar: pálpebras aparecem por um instante a cada ~4 s, ou fechadas ao dormir
    expr["palpebras"] = "v.acao == 6 || math.mod(q.life_time + v.idx * 0.37, 4.3) < 0.13"
    return expr


# ---------------------------------------------------------------------------
# animações
# ---------------------------------------------------------------------------

def animacoes():
    d = "q.modified_distance_moved * 36.0"
    s = "math.min(q.modified_move_speed * 1.4, 1.0)"
    t = "q.life_time"
    ph = "(v.idx * 37.0)"  # fase própria de cada morador
    A = {}
    # respiração, peso do corpo e pequenos movimentos que tiram o ar de boneco
    A["animation.sp.povo.base"] = {"loop": True, "bones": {
        "corpo": {"rotation": [f"math.sin({t} * 80 + {ph}) * 1.2", f"math.sin({t} * 23 + {ph}) * 2", 0]},
        "cabeca": {"rotation": [f"math.sin({t} * 41 + {ph}) * 1.5", f"math.sin({t} * 29 + {ph}) * 3", f"math.sin({t} * 17 + {ph}) * 1.5"],
                   "scale": ["q.skin_id == 9 ? 1.25 : 1.0", "q.skin_id == 9 ? 1.25 : 1.0", "q.skin_id == 9 ? 1.25 : 1.0"]},
        "braco_d": {"rotation": [f"math.sin({t} * 80 + {ph}) * 1.5", 0, f"3 + math.sin({t} * 80 + {ph}) * 1.2"]},
        "braco_e": {"rotation": [f"math.sin({t} * 80 + {ph} + 30) * 1.5", 0, f"-3 - math.sin({t} * 80 + {ph}) * 1.2"]},
        "tranca": {"rotation": [f"10 + math.sin({t} * 60 + {ph}) * 2", 0, f"math.sin({t} * 45) * 2"]},
        "cabelo_longo": {"rotation": [f"4 + math.sin({t} * 50) * 1", 0, 0]},
        "quadril": {"rotation": [0, 0, f"math.sin({t} * 18 + {ph}) * 1.2"]},
    }}
    A["animation.sp.povo.olhar"] = {"loop": True, "bones": {
        "cabeca": {"rotation": ["math.clamp(q.target_x_rotation, -35, 35)", "math.clamp(q.target_y_rotation, -60, 60)", 0]}}}
    A["animation.sp.povo.andar"] = {"loop": True, "bones": {
        "perna_d": {"rotation": [f"math.cos({d}) * 38 * {s}", 0, 0]},
        "perna_e": {"rotation": [f"-math.cos({d}) * 38 * {s}", 0, 0]},
        "braco_d": {"rotation": [f"-math.cos({d}) * 30 * {s}", 0, f"2 * {s}"]},
        "braco_e": {"rotation": [f"math.cos({d}) * 30 * {s}", 0, f"-2 * {s}"]},
        "corpo": {"rotation": [f"3 * {s}", f"math.cos({d}) * 5 * {s}", 0]},
        "cabeca": {"rotation": [f"-3 * {s}", f"-math.cos({d}) * 4 * {s}", 0]},
        "root": {"position": [0, f"math.abs(math.sin({d})) * 0.7 * {s}", 0]},
        "saia": {"rotation": [f"math.abs(math.cos({d})) * -4 * {s}", 0, f"math.sin({d}) * 3 * {s}"]},
        "aba": {"rotation": [f"math.abs(math.cos({d})) * -8 * {s}", 0, 0]},
        "avental": {"rotation": [f"math.abs(math.cos({d})) * -12 * {s}", 0, 0]},
        "tranca": {"rotation": [f"math.abs(math.sin({d})) * 18 * {s}", 0, f"math.cos({d}) * 10 * {s}"]},
    }}
    # trabalhos (um por ofício) — ritmo próprio, com batida e recuperação
    golpe = f"math.mod({t} * 1.25 + v.idx * 0.13, 1.0)"
    martelo = f"({golpe} < 0.7 ? math.lerp(-35, -150, {golpe} / 0.7) : math.lerp(-150, -35, ({golpe} - 0.7) / 0.3))"
    A["animation.sp.povo.trab_ferreiro"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [martelo, 10, 0]},
        "braco_e": {"rotation": [-50, -20, 0]},
        "corpo": {"rotation": [f"10 + ({golpe} > 0.7 ? 4 : 0)", 0, 0]},
        "cabeca": {"rotation": [22, 0, 0]},
    }}
    A["animation.sp.povo.trab_padeiro"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [f"-55 + math.sin({t} * 300) * 14", 12, 0]},
        "braco_e": {"rotation": [f"-55 - math.sin({t} * 300) * 14", -12, 0]},
        "corpo": {"rotation": [f"16 + math.sin({t} * 300) * 3", 0, 0]},
        "cabeca": {"rotation": [18, 0, 0]},
    }}
    A["animation.sp.povo.trab_taverneiro"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [f"-45 + math.sin({t} * 200) * 6", f"20 + math.cos({t} * 200) * 18", 0]},
        "braco_e": {"rotation": [-48, -18, 0]},
        "corpo": {"rotation": [6, f"math.sin({t} * 40) * 6", 0]},
        "cabeca": {"rotation": [f"12 + math.sin({t} * 30) * 6", f"math.sin({t} * 21) * 14", 0]},
    }}
    A["animation.sp.povo.trab_herbalista"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [f"-60 + math.sin({t} * 160) * 10", f"math.cos({t} * 160) * 22", 0]},
        "braco_e": {"rotation": [-25, 0, -10]},
        "corpo": {"rotation": [18, f"math.sin({t} * 160) * 4", 0]},
        "cabeca": {"rotation": [25, 0, 0]},
    }}
    A["animation.sp.povo.trab_escriba"] = {"loop": True, "bones": {
        "braco_e": {"rotation": [-48, -18, 0]},
        "braco_d": {"rotation": [f"-42 + math.sin({t} * 700) * 3", f"16 + math.sin({t} * 90) * 10", 0]},
        "corpo": {"rotation": [12, 0, 0]},
        "cabeca": {"rotation": [f"24 + math.max(0, math.sin({t} * 25) - 0.9) * -120", f"math.sin({t} * 90) * 5", 0]},
    }}
    A["animation.sp.povo.trab_tecela"] = {"loop": True, "bones": {
        "braco_e": {"rotation": [-38, -10, 0]},
        "braco_d": {"rotation": [f"-40 - math.abs(math.sin({t} * 120)) * 40", f"math.sin({t} * 120) * 10", 0]},
        "cabeca": {"rotation": [14, -10, f"math.sin({t} * 30) * 4"]},
    }}
    A["animation.sp.povo.trab_campones"] = {"loop": True, "bones": {
        "corpo": {"rotation": [f"24 + math.sin({t} * 150) * 10", 0, 0]},
        "braco_d": {"rotation": [f"-60 + math.sin({t} * 150) * 35", 6, 0]},
        "braco_e": {"rotation": [f"-45 + math.sin({t} * 150 + 40) * 20", -6, 0]},
        "cabeca": {"rotation": [-8, 0, 0]},
    }}
    A["animation.sp.povo.trab_pescador"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [f"-55 + math.sin({t} * 220) * 10", 18, 0]},
        "braco_e": {"rotation": [f"-55 + math.sin({t} * 220 + 90) * 10", -18, 0]},
        "corpo": {"rotation": [14, 0, 0]},
        "cabeca": {"rotation": [26, f"math.sin({t} * 20) * 8", 0]},
    }}
    A["animation.sp.povo.trab_sacerdote"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [-60, 28, 0]},
        "braco_e": {"rotation": [-60, -28, 0]},
        "cabeca": {"rotation": [f"20 + math.sin({t} * 40) * 4", 0, 0]},
        "corpo": {"rotation": [4, 0, 0]},
    }}
    A["animation.sp.povo.trab_crianca"] = {"loop": True, "bones": {
        "root": {"position": [0, f"math.abs(math.sin({t} * 300)) * 2.5", 0], "rotation": [0, f"math.sin({t} * 60) * 30", 0]},
        "braco_d": {"rotation": [f"-150 + math.sin({t} * 300) * 20", 0, 20]},
        "braco_e": {"rotation": [f"-150 - math.sin({t} * 300) * 20", 0, -20]},
        "perna_d": {"rotation": [f"math.sin({t} * 600) * 20", 0, 0]},
        "perna_e": {"rotation": [f"-math.sin({t} * 600) * 20", 0, 0]},
    }}
    # conversa: gestos de quem explica, com a cabeça acompanhando
    A["animation.sp.povo.falar"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [f"-28 + math.sin({t} * 130 + {ph}) * 16", f"-10 + math.sin({t} * 70) * 12", f"8 + math.sin({t} * 90) * 6"]},
        "braco_e": {"rotation": [f"-12 + math.max(0, math.sin({t} * 55 + {ph})) * -30", 10, -6]},
        "cabeca": {"rotation": [f"math.sin({t} * 160) * 4", f"math.sin({t} * 45) * 8", f"math.sin({t} * 33) * 4"]},
        "corpo": {"rotation": [0, f"math.sin({t} * 50) * 5", 0]},
    }}
    A["animation.sp.povo.ouvir"] = {"loop": True, "bones": {
        "braco_d": {"rotation": ["math.mod(v.idx, 3) == 0 ? -62 : -10", "math.mod(v.idx, 3) == 0 ? 40 : 0", "math.mod(v.idx, 3) == 0 ? 0 : 6"]},
        "braco_e": {"rotation": ["math.mod(v.idx, 3) == 0 ? -58 : -14", "math.mod(v.idx, 3) == 0 ? -40 : 0", "math.mod(v.idx, 3) == 0 ? 0 : -6"]},
        "cabeca": {"rotation": [f"math.max(0, math.sin({t} * 70)) * 8", 0, 7]},
    }}
    A["animation.sp.povo.acenar"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [-155, 0, f"-12 + math.sin({t} * 600) * 22"]},
        "cabeca": {"rotation": [-4, 0, 6]},
    }}
    A["animation.sp.povo.sentar"] = {"loop": True, "bones": {
        "root": {"position": [0, -9, 0]},
        "perna_d": {"rotation": [-82, 8, 0]},
        "perna_e": {"rotation": [-82, -8, 0]},
        "braco_d": {"rotation": [-30, 8, 0]},
        "braco_e": {"rotation": [-30, -8, 0]},
        "saia": {"rotation": [-60, 0, 0]},
        "aba": {"rotation": [-70, 0, 0]},
        "avental": {"rotation": [-75, 0, 0]},
    }}
    A["animation.sp.povo.dormir"] = {"loop": True, "bones": {
        "root": {"rotation": [-90, 0, 0], "position": [0, 2.5, 0]},
        "corpo": {"rotation": [f"math.sin({t} * 40) * 1.5", 0, 0]},
        "braco_d": {"rotation": [0, 0, 6]},
        "braco_e": {"rotation": [0, 0, -6]},
        "cabeca": {"rotation": [0, 0, 18]},
        "tranca": {"rotation": [-10, 0, 0]},
    }}
    A["animation.sp.povo.medo"] = {"loop": True, "bones": {
        "braco_d": {"rotation": [f"-150 + math.sin({t} * 900) * 4", 30, 0]},
        "braco_e": {"rotation": [f"-150 - math.sin({t} * 900) * 4", -30, 0]},
        "cabeca": {"rotation": [-10, f"math.sin({t} * 300) * 25", 0]},
        "corpo": {"rotation": [-4, 0, 0]},
    }}
    return A


TRABALHO = {ofi: f"trab_{ofi}" for ofi in OFICIOS}


def controlador():
    """Animation controller do cliente: estados por ação (propriedade sp:acao), com mistura suave."""
    acoes = {0: "livre", 1: "trabalho", 2: "falar", 3: "ouvir", 4: "acenar", 5: "sentar", 6: "dormir", 7: "medo"}
    estados = {}
    for n, nome in acoes.items():
        if nome == "livre":
            anims = ["andar"]
        elif nome == "trabalho":
            anims = [{TRABALHO[o]: f"q.skin_id == {p}"} for p, o in enumerate(OFICIOS)]
        elif nome == "medo":
            anims = ["medo", "andar"]
        else:
            anims = [nome]
        trans = [{acoes[k]: f"v.acao == {k}"} for k in acoes if k != n]
        estados[nome] = {"animations": anims, "transitions": trans, "blend_transition": 0.3}
    return {"controller.animation.sp.povo": {"initial_state": "livre", "states": estados}}


def gerar():
    m = construir()
    m.empacotar()
    imgs = []
    for p, ofi in enumerate(OFICIOS):
        for v in range(N_VAR):
            imgs.append(pintar(m, ofi, v, 1000 + p * 17 + v * 5))
    return m, imgs
