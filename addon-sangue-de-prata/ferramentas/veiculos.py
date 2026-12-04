#!/usr/bin/env python3
"""Carroça de lona puxada por um cavalo de tração: modelo, texturas (4 variações) e animações.

O modelo é desenhado em pixels (16 = 1 bloco), com a frente da carroça para -z, como os modelos do jogo.
"""
import math
import random

from PIL import Image

from modelos import Modelo

# cores de cada papel: (cor base, padrão)
PAL = {
    "madeira": ((128, 92, 56), "tabua"),
    "madeira_escura": ((86, 60, 36), "tabua"),
    "viga": ((70, 48, 28), "veio"),
    "ferro": ((66, 68, 74), "liso"),
    "couro": ((96, 54, 30), "couro"),
    "casco": ((44, 38, 34), "liso"),
    "lata": ((196, 160, 70), "liso"),
    "carga": ((150, 110, 66), "tabua"),
    "saco": ((196, 176, 126), "lona"),
    "barril": ((120, 80, 44), "barril"),
}

# variações: pelagem do cavalo, crina, lona, faixa da lona
VARIACOES = [
    {"pelo": (122, 78, 46), "crina": (34, 24, 18), "patas": (240, 232, 220), "lona": (222, 212, 186), "faixa": (150, 40, 34)},
    {"pelo": (156, 152, 146), "crina": (70, 66, 64), "patas": (236, 234, 230), "lona": (200, 188, 150), "faixa": (40, 70, 120), "malhado": True},
    {"pelo": (42, 36, 34), "crina": (22, 20, 20), "patas": (230, 226, 220), "lona": (178, 58, 44), "faixa": (226, 196, 96)},
    {"pelo": (164, 96, 50), "crina": (226, 210, 170), "patas": (164, 96, 50), "lona": (96, 112, 70), "faixa": (220, 210, 180)},
]


def construir():
    m = Modelo("geometry.sp.carroca")
    m.bone("root", None, [0, 0, 0])
    # ---------------- cavalo de tração ----------------
    m.bone("cavalo", "root", [0, 14, -30])
    m.cubo("cavalo", [-6, 13, -43], [12, 11, 22], "pelo")
    m.cubo("cavalo", [-6.5, 23, -36], [13, 1, 7], "couro", inflate=0.2)        # manta da sela de tiro
    m.cubo("cavalo", [-6.6, 15, -34], [13, 2, 1], "couro", inflate=0.25)       # cilha
    m.cubo("cavalo", [-6.6, 18, -24], [13, 1, 2], "couro", inflate=0.2)        # retranca
    for nome, x, z in (("perna_fe", -4, -39), ("perna_fd", 4, -39), ("perna_te", -4, -25), ("perna_td", 4, -25)):
        m.bone(nome, "cavalo", [x, 14, z])
        m.cubo(nome, [x - 2, 3, z - 2], [4, 11, 4], "pelo")
        m.cubo(nome, [x - 2, 0, z - 2], [4, 3, 4], "patas", inflate=0.35)       # boleto peludo
        m.cubo(nome, [x - 2, 0, z - 2], [4, 1, 4], "casco", inflate=0.4)
    m.bone("pescoco", "cavalo", [0, 21, -40], [30, 0, 0])
    m.cubo("pescoco", [-3, 20, -44], [6, 13, 7], "pelo")
    m.cubo("pescoco", [-1, 22, -38], [2, 12, 2], "crina", inflate=0.1)         # crina
    m.cubo("pescoco", [-4, 18, -45], [8, 6, 9], "couro", inflate=0.3)          # coalheira (colar de tração)
    m.cubo("pescoco", [-4.5, 24, -42], [1, 3, 1], "lata")
    m.cubo("pescoco", [3.5, 24, -42], [1, 3, 1], "lata")
    m.bone("cabeca", "pescoco", [0, 32, -42], [-30, 0, 0])
    m.cubo("cabeca", [-3.5, 29, -54], [7, 6, 12], "cabeca")
    m.cubo("cabeca", [-1, 34, -46], [2, 2, 4], "crina")                        # topete
    m.cubo("cabeca", [-3.7, 30, -51], [7, 1, 1], "couro", inflate=0.15)        # cabeçada
    m.cubo("cabeca", [-3.7, 29, -52], [1, 3, 1], "couro", inflate=0.1)
    m.cubo("cabeca", [2.7, 29, -52], [1, 3, 1], "couro", inflate=0.1)
    m.bone("orelha_e", "cabeca", [-2, 35, -44])
    m.cubo("orelha_e", [-3, 35, -45], [2, 3, 1], "pelo")
    m.bone("orelha_d", "cabeca", [2, 35, -44])
    m.cubo("orelha_d", [1, 35, -45], [2, 3, 1], "pelo")
    m.bone("cauda", "cavalo", [0, 23, -21], [25, 0, 0])
    m.cubo("cauda", [-1.5, 11, -22], [3, 12, 3], "crina")
    # rédeas até o banco
    m.cubo("cavalo", [-4, 24, -42], [1, 1, 30], "couro")
    m.cubo("cavalo", [3, 24, -42], [1, 1, 30], "couro")
    # ---------------- varais ----------------
    m.bone("varais", "root", [0, 15, -10])
    m.cubo("varais", [-8, 15, -40], [1, 1, 30], "viga")
    m.cubo("varais", [7, 15, -40], [1, 1, 30], "viga")
    m.cubo("varais", [-8, 14, -12], [16, 1, 2], "viga")                        # balancim
    # ---------------- carroça ----------------
    m.bone("carroca", "root", [0, 9, 6])
    m.cubo("carroca", [-10, 9, -10], [20, 2, 32], "madeira")
    m.cubo("carroca", [-11, 11, -10], [1, 6, 32], "madeira_escura")
    m.cubo("carroca", [10, 11, -10], [1, 6, 32], "madeira_escura")
    m.cubo("carroca", [-10, 11, -10], [20, 6, 1], "madeira_escura")
    m.cubo("carroca", [-10, 11, 21], [20, 6, 1], "madeira_escura")
    for z in (-10, 5, 20):  # cantoneiras de ferro
        m.cubo("carroca", [-11.2, 10, z], [1, 8, 1], "ferro")
        m.cubo("carroca", [10.2, 10, z], [1, 8, 1], "ferro")
    m.cubo("carroca", [-9, 17, -9], [18, 2, 5], "madeira")                      # banco do condutor
    m.cubo("carroca", [-9, 19, -5], [18, 4, 1], "madeira_escura")
    m.cubo("carroca", [-8, 11, -4], [6, 6, 5], "carga")                         # caixote
    m.cubo("carroca", [3, 11, -4], [5, 7, 5], "barril")                         # barril
    m.cubo("carroca", [-9, 11, 16], [6, 4, 4], "saco")                          # saco de farinha
    # lona sobre arcos
    m.bone("lona", "carroca", [0, 17, 10])
    # lona em arco: camadas cada vez mais estreitas, com os arcos de madeira por fora
    for (x, y, w, h) in ((-11.5, 17, 23, 8), (-10.5, 25, 21, 2), (-9, 27, 18, 2), (-6.5, 29, 13, 1)):
        m.cubo("lona", [x, y, 1], [w, h, 20], "lona", inflate=0.3)
    for z in (0, 10, 20):
        for (x, y, w, h) in ((-12, 17, 24, 8), (-11, 25, 22, 2), (-9.5, 27, 19, 2), (-7, 29, 14, 1)):
            m.cubo("lona", [x, y, z], [w, h, 1], "madeira_escura", inflate=0.12)
    # eixos
    m.cubo("carroca", [-12, 5, -2], [24, 2, 2], "ferro")
    m.cubo("carroca", [-12, 7, 15], [24, 2, 2], "ferro")
    # rodas (discos: a textura corta a roda em círculo)
    for nome, x, y, z, r in (("roda_fe", -13, 6, -1, 6), ("roda_fd", 11, 6, -1, 6), ("roda_te", -13, 8, 16, 8), ("roda_td", 11, 8, 16, 8)):
        m.bone(nome, "root", [x + 1, y, z])
        m.cubo(nome, [x, y - r, z - r], [2, 2 * r, 2 * r], "roda")
    return m


def _ruido(rng, c, a):
    return tuple(max(0, min(255, int(v + rng.uniform(-a, a)))) for v in c)


def _mul(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def pintar(m, var, seed):
    tw, th = m.empacotar()
    img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    px = img.load()
    rng = random.Random(seed)
    cores = dict({k: v for k, v in PAL.items()})
    cores["pelo"] = (var["pelo"], "pelo")
    cores["cabeca"] = (var["pelo"], "pelo")
    cores["crina"] = (var["crina"], "crina")
    cores["patas"] = (var["patas"], "pelo")
    cores["lona"] = (var["lona"], "lona")
    for c in m.cubos:
        u, v = c["uv"]
        w, h, d = c["size"]
        papel = c["papel"]
        faces = {
            "leste": (u, v + d, d, h, 0.86), "norte": (u + d, v + d, w, h, 1.0), "oeste": (u + d + w, v + d, d, h, 0.86),
            "sul": (u + 2 * d + w, v + d, w, h, 0.8), "cima": (u + d, v, w, d, 1.1), "baixo": (u + d + w, v, w, d, 0.6),
        }
        if papel == "roda":
            for nome, (x0, y0, fw, fh, s) in faces.items():
                if nome not in ("leste", "oeste"):
                    continue
                cx, cy, r = (fw - 1) / 2, (fh - 1) / 2, fw / 2
                for j in range(fh):
                    for i in range(fw):
                        dx, dy = i - cx, j - cy
                        dd = math.hypot(dx, dy)
                        if dd > r - 0.2:
                            continue
                        ang = math.atan2(dy, dx)
                        if dd > r - 1.6:
                            cor = (52, 50, 54) if dd > r - 0.9 else (92, 62, 36)       # aro de ferro e madeira
                        elif dd < 1.4:
                            cor = (60, 60, 66)                                          # cubo
                        elif min(abs(math.sin(ang * 4)), 1) < 0.32:
                            cor = (128, 90, 54)                                         # raios
                        else:
                            continue
                        px[x0 + i, y0 + j] = _ruido(rng, cor, 6) + (255,)
            continue
        base, pad = cores.get(papel, ((255, 0, 255), "liso"))
        for nome, (x0, y0, fw, fh, s) in faces.items():
            if fw <= 0 or fh <= 0:
                continue
            b = _mul(base, s)
            for j in range(fh):
                for i in range(fw):
                    cor = b
                    if pad == "tabua":
                        if nome in ("cima", "baixo"):
                            if i % 4 == 3:
                                cor = _mul(b, 0.72)
                        elif j % 3 == 2:
                            cor = _mul(b, 0.74)
                        cor = _ruido(rng, cor, 9)
                    elif pad == "veio":
                        cor = _ruido(rng, _mul(b, 0.9 + 0.1 * math.sin(i * 1.7 + j * 0.3)), 5)
                    elif pad == "lona":
                        dobra = 0.9 + 0.1 * math.sin(i * 0.9)
                        cor = _ruido(rng, _mul(b, dobra), 5)
                        if papel == "lona" and nome in ("leste", "oeste") and fh - 4 <= j <= fh - 3:
                            cor = _ruido(rng, var["faixa"], 6)
                    elif pad == "pelo":
                        cor = _ruido(rng, _mul(b, 1.0 - 0.12 * (j / max(1, fh))), 8)
                        if var.get("malhado") and papel in ("pelo",) and rng.random() < 0.18:
                            cor = _mul(cor, 1.18)
                    elif pad == "crina":
                        cor = _ruido(rng, _mul(b, 0.85 + 0.25 * ((i * 7) % 3) / 2), 6)
                    elif pad == "barril":
                        cor = _ruido(rng, b, 8)
                        if nome not in ("cima", "baixo") and j in (1, fh - 2):
                            cor = (60, 60, 64)
                    elif pad == "couro":
                        cor = _ruido(rng, b, 5)
                        if (i + j) % 7 == 0:
                            cor = _mul(cor, 1.15)
                    else:
                        cor = _ruido(rng, b, 6)
                    px[x0 + i, y0 + j] = cor + (255,)
        if papel == "cabeca":
            # olhos perto da frente (-z) nas duas laterais; narinas e focinho escuro na frente
            x0, y0, fw, fh, _ = faces["leste"]
            for (ex, ey) in ((x0 + fw - 5, y0 + 1), (faces["oeste"][0] + 4, faces["oeste"][1] + 1)):
                px[ex, ey] = (16, 12, 10, 255)
                px[ex, ey + 1] = (40, 30, 24, 255)
            x0, y0, fw, fh, _ = faces["norte"]
            for i in range(fw):
                for j in range(fh):
                    if j >= fh - 3:
                        px[x0 + i, y0 + j] = _ruido(rng, _mul(var["pelo"], 0.55), 4) + (255,)
            px[x0 + 1, y0 + fh - 2] = (14, 10, 8, 255)
            px[x0 + fw - 2, y0 + fh - 2] = (14, 10, 8, 255)
            # lista branca na testa em algumas pelagens
            if var["patas"] != var["pelo"]:
                xs, ys, fw2, fh2, _ = faces["cima"]
                for j in range(fh2):
                    px[xs + fw2 // 2, ys + j] = (236, 232, 224, 255)
    return img


def animacoes():
    d = "q.modified_distance_moved"
    s = "q.modified_move_speed"
    andar = {
        "roda_fe": {"rotation": [f"{d} * 152.8", 0, 0]},
        "roda_fd": {"rotation": [f"{d} * 152.8", 0, 0]},
        "roda_te": {"rotation": [f"{d} * 114.6", 0, 0]},
        "roda_td": {"rotation": [f"{d} * 114.6", 0, 0]},
        "perna_fe": {"rotation": [f"math.cos({d} * 38) * 32 * {s}", 0, 0]},
        "perna_td": {"rotation": [f"math.cos({d} * 38) * 32 * {s}", 0, 0]},
        "perna_fd": {"rotation": [f"-math.cos({d} * 38) * 32 * {s}", 0, 0]},
        "perna_te": {"rotation": [f"-math.cos({d} * 38) * 32 * {s}", 0, 0]},
        "pescoco": {"rotation": [f"math.sin({d} * 76) * 4 * {s}", 0, 0]},
        "carroca": {"rotation": [f"math.sin({d} * 60) * 0.8 * {s}", 0, f"math.sin({d} * 47) * 1.2 * {s}"]},
    }
    vida = {
        "cavalo": {"position": [0, "math.sin(q.life_time * 70) * 0.15", 0]},
        "cauda": {"rotation": ["math.sin(q.life_time * 90) * 4", "math.sin(q.life_time * 55) * 14", 0]},
        "orelha_e": {"rotation": [0, 0, "-math.max(0, math.sin(q.life_time * 41) - 0.85) * 160"]},
        "orelha_d": {"rotation": [0, 0, "math.max(0, math.sin(q.life_time * 37 + 50) - 0.85) * 160"]},
        "cabeca": {"rotation": ["math.max(0, math.sin(q.life_time * 13) - 0.8) * 60", "math.sin(q.life_time * 17) * 6", 0]},
    }
    return {
        "animation.sp.carroca.andar": {"loop": True, "bones": andar},
        "animation.sp.carroca.vida": {"loop": True, "bones": vida},
    }


def gerar():
    m = construir()
    imgs = [pintar(m, var, 700 + i) for i, var in enumerate(VARIACOES)]
    return m, imgs
