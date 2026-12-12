"""Gera texturas 16x16 originais, modelos, traduções e receitas do mod."""
import json, os, random
from PIL import Image

R = os.path.join(os.path.dirname(__file__), "..", "src", "main", "resources")
A = os.path.join(R, "assets", "sangueprata")
D = os.path.join(R, "data", "sangueprata")

MATERIAIS = {  # id: (pt, en, cor base, forma)
    "po_de_cripta": ("Pó de Cripta", "Crypt Dust", (120, 128, 96), "monte"),
    "osso_runico": ("Osso Rúnico", "Runic Bone", (226, 220, 196), "osso"),
    "glandula_venenosa": ("Glândula Venenosa", "Venom Gland", (96, 176, 64), "gota"),
    "nucleo_instavel": ("Núcleo Instável", "Unstable Core", (90, 220, 90), "gema"),
    "essencia_arcana": ("Essência Arcana", "Arcane Essence", (176, 96, 230), "frasco"),
    "fragmento_do_vazio": ("Fragmento do Vazio", "Void Shard", (40, 160, 140), "gema"),
    "brasa_eterna": ("Brasa Eterna", "Eternal Ember", (250, 150, 40), "gota"),
    "cinza_negra": ("Cinza Negra", "Black Ash", (60, 56, 64), "monte"),
    "insignia_quebrada": ("Insígnia Quebrada", "Broken Insignia", (200, 170, 80), "moeda"),
    "membrana_noturna": ("Membrana Noturna", "Night Membrane", (110, 120, 170), "folha"),
    "escama_de_dragao": ("Escama de Dragão", "Dragon Scale", (150, 60, 190), "escama"),
    "coracao_abissal": ("Coração Abissal", "Abyssal Heart", (40, 120, 200), "coracao"),
    "eco_profundo": ("Eco Profundo", "Deep Echo", (20, 90, 110), "gema"),
    "coroa": ("Coroa", "Crown Coin", (232, 197, 71), "moeda"),
}
ARMAS = {  # id: (pt, en, lâmina, cabo, receita, chaves)
    "lamina_cacadora": ("Lâmina Caçadora", "Hunter's Blade", (200, 210, 225), (70, 50, 40),
                        [" S ", "OSO", " B "], {"S": "minecraft:iron_ingot", "O": "sangueprata:osso_runico", "B": "minecraft:stick"}),
    "montante_do_juramento": ("Montante do Juramento", "Oathbound Greatsword", (230, 230, 240), (160, 120, 40),
                              ["DID", "DID", " B "], {"D": "minecraft:diamond", "I": "sangueprata:insignia_quebrada", "B": "minecraft:stick"}),
    "foice_do_campones": ("Foice do Camponês", "Peasant's Scythe", (170, 175, 180), (110, 80, 50),
                          ["FFP", " B ", "B  "], {"F": "minecraft:iron_ingot", "P": "sangueprata:po_de_cripta", "B": "minecraft:stick"}),
    "cajado_arcano": ("Cajado Arcano", "Arcane Staff", (190, 110, 240), (90, 60, 40),
                      [" EA", " BE", "B  "], {"E": "sangueprata:essencia_arcana", "A": "minecraft:amethyst_shard", "B": "minecraft:stick"}),
    "bastao_sereno": ("Bastão Sereno", "Serene Staff", (120, 200, 190), (140, 100, 60),
                      ["  M", " B ", "M  "], {"M": "sangueprata:membrana_noturna", "B": "minecraft:bamboo"}),
    "machado_brutal": ("Machado Brutal", "Brutal Axe", (90, 80, 90), (90, 50, 30),
                       ["NC ", "NB ", " B "], {"N": "minecraft:netherite_scrap", "C": "sangueprata:cinza_negra", "B": "minecraft:stick"}),
    "garra_draconica": ("Garra Dracônica", "Draconic Claw", (160, 70, 200), (60, 30, 70),
                        ["E E", "EBE", " Q "], {"E": "sangueprata:escama_de_dragao", "B": "sangueprata:brasa_eterna", "Q": "minecraft:blaze_rod"}),
}

def esc(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c) + (255,)

def textura_material(cor, forma, rnd):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); p = im.load()
    def pinta(x, y, f=1.0):
        if 0 <= x < 16 and 0 <= y < 16:
            p[x, y] = esc(cor, f * rnd.uniform(0.9, 1.1))
    if forma in ("gema", "escama"):
        for y in range(2, 14):
            w = 6 - abs(y - 8) if forma == "gema" else min(y - 1, 6)
            for x in range(8 - w, 8 + w): pinta(x, y, 1.25 if x < 8 and y < 8 else 0.8 if x > 8 else 1.0)
    elif forma in ("monte",):
        for y in range(6, 14):
            w = y - 5
            for x in range(8 - w, 8 + w): pinta(x, y, 1.2 if y < 9 else 0.85)
    elif forma == "gota":
        for y in range(2, 14):
            w = max(1, (y - 2) // 2) if y < 10 else 5 - (y - 10)
            for x in range(8 - w, 8 + w): pinta(x, y, 1.3 if x < 7 else 0.85)
    elif forma == "osso":
        for i in range(3, 13): pinta(i, 15 - i); pinta(i + 1, 15 - i, 0.85)
        for (x, y) in [(2, 12), (3, 13), (2, 13), (12, 2), (13, 3), (13, 2)]: pinta(x, y, 1.1)
        for k in (5, 8, 11): pinta(k, 16 - k, 0.5)
    elif forma == "moeda":
        for y in range(3, 13):
            for x in range(3, 13):
                d = (x - 7.5) ** 2 + (y - 7.5) ** 2
                if d < 26: pinta(x, y, 0.75 if d > 17 else 1.2 if x + y < 14 else 1.0)
    elif forma == "frasco":
        for y in range(7, 14):
            for x in range(4, 12): pinta(x, y, 1.2 if x < 7 else 0.9)
        for y in range(3, 7):
            for x in (7, 8): p[x, y] = (200, 220, 230, 255)
        p[7, 2] = p[8, 2] = (120, 80, 50, 255)
    elif forma == "folha":
        for y in range(3, 13):
            w = 6 - abs(y - 8)
            for x in range(8 - w, 8 + w): pinta(x, y, 0.7 if x == 8 else 1.1)
    elif forma == "coracao":
        for y in range(3, 14):
            for x in range(2, 14):
                cx = x - 7.5; cy = (y - 6.5)
                if (cx * cx + cy * cy - 20) ** 3 - cx * cx * cy ** 3 * 8 < 0: pinta(x, y, 1.2 if x < 7 and y < 7 else 0.95)
    # contorno escuro
    alfa = [[p[x, y][3] for y in range(16)] for x in range(16)]
    for x in range(16):
        for y in range(16):
            if alfa[x][y] == 0 and any(0 <= x + dx < 16 and 0 <= y + dy < 16 and alfa[x + dx][y + dy]
                                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                p[x, y] = esc(cor, 0.3)
    return im

def textura_arma(lam, cabo, nome, rnd):
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0)); p = im.load()
    def pt(x, y, c, f=1.0):
        if 0 <= x < 16 and 0 <= y < 16: p[x, y] = esc(c, f)
    for i in range(0, 5): pt(1 + i, 14 - i, cabo, 0.8 + 0.1 * (i % 2))
    if nome in ("cajado_arcano", "bastao_sereno"):
        for i in range(5, 13): pt(1 + i, 14 - i, cabo, 0.9 + 0.1 * (i % 2))
        for (x, y) in [(12, 1), (13, 1), (14, 2), (14, 3), (13, 3), (12, 2), (13, 2)]: pt(x, y, lam, 1.25 if y == 1 else 1.0)
        if nome == "bastao_sereno":
            for (x, y) in [(1, 14), (2, 14), (1, 13)]: pt(x, y, lam)
    elif nome == "foice_do_campones":
        for i in range(5, 12): pt(1 + i, 14 - i, cabo)
        for x in range(4, 13): pt(x, 2 + max(0, (8 - x) // 2), lam, 1.2 if x > 9 else 1.0)
        for x in range(4, 9): pt(x, 3 + (8 - x) // 2, lam, 0.7)
    elif nome == "machado_brutal":
        for i in range(5, 13): pt(1 + i, 14 - i, cabo)
        for y in range(1, 9):
            for x in range(6, 12 - abs(y - 4) // 2):
                if x < 11 - (y < 3) and x + y > 9: pt(x, y, lam, 1.3 if x == 6 or y == 1 else 1.0)
    elif nome == "garra_draconica":
        for k in range(3):
            for i in range(3, 13): pt(i + k * 1 - 1, 13 - i + k * 2 - 2, lam, 1.25 if i > 10 else 0.95)
        for x in (2, 3, 4): pt(x, 12, cabo)
    else:  # espadas
        largo = 2 if nome == "montante_do_juramento" else 1
        for i in range(5, 15):
            for w in range(largo):
                pt(1 + i + w, 14 - i, lam, 1.25 if w == 0 else 0.85)
                pt(1 + i, 15 - i + w, lam, 0.75)
        for d in range(-2, 3): pt(5 + d, 9 - d + 1, (200, 170, 80) if nome != "lamina_cacadora" else (60, 60, 70))
    return im

def salvar_json(caminho, dado):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dado, f, ensure_ascii=False, indent=2)

def main():
    rnd = random.Random(1528)
    pt = {"itemGroup.sangueprata": "Sangue de Prata", "key.categories.sangueprata": "Sangue de Prata",
          "key.sangueprata.poder_classe": "Poder da classe", "key.sangueprata.poder_raca": "Poder da raça",
          "key.sangueprata.ficha": "Ficha de origem"}
    en = {"itemGroup.sangueprata": "Silver Blood", "key.categories.sangueprata": "Silver Blood",
          "key.sangueprata.poder_classe": "Class power", "key.sangueprata.poder_raca": "Race power",
          "key.sangueprata.ficha": "Origin sheet"}
    os.makedirs(os.path.join(A, "textures", "item"), exist_ok=True)
    for i, (npt, nen, cor, forma) in MATERIAIS.items():
        textura_material(cor, forma, rnd).save(os.path.join(A, "textures", "item", i + ".png"))
        salvar_json(os.path.join(A, "models", "item", i + ".json"), {"parent": "item/generated", "textures": {"layer0": f"sangueprata:item/{i}"}})
        pt[f"item.sangueprata.{i}"] = npt; en[f"item.sangueprata.{i}"] = nen
    for i, (npt, nen, lam, cabo, padrao, chaves) in ARMAS.items():
        textura_arma(lam, cabo, i, rnd).save(os.path.join(A, "textures", "item", i + ".png"))
        salvar_json(os.path.join(A, "models", "item", i + ".json"), {"parent": "item/handheld", "textures": {"layer0": f"sangueprata:item/{i}"}})
        pt[f"item.sangueprata.{i}"] = npt; en[f"item.sangueprata.{i}"] = nen
        salvar_json(os.path.join(D, "recipes", i + ".json"), {
            "type": "minecraft:crafting_shaped", "category": "equipment", "pattern": padrao,
            "key": {k: {"item": v} for k, v in chaves.items()}, "result": {"item": f"sangueprata:{i}"}})
    salvar_json(os.path.join(A, "lang", "pt_br.json"), pt)
    salvar_json(os.path.join(A, "lang", "en_us.json"), en)

if __name__ == "__main__":
    main()
