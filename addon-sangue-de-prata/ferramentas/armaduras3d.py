#!/usr/bin/env python3
"""Armaduras 3D das escolas: vestem como roupa (casaco, capuz, ombreiras, braçadeiras, caneleiras,
botas com punho), cada escola com uma silhueta própria, e o "olhar de mutação": olhos de pupila
fina na cor da escola, desenhados sobre o rosto quando o capuz/elmo está vestido.

Os ossos têm os nomes do esqueleto do jogador (head, body, rightArm, leftArm, rightLeg, leftLeg),
então cada peça acompanha o corpo e as animações do jogador.
"""
import math
import random

from PIL import Image

from modelos import Modelo, hex_rgb

# silhuetas por escola
ESTILO = {
    "lobo": {"capuz": "pelo_lobo", "gola": "pelo", "ombro": "couro", "abas": True, "capa": False, "pelo": (150, 150, 146)},
    "gato": {"capuz": "lenco", "gola": "tecido", "ombro": None, "abas": True, "capa": False, "faixa": True, "pelo": (180, 150, 100)},
    "grifo": {"capuz": "elmo", "gola": "metal", "ombro": "metal", "abas": True, "capa": True, "tabardo": True, "pelo": (220, 220, 220)},
    "urso": {"capuz": "pelo_urso", "gola": "pelo", "ombro": "metal", "abas": True, "capa": True, "pesada": True, "pelo": (96, 70, 48)},
    "vibora": {"capuz": "mascara", "gola": "tecido", "ombro": "couro", "abas": True, "capa": False, "pelo": (40, 40, 40)},
    "manticora": {"capuz": "turbante", "gola": "tecido", "ombro": None, "abas": True, "capa": False, "faixa": True, "pelo": (150, 80, 50)},
    "garca": {"capuz": "capuz", "gola": "tecido", "ombro": "couro", "abas": True, "capa": False, "longo": True, "pelo": (200, 210, 210)},
    "lince": {"capuz": "capuz_ponta", "gola": "tecido", "ombro": "couro", "abas": False, "capa": True, "pelo": (70, 60, 80)},
}


def _x(m, osso, origem, tam, papel, inflate=0.0, rot=None, pivo=None):
    """Peça extra (pintada pelo pintor de personagens3d)."""
    c = m.cubo(osso, origem, tam, "x_" + papel, inflate=inflate)
    if rot:
        c["extra"] = {"rotation": rot, "pivot": pivo}
    return c


def _bainhas_costas(m):
    """Duas bainhas cruzadas nas costas, com os punhos das espadas aparecendo sobre os ombros."""
    for lado in (1, -1):
        rot, piv = [0, 0, -26 * lado], [0, 15, 3.6]
        _x(m, "body", [-0.5, 5, 3.0], [1, 14, 1], "bainha", inflate=0.25, rot=rot, pivo=piv)
        _x(m, "body", [-0.5, 18.4, 2.9], [1, 1, 1], "pomo", inflate=0.35, rot=rot, pivo=piv)    # boca da bainha
        _x(m, "body", [-2, 19.5, 2.9], [4, 1, 1], "guarda", inflate=0.1, rot=rot, pivo=piv)
        _x(m, "body", [-0.5, 20.5, 3.0], [1, 4, 1], "cabo", rot=rot, pivo=piv)
        _x(m, "body", [-0.5, 24.5, 2.9], [1, 1, 1], "pomo", inflate=0.2, rot=rot, pivo=piv)
    _x(m, "body", [-4.6, 17, -2], [9, 1, 4], "correia", inflate=0.68, rot=[0, 0, 34], pivo=[0, 17.5, 0])
    _x(m, "body", [-4.6, 17, -2], [9, 1, 4], "correia", inflate=0.66, rot=[0, 0, -34], pivo=[0, 17.5, 0])
    _x(m, "body", [-0.5, 17, -3.0], [1, 1, 1], "fivela", inflate=0.15)


def construir(peca, esc_id):
    E = ESTILO[esc_id]
    m = Modelo(f"geometry.sp.arm_{esc_id}_{peca}")
    if peca == "capacete":
        m.bone("head", None, [0, 24, 0])
        tipo = E["capuz"]
        if tipo == "elmo":
            m.cubo("head", [-4, 24, -4], [8, 8, 8], "elmo", inflate=0.85)
            m.cubo("head", [-0.5, 25, -5.2], [1, 6, 1], "metal")                 # nasal
            m.cubo("head", [-0.5, 32.5, -3], [1, 2, 7], "pluma")                  # crista
        elif tipo == "turbante":
            m.cubo("head", [-4, 27, -4], [8, 5, 8], "turbante", inflate=0.9)
            m.cubo("head", [-4, 29, -4], [8, 2, 8], "turbante2", inflate=1.25)
            m.cubo("head", [-1, 24, 4.6], [2, 5, 1], "turbante2")                 # ponta solta
        else:
            m.cubo("head", [-4, 24, -4], [8, 8, 8], "capuz", inflate=0.95)
            m.cubo("head", [-3, 26, 4.9], [6, 4, 2], "capuz2", inflate=0.3)       # caimento atrás
            if tipo == "capuz_ponta":
                m.cubo("head", [-1.5, 28, 5.5], [3, 3, 3], "capuz2")
                m.cubo("head", [-0.5, 27, 8.2], [1, 2, 2], "capuz2")
            if tipo == "pelo_urso":
                m.cubo("head", [-4.5, 32.5, -1], [2, 2, 1], "pelo")
                m.cubo("head", [2.5, 32.5, -1], [2, 2, 1], "pelo")
            if tipo == "pelo_lobo":
                m.cubo("head", [-4, 30, -4], [8, 2, 8], "pelo", inflate=1.15)     # pelo de lobo sobre o capuz
        if tipo in ("mascara", "lenco"):
            m.cubo("head", [-4, 24, -4.6], [8, 3, 1], "mascara", inflate=0.35)
        m.cubo("head", [-3, 27, -4.12], [6, 1, 1], "olhos", inflate=0.04)       # olhar de mutação
        m.bone("body", None, [0, 24, 0])
        if tipo == "elmo":
            _x(m, "body", [-4.5, 21, -2.5], [9, 3, 5], "malha", inflate=0.9)        # cota de malha sobre os ombros
        elif tipo == "turbante":
            _x(m, "body", [-4.5, 20.5, -2.5], [9, 3, 5], "faixa_escola", inflate=1.0)
            _x(m, "body", [2.5, 12, 2.6], [2, 9, 1], "faixa_escola")              # ponta do tecido nas costas
        else:
            _x(m, "body", [-4.5, 20.5, -2.5], [9, 3, 5], "capuz_manto", inflate=1.05)  # capuz desce sobre os ombros
            _x(m, "body", [-3.5, 16, 2.6], [7, 5, 1], "capuz_manto", inflate=0.5)
    elif peca == "peitoral":
        m.bone("body", None, [0, 24, 0])
        m.bone("rightArm", None, [-5, 22, 0])
        m.bone("leftArm", None, [5, 22, 0])
        m.cubo("body", [-4, 12, -2], [8, 12, 4], "casaco", inflate=0.6)
        m.cubo("body", [-4, 21.5, -2], [8, 2, 4], E["gola"], inflate=0.8)
        m.cubo("body", [-4, 12, -2], [8, 2, 4], "cinto", inflate=0.95)
        if E.get("faixa"):
            m.cubo("body", [-4, 14, -2], [8, 2, 4], "faixa", inflate=0.85)
        if E["abas"]:
            comp = 9 if E.get("longo") else 6
            m.cubo("body", [-4, 12 - comp, 1.5], [8, comp, 1], "casaco_aba", inflate=0.35)
            m.cubo("body", [-4, 12 - comp + 1, -2.5], [3, comp - 1, 1], "casaco_aba", inflate=0.35)
            m.cubo("body", [1, 12 - comp + 1, -2.5], [3, comp - 1, 1], "casaco_aba", inflate=0.35)
        if E.get("tabardo"):
            m.cubo("body", [-2, 4, -3], [4, 18, 1], "tabardo", inflate=0.3)
        if E["capa"]:
            m.cubo("body", [-4.5, 5, 2.6], [9, 18, 1], "capa", inflate=0.2)
        _bainhas_costas(m)
        _x(m, "body", [-4.6, 10.6, -2.0], [2, 2.5, 3], "bolsa", inflate=0.3)             # bolsa de ervas
        for k in range(3):
            _x(m, "body", [1.0 + k * 1.2, 10.8, -3.3], [1, 2, 1], "frasco")              # frascos no cinto
        for osso, x0, sx in (("rightArm", -8, -1), ("leftArm", 4, 1)):
            m.cubo(osso, [x0, 12, -2], [4, 12, 4], "manga", inflate=0.55)
            m.cubo(osso, [x0, 12, -2], [4, 5, 4], "bracadeira", inflate=0.75)
            if E["ombro"]:
                pes = 1 if E.get("pesada") else 0
                m.cubo(osso, [x0 - (0.5 if sx < 0 else -0.5) * 1, 20 - pes, -2.5], [4 + pes, 4 + pes, 5], "ombro_" + E["ombro"], inflate=0.5)
                # segunda placa, mais alta e saliente
                m.cubo(osso, [x0 - (0.8 if sx < 0 else -0.8), 22.2 - pes, -2.8], [4 + pes, 1, 5.6], "ombro_" + E["ombro"], inflate=0.7)
            else:
                _x(m, osso, [x0, 19, -2.5], [4, 4, 5], "faixa_escola", inflate=0.6)     # tecido enrolado no ombro
    elif peca == "calcas":
        m.bone("body", None, [0, 24, 0])
        m.bone("rightLeg", None, [-1.9, 12, 0])
        m.bone("leftLeg", None, [1.9, 12, 0])
        m.cubo("body", [-4, 10, -2], [8, 3, 4], "calca", inflate=0.55)
        if E.get("pesada") or E["capuz"] == "elmo":
            m.cubo("body", [-4, 6, -2.8], [8, 4, 1], "metal", inflate=0.3)           # fraldão
        for osso, x0 in (("rightLeg", -3.9), ("leftLeg", -0.1)):
            m.cubo(osso, [x0, 0, -2], [4, 12, 4], "calca", inflate=0.45)
            m.cubo(osso, [x0, 5, -2.9], [4, 3, 1], "joelheira", inflate=0.5)
            m.cubo(osso, [x0 + 1, 6, -3.6], [2, 1, 1], "joelheira", inflate=0.2)
        _x(m, "rightLeg", [-4.9, 7, -1.5], [1, 3, 3], "bolsa", inflate=0.2)
        _x(m, "rightLeg", [-4.4, 8.5, -2.4], [1, 1, 5], "correia", inflate=0.5)
    else:  # botas
        m.bone("rightLeg", None, [-1.9, 12, 0])
        m.bone("leftLeg", None, [1.9, 12, 0])
        punho = "pelo" if E["gola"] == "pelo" else "bota_punho"
        for osso, x0 in (("rightLeg", -3.9), ("leftLeg", -0.1)):
            m.cubo(osso, [x0, 0, -2], [4, 5, 4], "bota", inflate=0.6)
            m.cubo(osso, [x0, 5, -2], [4, 2, 4], punho, inflate=0.85)
            m.cubo(osso, [x0, 0, -2.9], [4, 2, 1], "bota_bico", inflate=0.4)
            m.cubo(osso, [x0, 2.2, -2.2], [4, 1, 4], "bota_punho", inflate=0.75)        # tira com fivela
            _x(m, osso, [x0 + 1.5, 2.2, -3.3], [1, 1, 1], "fivela")
    m.empacotar()
    return m


def _r(rng, c, a):
    return tuple(max(0, min(255, int(v + rng.uniform(-a, a)))) for v in c[:3])


def _m(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def _faces(c):
    u, v = c["uv"]
    w, h, d = c["size"]
    return {"leste": (u, v + d, d, h, 0.86), "norte": (u + d, v + d, w, h, 1.0), "oeste": (u + d + w, v + d, d, h, 0.86),
            "sul": (u + 2 * d + w, v + d, w, h, 0.8), "cima": (u + d, v, w, d, 1.1), "baixo": (u + d + w, v, w, d, 0.65)}


def pintar(m, esc_id, cores, img=None):
    """Pinta as peças da armadura. Com img, pinta por cima dela (cubos de papel "x_..." e "pele_..." ficam de fora)."""
    E = ESTILO[esc_id]
    c1, c2, c3 = (hex_rgb(c) for c in cores)
    rng = random.Random(sum(map(ord, esc_id)))
    if img is None:
        img = Image.new("RGBA", (m.tw, m.th), (0, 0, 0, 0))
    px = img.load()
    metal = (150, 156, 166) if not E.get("pesada") else (126, 130, 138)
    couro = _m(c2, 0.95)
    pelo = E["pelo"]

    def cor(papel, nome, i, j, fw, fh, s):
        if papel in ("casaco", "casaco_aba", "manga"):
            base = c2 if papel != "manga" else _m(c2, 0.9)
            k = _r(rng, _m(base, s * (0.93 + 0.07 * math.sin(i * 1.7 + j * 0.4))), 5)
            if nome == "norte" and papel == "casaco":
                if i in (3, 4) and j % 3 == 1:
                    return _m(c3, 0.9)  # fecho
                if i in (0, fw - 1):
                    return _m(c1, s)
                if j == 4 and 1 <= i <= 6:
                    return _m(c1, s * 1.1)  # costura do peito
            if papel == "casaco_aba" and j == fh - 1:
                return _m(c1, s)
            if (i + j * 3) % 11 == 0:
                return _m(k, 1.12)  # pesponto
            return k
        if papel in ("couro", "bracadeira", "joelheira", "bota", "bota_bico", "ombro_couro", "cinto", "bainha"):
            base = _m(c1, 1.25) if papel in ("bota", "bota_bico") else couro if papel != "cinto" else (64, 44, 30)
            k = _r(rng, _m(base, s), 4)
            if papel == "cinto" and nome == "norte" and i in (3, 4):
                return (200, 180, 110) if j == 0 or i == 3 else (150, 130, 80)
            if papel == "bracadeira" and j in (1, fh - 2) and nome != "cima":
                return (46, 34, 26) if i % 3 else (190, 190, 196)  # tiras com rebite
            if papel == "bainha":
                return (52, 36, 26) if i not in (0, fw - 1) else (180, 180, 186)
            if papel == "ombro_couro" and j == fh - 1:
                return _m(c3, 0.85)
            if papel == "bota" and j == fh - 1:
                return (34, 26, 20)
            return k
        if papel in ("metal", "ombro_metal", "elmo"):
            k = _r(rng, _m(metal, s * (0.9 + 0.1 * ((i + j) % 2))), 4)
            if (i in (0, fw - 1) or j in (0, fh - 1)) and nome != "cima":
                return _m(metal, s * 1.15)
            if papel == "ombro_metal" and j == 1:
                return _m(c3, s)
            if papel == "elmo" and nome == "norte":
                if 2 <= j <= 6 and 1 <= i <= 6:
                    return None  # rosto aberto
            if papel == "elmo" and nome == "baixo":
                return None
            return k
        if papel == "pluma":
            return _r(rng, _m(c3, s), 8)
        if papel in ("pelo", "bota_punho"):
            base = pelo if papel == "pelo" else _m(c1, 1.3)
            return _r(rng, _m(base, s * (0.82 + 0.18 * ((i * 7 + j * 3) % 5) / 4)), 10)
        if papel in ("capuz", "capuz2", "capa", "turbante", "turbante2", "tecido", "faixa", "tabardo", "mascara", "calca"):
            base = {"capuz": c1, "capuz2": c1, "capa": _m(c1, 1.1), "turbante": c2, "turbante2": c3, "tecido": c1, "faixa": c3,
                    "tabardo": c3, "mascara": _m(c1, 0.9), "calca": _m(c1, 1.15)}[papel]
            if papel == "capuz":
                if nome == "baixo":
                    return None
                if nome == "norte" and j >= 1 and 1 <= i <= fw - 2:
                    return None  # abertura do rosto
            if papel == "turbante" and nome == "norte" and j >= 2 and 1 <= i <= 6:
                return None
            if papel == "tabardo" and nome == "norte" and 5 <= j <= 9 and 1 <= i <= 2:
                return _m(c1, 0.8)  # emblema
            if papel == "capa" and j == fh - 1:
                return _m(c3, 0.7)
            k = _r(rng, _m(base, s * (0.88 + 0.12 * math.sin(i * 1.3 + j * 0.25))), 5)
            if papel == "turbante2" and (i + j) % 3 == 0:
                k = _m(k, 0.85)
            return k
        if papel == "olhos":
            if nome != "norte":
                return None
            # pupila vertical na cor da escola, brilho amarelado — o olhar de quem passou pelas mutações
            if i in (0, 4):
                return (236, 224, 150)
            if i in (1, 5):
                return _m(c3, 1.15)
            return None
        return (255, 0, 255)

    for c in m.cubos:
        if c["papel"].startswith(("x_", "pele_")):
            continue
        for nome, (x0, y0, fw, fh, s) in _faces(c).items():
            for j in range(fh):
                for i in range(fw):
                    k = cor(c["papel"], nome, i, j, fw, fh, s)
                    if k is not None:
                        px[x0 + i, y0 + j] = tuple(k) + (255,)
    return img


def gerar(esc_id, cores):
    """Devolve {peca: (modelo, imagem)}."""
    out = {}
    for peca in ("capacete", "peitoral", "calcas", "botas"):
        import personagens3d
        m = construir(peca, esc_id)
        img = pintar(m, esc_id, cores)
        personagens3d.pintar_extras(m, img, esc_id, cores, esc_id, seed=len(peca))
        out[peca] = (m, img)
    return out
