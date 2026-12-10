"""Ilustrações do Livro do Caçador e do Bestiário.

O Bedrock não deixa um formulário de script mostrar imagens grandes. Por isso o pacote de
recursos acrescenta à tela de formulários (ui/server_form.json, via "modifications") um painel
com uma imagem para cada ilustração. Cada imagem só aparece quando o título do formulário
termina com o seu código invisível (sequência de códigos de cor §), que o script acrescenta
com ilus(titulo, chave).

As imagens são montadas aqui com arte original do próprio addon: as criaturas renderizadas
(ferramentas/arte/criaturas) sobre a paisagem da sua região, as fortalezas, o mapa, a torre e
cenas desenhadas à mão (círculo de runas, bancada de alquimia).
"""

import json
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

import biomas

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ARTE = os.path.join(AQUI, "arte", "criaturas")
PREV = os.path.join(RAIZ, "previews")

W, H = 384, 192          # tamanho de cada ilustração (2:1)
MARCA = "§i§l§u"         # início do código invisível no título

# fundos que não são regiões de Ermeria
FUNDOS_EXTRA = {
    "caverna": dict(id="caverna", ceu="#1C1E24", nevoa="#2A2C34", nevoa_dist=(-10, 60), agua="#20384A",
                    grama="#4A4C52", folhagem="#3A3C42", amb=["poeira"]),
    "nether": dict(id="nether", ceu="#3A0E0A", nevoa="#6A1E12", nevoa_dist=(-10, 80), agua="#E0602A",
                   grama="#5A1A14", folhagem="#7A2A1A", amb=["poeira"]),
    "mar": dict(id="mar", ceu="#7EAEDC", nevoa="#A8C8DC", nevoa_dist=(-40, 300), agua="#2A6EA6",
                grama="#C8B77E", folhagem="#7A9A5A", amb=[]),
    "gelo_eterno": dict(id="gelo_eterno", ceu="#5A6A8A", nevoa="#A8B8D0", nevoa_dist=(-20, 120), agua="#3A5A8A",
                        grama="#D8E3EC", folhagem="#8AA0B8", amb=["neve"]),
}

# onde cada criatura aparece na ilustração
FUNDO_MONSTRO = {
    "aranha_cripta": "caverna", "golem_runas": "caverna", "rainha_cripta": "caverna",
    "elemental_fogo": "nether", "sereia": "mar", "cavaleiro_gelido": "gelo_eterno", "rei_espectro": "gelo_eterno",
    "guardiao_bosque": "mata_antiga", "vampiro_ancestral": "floresta_sombria", "dragao_anciao": "charneca_uivante",
    "renegado": "terras_rubras",
}

ESCOLAS = ["lobo", "gato", "grifo", "urso", "vibora", "manticora", "garca", "lince"]


# ---------------------------------------------------------------------------
# utilidades de desenho
# ---------------------------------------------------------------------------

def _ajustar(img, w=W, h=H):
    """Recorta no centro para a proporção 2:1 e redimensiona."""
    iw, ih = img.size
    alvo = w / h
    if iw / ih > alvo:
        nw = int(ih * alvo)
        x0 = (iw - nw) // 2
        img = img.crop((x0, 0, x0 + nw, ih))
    else:
        nh = int(iw / alvo)
        y0 = (ih - nh) // 2
        img = img.crop((0, y0, iw, y0 + nh))
    return img.resize((w, h), Image.LANCZOS)


def _recorte(caminho, caixa):
    """Abre uma imagem e recorta uma região dada em frações (x0, y0, x1, y1)."""
    im = Image.open(caminho).convert("RGB")
    x0, y0, x1, y1 = caixa
    return im.crop((int(im.width * x0), int(im.height * y0), int(im.width * x1), int(im.height * y1)))


def moldura(img):
    """Vinheta, borda escura e filete dourado, como gravura de livro."""
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    vin = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(vin)
    for k in range(24):
        a = int(150 * (1 - k / 24) ** 2)
        dv.rectangle([k, k, W - 1 - k, H - 1 - k], outline=a)
    escuro = Image.new("RGB", (W, H), (18, 14, 10))
    img = Image.composite(escuro, img, vin)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W - 1, H - 1], outline=(40, 28, 18), width=4)
    d.rectangle([5, 5, W - 6, H - 6], outline=(196, 160, 82), width=1)
    for cx, cy in ((5, 5), (W - 6, 5), (5, H - 6), (W - 6, H - 6)):
        d.rectangle([cx - 2, cy - 2, cx + 2, cy + 2], fill=(214, 178, 96))
    return img


def _fundo_regiao(chave, seed):
    if chave in FUNDOS_EXTRA:
        b = FUNDOS_EXTRA[chave]
    else:
        b = next(x for x in biomas.BIOMAS if x["id"] == chave)
    return biomas.cena(b, W, H, seed=seed)


def _regiao_monstro(mid):
    if mid in FUNDO_MONSTRO:
        return FUNDO_MONSTRO[mid]
    for r, ms in biomas.MONSTROS_REGIAO.items():
        if mid in ms:
            return r
    return "caverna"


def criatura(mid, silhueta=False):
    fundo = _fundo_regiao(_regiao_monstro(mid), mid)
    if silhueta:
        fundo = Image.blend(fundo, Image.new("RGB", (W, H), (30, 26, 22)), 0.55)
    bicho = Image.open(os.path.join(ARTE, f"{mid}.png")).convert("RGBA")
    # cabe em ~80% da altura (ou 70% da largura, para os compridos)
    esc = min(H * 0.82 / bicho.height, W * 0.7 / bicho.width)
    bicho = bicho.resize((max(1, int(bicho.width * esc)), max(1, int(bicho.height * esc))), Image.LANCZOS)
    x = (W - bicho.width) // 2 + 30
    y = H - bicho.height - 14
    # sombra no chão
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    ds.ellipse([x + bicho.width * 0.12, H - 22, x + bicho.width * 0.88, H - 8], fill=(0, 0, 0, 110))
    sombra = sombra.filter(ImageFilter.GaussianBlur(4))
    base = fundo.convert("RGBA")
    base.alpha_composite(sombra)
    if silhueta:
        a = bicho.split()[3]
        preto = Image.new("RGBA", bicho.size, (12, 10, 14, 255))
        preto.putalpha(a)
        bicho = preto
        # pergunta no meio
        base.alpha_composite(bicho, (x, y))
        d = ImageDraw.Draw(base)
        try:
            from PIL import ImageFont
            f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 54)
        except OSError:
            f = None
        d.text((x + bicho.width / 2, y + bicho.height / 2), "?", fill=(214, 178, 96), font=f, anchor="mm")
    else:
        base.alpha_composite(bicho, (x, y))
    return moldura(base)


def circulo_runas():
    rnd = random.Random(5)
    img = Image.new("RGB", (W, H), (16, 18, 28))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(18 + 20 * t), int(20 + 14 * t), int(34 + 10 * t)))
    brilho = Image.new("RGB", (W, H), (0, 0, 0))
    db = ImageDraw.Draw(brilho)
    cx, cy = W / 2, H / 2 + 6
    for r, w in ((78, 3), (66, 2), (40, 2)):
        db.ellipse([cx - r, cy - r * 0.55, cx + r, cy + r * 0.55], outline=(90, 220, 255), width=w)
    for k in range(5):
        a = k / 5 * 2 * math.pi - math.pi / 2
        b = (k + 2) / 5 * 2 * math.pi - math.pi / 2
        db.line([(cx + math.cos(a) * 66, cy + math.sin(a) * 66 * 0.55),
                 (cx + math.cos(b) * 66, cy + math.sin(b) * 66 * 0.55)], fill=(150, 240, 255), width=2)
    for k in range(10):
        a = k / 10 * 2 * math.pi
        x, y = cx + math.cos(a) * 72, cy + math.sin(a) * 72 * 0.55
        db.line([(x - 3, y - 4), (x + 3, y + 4)], fill=(200, 250, 255), width=1)
        db.line([(x + 3, y - 4), (x - 1, y)], fill=(200, 250, 255), width=1)
    for _ in range(40):
        x, y = rnd.uniform(cx - 90, cx + 90), rnd.uniform(10, H - 10)
        db.point((x, y), fill=(160, 240, 255))
    soma = Image.eval(brilho.filter(ImageFilter.GaussianBlur(6)), lambda v: min(255, v * 2))
    img = Image.composite(soma, img, soma.convert("L"))
    img.paste(brilho, (0, 0), brilho.convert("L").point(lambda v: 255 if v > 60 else 0))
    return moldura(img)


def bancada_alquimia():
    rnd = random.Random(9)
    img = Image.new("RGB", (W, H), (30, 22, 16))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(46 - 20 * t), int(34 - 16 * t), int(24 - 12 * t)))
    # prateleira e mesa
    d.rectangle([0, 52, W, 58], fill=(72, 50, 32))
    d.rectangle([0, H - 46, W, H], fill=(84, 58, 36))
    d.line([(0, H - 46), (W, H - 46)], fill=(120, 86, 52), width=2)
    luz = Image.new("RGB", (W, H), (0, 0, 0))
    dl = ImageDraw.Draw(luz)
    cores = [(90, 230, 120), (230, 90, 70), (110, 140, 255), (240, 200, 80), (200, 110, 240), (90, 220, 220)]
    # frascos na prateleira
    for i in range(9):
        x = 20 + i * 40 + rnd.randint(-4, 4)
        c = cores[i % len(cores)]
        h = rnd.randint(18, 30)
        d.rectangle([x, 52 - h, x + 12, 52], fill=tuple(int(v * 0.55) for v in c))
        d.rectangle([x + 3, 52 - h - 6, x + 9, 52 - h], fill=(150, 130, 110))
    # frascos grandes na mesa, brilhando
    for i, x in enumerate((70, 150, 250, 310)):
        c = cores[(i * 2 + 1) % len(cores)]
        r = 20 if i % 2 == 0 else 15
        yb = H - 46
        d.ellipse([x - r, yb - 2 * r, x + r, yb], fill=tuple(int(v * 0.8) for v in c))
        d.rectangle([x - 5, yb - 2 * r - 16, x + 5, yb - 2 * r + 2], fill=tuple(int(v * 0.7) for v in c))
        d.ellipse([x - r + 5, yb - 2 * r + 5, x - r + 11, yb - 2 * r + 12], fill=(255, 255, 255))
        dl.ellipse([x - r * 2.2, yb - r * 3.2, x + r * 2.2, yb + r * 0.8], fill=c)
        for _ in range(6):
            bx, by = x + rnd.uniform(-6, 6), yb - 2 * r - rnd.uniform(18, 44)
            dl.ellipse([bx - 2, by - 2, bx + 2, by + 2], fill=c)
    # vela
    d.rectangle([200, H - 72, 210, H - 46], fill=(220, 210, 180))
    dl.ellipse([180, H - 110, 230, H - 60], fill=(255, 190, 90))
    d.polygon([(205, H - 86), (209, H - 76), (201, H - 76)], fill=(255, 230, 140))
    luz = luz.filter(ImageFilter.GaussianBlur(14))
    img = Image.blend(img, Image.composite(luz, img, luz.convert("L")), 0.55)
    return moldura(img)


def colagem(ids):
    """Várias criaturas juntas numa paisagem sombria (capa do capítulo de monstros)."""
    fundo = _fundo_regiao("floresta_sombria", "colagem").convert("RGBA")
    n = len(ids)
    for i, mid in enumerate(ids):
        b = Image.open(os.path.join(ARTE, f"{mid}.png")).convert("RGBA")
        esc = min(H * 0.7 / b.height, W / n * 1.15 / b.width)
        b = b.resize((int(b.width * esc), int(b.height * esc)), Image.LANCZOS)
        x = int((i + 0.5) * W / n - b.width / 2)
        fundo.alpha_composite(b, (max(0, min(W - b.width, x)), H - b.height - 12))
    return moldura(fundo)


# ---------------------------------------------------------------------------
# Catálogo
# ---------------------------------------------------------------------------

def catalogo(monstros):
    """Lista (chave, função que desenha)."""
    itens = []
    for m in monstros:
        mid = m["id"]
        if not os.path.exists(os.path.join(ARTE, f"{mid}.png")):
            continue
        itens.append((f"m_{mid}", lambda mid=mid: criatura(mid)))
        itens.append((f"s_{mid}", lambda mid=mid: criatura(mid, silhueta=True)))
    c = os.path.join(PREV, "construcoes")
    itens += [
        ("abertura", lambda: moldura(_ajustar(_recorte(os.path.join(PREV, "mapa", "mapa_ermeria.png"), (0.15, 0.2, 0.85, 0.8))))),
        ("mapa", lambda: moldura(_ajustar(_recorte(os.path.join(PREV, "mapa", "mapa_ermeria.png"), (0, 0, 1, 1))))),
        ("cap_passos", lambda: moldura(_ajustar(_recorte(os.path.join(PREV, "personagens", "personagens_3d.png"), (0, 0, 0.5, 0.5))))),
        ("cap_escolas", lambda: moldura(_ajustar(_recorte(os.path.join(c, "fortalezas_1.png"), (0, 0, 1, 1))))),
        ("cap_combate", lambda: moldura(_ajustar(_recorte(os.path.join(PREV, "armaduras", "espadas_3d.png"), (0, 0, 1, 1))))),
        ("cap_runas", circulo_runas),
        ("cap_alquimia", bancada_alquimia),
        ("cap_receitas", lambda: moldura(_ajustar(_recorte(os.path.join(PREV, "_itens.png"), (0, 0, 1, 0.5))))),
        ("cap_monstros", lambda: colagem(["lobisomem", "troll_pedra", "vampiro", "espectro", "carnical"])),
        ("cap_fortalezas", lambda: moldura(_ajustar(_recorte(os.path.join(c, "fortalezas_2.png"), (0, 0, 1, 1))))),
        ("cap_magia", lambda: moldura(_ajustar(_recorte(os.path.join(c, "academia.png"), (0, 0, 1, 1))))),
        ("terras", lambda: moldura(_ajustar(_recorte(os.path.join(PREV, "_biomas_cenas.png"), (0, 0, 1, 0.43))))),
    ]
    for e in ESCOLAS:
        p = os.path.join(c, f"fort_{e}.png")
        if os.path.exists(p):
            itens.append((f"e_{e}", lambda p=p: moldura(_ajustar(_recorte(p, (0, 0, 1, 1))))))
    return itens


def _codigo(n):
    return MARCA + "".join(f"§{c}" for c in f"{n:03d}")


def gerar(RP, BP, monstros):
    pasta = os.path.join(RP, "textures", "ui", "sp_ilus")
    os.makedirs(pasta, exist_ok=True)
    codigos = {}
    controles = []
    for n, (chave, desenhar) in enumerate(catalogo(monstros), start=1):
        img = desenhar()
        img.convert("RGB").quantize(colors=160, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG).save(
            os.path.join(pasta, f"{chave}.png"), optimize=True)
        cod = _codigo(n)
        codigos[chave] = cod
        controles.append({f"sp_ilus_{chave}": {
            "type": "image",
            "texture": f"textures/ui/sp_ilus/{chave}",
            "size": ["100%", 106],
            "bindings": [
                {"binding_name": "#title_text"},
                {"binding_type": "view",
                 "source_property_name": f"(not ((#title_text - '{cod}') = #title_text))",
                 "target_property_name": "#visible"},
            ],
        }})
    ui = {
        "namespace": "server_form",
        "long_form_scrolling_content": {
            "modifications": [{
                "array_name": "controls",
                "operation": "insert_front",
                "value": [{"sp_ilustracao@server_form.sp_ilustracao": {}}],
            }],
        },
        "sp_ilustracao": {
            "type": "stack_panel",
            "orientation": "vertical",
            "size": ["100%", "100%c"],
            "controls": controles + [{"sp_ilus_espaco": {"type": "panel", "size": ["100%", 3]}}],
        },
    }
    os.makedirs(os.path.join(RP, "ui"), exist_ok=True)
    with open(os.path.join(RP, "ui", "server_form.json"), "w", encoding="utf-8") as f:
        json.dump(ui, f, ensure_ascii=False, indent=2)
    js = ("// Gerado por ferramentas/ilustracoes.py: códigos invisíveis que mostram cada ilustração.\n"
          f"export const ILUS = {json.dumps(codigos, ensure_ascii=False, indent=1)};\n\n"
          "/** Acrescenta ao título o código da ilustração (se existir). */\n"
          "export function ilus(titulo, chave) {\n"
          "  const c = chave && ILUS[chave];\n"
          "  return c ? titulo + c : titulo;\n"
          "}\n")
    with open(os.path.join(BP, "scripts", "ilustracoes.js"), "w", encoding="utf-8") as f:
        f.write(js)
    return len(codigos)


def folha(RP, caminho, chaves):
    """Prévia: algumas ilustrações lado a lado."""
    ims = [Image.open(os.path.join(RP, "textures", "ui", "sp_ilus", f"{k}.png")).convert("RGB") for k in chaves]
    col = 3
    lin = (len(ims) + col - 1) // col
    out = Image.new("RGB", (col * (W + 8) + 8, lin * (H + 8) + 8), (24, 26, 34))
    for i, im in enumerate(ims):
        out.paste(im, (8 + (i % col) * (W + 8), 8 + (i // col) * (H + 8)))
    out.save(caminho)
