# -*- coding: utf-8 -*-
"""Skins dos NPCs (bruxos, mestres e mercador), camadas de armadura das escolas
e o pós-processamento "dark fantasy" aplicado às texturas."""
import random
import colorsys
from PIL import Image
from modelos import hex_rgb, mul, mix


def faces(u, v, w, h, d):
    return {
        "topo": (u + d, v, w, d), "baixo": (u + d + w, v, w, d),
        "dir": (u, v + d, d, h), "frente": (u + d, v + d, w, h),
        "esq": (u + d + w, v + d, d, h), "tras": (u + 2 * d + w, v + d, w, h),
    }


class Pintor:
    def __init__(self, img, seed):
        self.img = img
        self.px = img.load()
        self.rng = random.Random(seed)

    def ret(self, x, y, w, h, cor, ruido=0.07, grad=0.0):
        for j in range(h):
            for i in range(w):
                f = 1.0 + self.rng.uniform(-ruido, ruido) - grad * (j / max(1, h - 1))
                self.px[x + i, y + j] = mul(cor, f) + (255,)

    def pt(self, x, y, cor, a=255):
        self.px[x, y] = tuple(cor) + (a,)

    def caixa(self, u, v, w, h, d, cor, ruido=0.07, grad=0.12):
        for nome, (x, y, fw, fh) in faces(u, v, w, h, d).items():
            s = {"topo": 1.1, "baixo": 0.7, "dir": 0.88, "esq": 0.88, "frente": 1.0, "tras": 0.82}[nome]
            self.ret(x, y, fw, fh, mul(cor, s), ruido, grad if nome not in ("topo", "baixo") else 0)

    def limpar(self, u, v, w, h, d):
        for nome, (x, y, fw, fh) in faces(u, v, w, h, d).items():
            for j in range(fh):
                for i in range(fw):
                    self.px[x + i, y + j] = (0, 0, 0, 0)


# ----------------------------------------------------------------------------
# Skins 64x64 (layout padrão do modelo humanoide)
# ----------------------------------------------------------------------------
PELES = ["#c89b7b", "#a87858", "#e0b898", "#8a5a3c", "#d8a888"]


def skin_bruxo(cores, seed, cabelo, mestre=False, barba=False, cicatriz=False, mercador=False):
    c1, c2, c3 = (hex_rgb(c) for c in cores)
    rng = random.Random(seed)
    pele = hex_rgb(PELES[seed % len(PELES)])
    cab = hex_rgb(cabelo)
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    P = Pintor(img, seed)

    # ---- cabeça
    P.caixa(0, 0, 8, 8, 8, pele, 0.05, 0.0)
    F = faces(0, 0, 8, 8, 8)
    fx, fy = F["frente"][:2][0], F["frente"][1]
    # cabelo: topo, trás e laterais
    P.ret(*F["topo"], cab, 0.12)
    P.ret(*F["tras"], cab, 0.12)
    for lado in ("dir", "esq"):
        x, y, w, h = F[lado]
        P.ret(x, y, w, 4 if not mestre else 7, cab, 0.12)
    P.ret(fx, fy, 8, 2, cab, 0.12)  # franja
    P.pt(fx, fy + 2, mul(cab, 0.9))
    P.pt(fx + 7, fy + 2, mul(cab, 0.9))
    # sobrancelhas e olhos mutantes (íris amarela com pupila em fenda)
    sob = mul(cab, 0.6)
    for x in (1, 2, 5, 6):
        P.pt(fx + x, fy + 2, sob)
    olho = (225, 185, 40) if not mercador else (70, 110, 150)
    for x0 in (1, 5):
        P.pt(fx + x0, fy + 3, (235, 232, 220))
        P.pt(fx + x0 + 1, fy + 3, olho)
    # nariz, boca
    P.pt(fx + 3, fy + 4, mul(pele, 0.82))
    P.pt(fx + 4, fy + 4, mul(pele, 0.82))
    for x in range(2, 6):
        P.pt(fx + x, fy + 6, mul(pele, 0.55))
    if barba or mestre:
        b = cab if not mestre else (200, 200, 196)
        for x in range(1, 7):
            P.pt(fx + x, fy + 7, mul(b, 1.0 + rng.uniform(-0.1, 0.1)))
        for x in (1, 6):
            P.pt(fx + x, fy + 6, mul(b, 0.95))
            P.pt(fx + x, fy + 5, mul(b, 0.9))
        P.pt(fx + 2, fy + 6, mul(b, 0.9))
        P.pt(fx + 5, fy + 6, mul(b, 0.9))
    if cicatriz:
        for k in range(4):
            P.pt(fx + 5 + (k % 2), fy + 2 + k, (150, 70, 60))
    if mestre:
        # capuz na camada externa
        H = faces(32, 0, 8, 8, 8)
        capuz = mul(c1, 1.1)
        for nome, (x, y, w, h) in H.items():
            if nome == "baixo":
                continue
            P.ret(x, y, w, h, capuz, 0.1)
        x, y, w, h = H["frente"]
        for j in range(2, 8):
            for i in range(1, 7):
                P.px[x + i, y + j] = (0, 0, 0, 0)
    if mercador:
        H = faces(32, 0, 8, 8, 8)
        chapeu = (70, 46, 30)
        x, y, w, h = H["topo"]
        P.ret(x, y, w, h, chapeu, 0.1)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = H[nome]
            P.ret(x, y, w, 2, chapeu, 0.1)
            for i in range(w):
                P.pt(x + i, y + 2, mul(chapeu, 0.7))

    # ---- corpo (gibão de couro com tira das espadas e o colar)
    roupa = c2 if not mercador else (88, 70, 44)
    P.caixa(16, 16, 8, 12, 4, roupa, 0.09, 0.15)
    B = faces(16, 16, 8, 12, 4)
    bx, by = B["frente"][:2][0], B["frente"][1]
    couro = mul(c1, 0.9) if not mercador else (60, 40, 25)
    if not mercador:
        for k in range(12):  # correia diagonal
            x = bx + min(7, int(k * 7 / 11))
            P.pt(x, by + k, couro)
            if x + 1 < bx + 8:
                P.pt(x + 1, by + k, mul(couro, 0.8))
        # colar: corrente em V e pingente da escola
        prata = (190, 196, 206)
        for k in range(3):
            P.pt(bx + 2 + k, by + k, prata)
            P.pt(bx + 5 - k, by + k, prata)
        P.pt(bx + 3, by + 3, c3)
        P.pt(bx + 4, by + 3, c3)
        P.pt(bx + 3, by + 4, mul(c3, 0.7))
        P.pt(bx + 4, by + 4, mul(c3, 0.7))
    # cinto
    for i in range(8):
        P.pt(bx + i, by + 9, mul(couro, 0.75))
    P.pt(bx + 3, by + 9, (200, 180, 110))
    P.pt(bx + 4, by + 9, (200, 180, 110))
    # gola
    for i in range(8):
        P.pt(bx + i, by, mul(roupa, 1.25))
    # costas: duas espadas cruzadas
    tx, ty = B["tras"][0], B["tras"][1]
    if not mercador:
        for k in range(10):
            P.pt(tx + 1 + min(6, k * 6 // 9), ty + k, (150, 155, 165))
            P.pt(tx + 6 - min(6, k * 6 // 9), ty + k, (205, 210, 220))
        P.pt(tx, ty, (90, 60, 35))
        P.pt(tx + 7, ty, (90, 60, 35))
    if mestre:
        # manto: o tecido desce pelas laterais e costas
        for nome in ("tras", "dir", "esq"):
            x, y, w, h = B[nome]
            for j in range(h):
                for i in range(w):
                    if rng.random() < 0.6:
                        P.pt(x + i, y + j, mul(c1, 1.0 + rng.uniform(-0.08, 0.08)))

    # ---- braços (manga, bracelete e luva)
    for (u, v) in ((40, 16), (32, 48)):
        P.caixa(u, v, 4, 12, 4, roupa, 0.09, 0.1)
        A = faces(u, v, 4, 12, 4)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = A[nome]
            P.ret(x, y + 6, w, 4, couro, 0.1)       # bracelete
            for i in range(w):
                if i % 2 == 0:
                    P.pt(x + i, y + 7, (160, 165, 175))  # tachas
            P.ret(x, y + 10, w, 2, mul(couro, 0.6), 0.05)  # luva
        x, y, w, h = A["topo"]
        P.ret(x, y, w, h, mul(c3, 0.8) if not mercador else roupa, 0.1)  # ombreira
        x, y, w, h = A["baixo"]
        P.ret(x, y, w, h, pele, 0.05)

    # ---- pernas (calça escura e botas)
    calca = mul(c1, 1.15) if not mestre else mul(c1, 1.0)
    for (u, v) in ((0, 16), (16, 48)):
        P.caixa(u, v, 4, 12, 4, calca, 0.08, 0.1)
        L = faces(u, v, 4, 12, 4)
        bota = (38, 28, 22)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = L[nome]
            P.ret(x, y + 6, w, 6, bota, 0.08)
            for i in range(w):
                P.pt(x + i, y + 7, mul(bota, 1.5))
        P.ret(*L["baixo"], (25, 18, 14), 0.05)
    return img


# ----------------------------------------------------------------------------
# Camadas de armadura (64x32) com visual de couro, placas e capuz
# ----------------------------------------------------------------------------

def camada_armadura(cores, camada, pesada=False):
    c1, c2, c3 = (hex_rgb(c) for c in cores)
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    P = Pintor(img, sum(c1) + camada)
    metal = (118, 124, 134) if not pesada else (140, 146, 156)
    if camada == 1:
        # capuz / elmo: face aberta
        P.caixa(0, 0, 8, 8, 8, c2, 0.1)
        H = faces(0, 0, 8, 8, 8)
        x, y, w, h = H["frente"]
        for j in range(2, 8):
            for i in range(1, 7):
                P.px[x + i, y + j] = (0, 0, 0, 0)
        for i in range(8):
            P.pt(x + i, y + 1, c3)
        if pesada:
            for nome in ("dir", "esq", "tras"):
                xx, yy, ww, hh = H[nome]
                P.ret(xx, yy + 2, ww, 3, metal, 0.08)
        # peitoral
        P.caixa(16, 16, 8, 12, 4, c2, 0.1, 0.15)
        B = faces(16, 16, 8, 12, 4)
        bx, by = B["frente"][:2][0], B["frente"][1]
        for j in range(12):
            for i in range(8):
                if (i in (0, 7)) or j in (0, 6):
                    P.pt(bx + i, by + j, mul(c1, 1.1))
        if pesada:
            P.ret(bx + 1, by + 1, 6, 5, metal, 0.08)
        for k in range(12):
            x = bx + min(7, int(k * 7 / 11))
            P.pt(x, by + k, mul(c1, 0.8))
        P.ret(bx + 3, by + 2, 2, 2, c3, 0.05)  # emblema
        for i in range(8):
            P.pt(bx + i, by + 9, (50, 34, 22))
        P.pt(bx + 3, by + 9, (210, 190, 120))
        tx, ty = B["tras"][0], B["tras"][1]
        for k in range(10):
            P.pt(tx + 1 + min(6, k * 6 // 9), ty + k, (150, 155, 165))
            P.pt(tx + 6 - min(6, k * 6 // 9), ty + k, (205, 210, 220))
        # braços: ombreiras e braceletes
        P.caixa(40, 16, 4, 12, 4, c2, 0.1, 0.1)
        A = faces(40, 16, 4, 12, 4)
        P.ret(*A["topo"], metal if pesada else c3, 0.08)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = A[nome]
            P.ret(x, y, w, 3, metal if pesada else mul(c3, 0.8), 0.08)
            P.ret(x, y + 7, w, 4, mul(c1, 1.1), 0.1)
            for i in range(0, w, 2):
                P.pt(x + i, y + 8, (170, 175, 185))
        # botas (usam a região das pernas na camada 1)
        L = faces(0, 16, 4, 12, 4)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = L[nome]
            P.ret(x, y + 7, w, 5, (36, 26, 20), 0.08)
            for i in range(w):
                P.pt(x + i, y + 8, mul(c3, 0.7))
        P.ret(*L["baixo"], (25, 18, 14), 0.05)
    else:
        P.caixa(0, 16, 4, 12, 4, mul(c1, 1.15), 0.08, 0.1)
        L = faces(0, 16, 4, 12, 4)
        for nome in ("frente", "dir", "esq"):
            x, y, w, h = L[nome]
            P.ret(x, y + 4, w, 2, metal if pesada else c2, 0.08)  # joelheira
        P.caixa(16, 16, 8, 12, 4, mul(c1, 1.15), 0.08)
        B = faces(16, 16, 8, 12, 4)
        for nome in ("frente", "tras"):
            x, y, w, h = B[nome]
            for i in range(w):
                P.pt(x + i, y + 9, (50, 34, 22))
            P.pt(x + 3, y + 9, (210, 190, 120))
    return img


# ----------------------------------------------------------------------------
# Pós-processamento dark fantasy
# ----------------------------------------------------------------------------

def sombrio(img, forca=1.0, seed=1):
    """Dessatura, escurece, esfria as sombras e suja levemente a textura.
    Pixels muito brilhantes (olhos, runas) são preservados."""
    rng = random.Random(seed)
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if max(r, g, b) > 225 and (max(r, g, b) - min(r, g, b)) > 60:
                continue  # brilho mágico
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            s *= 1 - 0.25 * forca
            l *= 1 - 0.14 * forca
            if rng.random() < 0.05 * forca:
                l *= 0.78
            r2, g2, b2 = colorsys.hls_to_rgb(h, l, s)
            sombra = (1 - l) * 0.06 * forca
            px[x, y] = (int(max(0, min(255, (r2 - sombra * 0.5) * 255))),
                        int(max(0, min(255, (g2 - sombra * 0.2) * 255))),
                        int(max(0, min(255, (b2 + sombra) * 255))), a)
    return img


# ----------------------------------------------------------------------------
# Magas da Academia (manto longo, cabelo comprido, tiara e olhos humanos)
# ----------------------------------------------------------------------------

def skin_maga(cores, seed, cabelo, olho=(120, 80, 190), arquimaga=False):
    c1, c2, c3 = (hex_rgb(c) for c in cores)
    rng = random.Random(seed)
    pele = hex_rgb(PELES[seed % len(PELES)])
    cab = hex_rgb(cabelo)
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    P = Pintor(img, seed)
    ouro = (214, 178, 90)
    # cabeça
    P.caixa(0, 0, 8, 8, 8, pele, 0.04, 0.0)
    F = faces(0, 0, 8, 8, 8)
    fx, fy = F["frente"][:2]
    P.ret(*F["topo"], cab, 0.1)
    P.ret(*F["tras"], cab, 0.1)
    for lado in ("dir", "esq"):
        x, y, w, h = F[lado]
        P.ret(x, y, w, 8, cab, 0.1)
    P.ret(fx, fy, 8, 2, cab, 0.1)
    for j in range(2, 8):
        P.pt(fx, fy + j, mul(cab, 0.95))
        P.pt(fx + 7, fy + j, mul(cab, 0.95))
    for x in range(1, 7):  # tiara
        P.pt(fx + x, fy + 1, ouro if x not in (3, 4) else c3)
    for x in (1, 2, 5, 6):
        P.pt(fx + x, fy + 2, mul(cab, 0.6))
    for x0 in (1, 5):
        P.pt(fx + x0, fy + 3, (240, 236, 228))
        P.pt(fx + x0 + 1, fy + 3, olho)
    P.pt(fx + 3, fy + 4, mul(pele, 0.85))
    P.pt(fx + 4, fy + 4, mul(pele, 0.85))
    for x in (3, 4):
        P.pt(fx + x, fy + 6, (150, 60, 70))
    # cabelo comprido na camada externa (cai sobre os ombros)
    H = faces(32, 0, 8, 8, 8)
    for nome in ("tras", "dir", "esq"):
        x, y, w, h = H[nome]
        P.ret(x, y, w, h, cab, 0.12)
    if arquimaga:
        x, y, w, h = H["topo"]
        P.ret(x, y, w, h, mul(c1, 1.1), 0.08)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = H[nome]
            P.ret(x, y, w, 2, mul(c1, 1.1), 0.08)
            for i in range(w):
                P.pt(x + i, y + 2, ouro)
    # corpo: vestido com bordado dourado e estrelas
    P.caixa(16, 16, 8, 12, 4, c2, 0.08, 0.12)
    B = faces(16, 16, 8, 12, 4)
    bx, by = B["frente"][:2]
    for j in range(12):
        P.pt(bx + 3, by + j, ouro)
        P.pt(bx + 4, by + j, mul(ouro, 0.85))
    for i in range(8):
        P.pt(bx + i, by, ouro)
        P.pt(bx + i, by + 7, mul(c1, 0.8))
    for _ in range(10):
        nome = rng.choice(["frente", "tras", "dir", "esq"])
        x, y, w, h = B[nome]
        P.pt(x + rng.randrange(w), y + rng.randrange(h), mul(c3, 1.2))
    # cabelo descendo pelas costas (camada externa do corpo)
    J = faces(16, 32, 8, 12, 4)
    x, y, w, h = J["tras"]
    P.ret(x, y, w, 7, cab, 0.12)
    # braços: mangas largas
    for (u, v) in ((40, 16), (32, 48)):
        P.caixa(u, v, 4, 12, 4, c2, 0.08, 0.1)
        A = faces(u, v, 4, 12, 4)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = A[nome]
            P.ret(x, y + 8, w, 3, mul(c1, 1.1), 0.08)
            for i in range(w):
                P.pt(x + i, y + 8, ouro)
            P.ret(x, y + 11, w, 1, pele, 0.04)
        P.ret(*A["baixo"], pele, 0.04)
    # pernas: saia longa do manto
    for (u, v) in ((0, 16), (16, 48)):
        P.caixa(u, v, 4, 12, 4, mul(c1, 1.05), 0.08, 0.1)
        L = faces(u, v, 4, 12, 4)
        for nome in ("frente", "tras", "dir", "esq"):
            x, y, w, h = L[nome]
            for i in range(w):
                P.pt(x + i, y + 11, ouro)
        P.ret(*L["baixo"], (30, 22, 30), 0.05)
    return img


# ----------------------------------------------------------------------------
# Nobreza e guardas das nações (sobreposições na camada externa da skin)
# ----------------------------------------------------------------------------

def coroar(img, gema, ouro=(222, 184, 80), seed=1):
    """Coroa de ouro na camada externa da cabeça."""
    P = Pintor(img, seed)
    H = faces(32, 0, 8, 8, 8)
    for nome in ("frente", "tras", "dir", "esq"):
        x, y, w, h = H[nome]
        for i in range(w):
            P.pt(x + i, y + 1, mul(ouro, 0.9 + 0.1 * (i % 2)))
            if i % 2 == 0:
                P.pt(x + i, y, ouro)
        if nome == "frente":
            P.pt(x + w // 2 - 1, y + 1, gema)
            P.pt(x + w // 2, y + 1, gema)
    return img


def manto(img, cor, arminho=True, seed=2):
    """Manto real caindo pelas costas e ombros (camada externa do corpo e braços)."""
    P = Pintor(img, seed)
    c = hex_rgb(cor) if isinstance(cor, str) else cor
    J = faces(16, 32, 8, 12, 4)
    for nome in ("tras", "dir", "esq"):
        x, y, w, h = J[nome]
        P.ret(x, y, w, h, c, 0.08, 0.15)
    x, y, w, h = J["topo"]
    P.ret(x, y, w, h, (236, 232, 224) if arminho else c, 0.05)
    if arminho:
        for nome in ("tras",):
            x, y, w, h = J[nome]
            for i in range(w):
                P.pt(x + i, y, (236, 232, 224))
                if i % 3 == 1:
                    P.pt(x + i, y + 1, (20, 20, 24))
    return img


def elmo(img, cor=(150, 156, 166), pluma=None, seed=3):
    """Elmo simples de guarda na camada externa da cabeça (rosto livre)."""
    P = Pintor(img, seed)
    H = faces(32, 0, 8, 8, 8)
    P.ret(*H["topo"], cor, 0.06)
    for nome in ("tras", "dir", "esq"):
        x, y, w, h = H[nome]
        P.ret(x, y, w, 6, cor, 0.06, 0.1)
    x, y, w, h = H["frente"]
    P.ret(x, y, w, 2, cor, 0.06)
    P.pt(x + 3, y + 2, mul(cor, 0.8))
    P.pt(x + 4, y + 2, mul(cor, 0.8))
    if pluma:
        x, y, w, h = H["topo"]
        for j in range(h):
            P.pt(x + 3, y + j, pluma)
            P.pt(x + 4, y + j, mul(pluma, 0.85))
    return img


def tabardo(img, cor, detalhe, seed=4):
    """Tabardo com as cores da nação sobre o peito (camada externa do corpo)."""
    P = Pintor(img, seed)
    c = hex_rgb(cor) if isinstance(cor, str) else cor
    d = hex_rgb(detalhe) if isinstance(detalhe, str) else detalhe
    J = faces(16, 32, 8, 12, 4)
    for nome in ("frente", "tras"):
        x, y, w, h = J[nome]
        P.ret(x + 1, y, w - 2, 10, c, 0.06, 0.1)
        for j in range(3, 7):
            P.pt(x + 3, y + j, d)
            P.pt(x + 4, y + j, d)
        for i in range(2, 6):
            P.pt(x + i, y + 4, d)
    return img
