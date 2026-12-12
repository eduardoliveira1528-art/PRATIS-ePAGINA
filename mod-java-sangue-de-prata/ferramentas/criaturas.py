"""Traz as criaturas originais do add-on Bedrock para o mod Java (GeckoLib).

- copia modelos (.geo.json) e texturas;
- funde as animações que o Bedrock soma (vivo + anda + golpe + ...) em estados
  únicos, porque o GeckoLib sobrescreve em vez de somar;
- troca as variáveis Molang do Bedrock por variáveis próprias que o mod alimenta;
- gera loot tables, spawns (biome modifiers), traduções, ovos e o enum Especie.java.
"""
import json, os, re, shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(AQUI, "..")
ADDON = os.path.join(MOD, "..", "addon-sangue-de-prata")
RP, BP = os.path.join(ADDON, "SangueDePrata_RP"), os.path.join(ADDON, "SangueDePrata_BP")
A = os.path.join(MOD, "src", "main", "resources", "assets", "sangueprata")
D = os.path.join(MOD, "src", "main", "resources", "data", "sangueprata")
JAVA = os.path.join(MOD, "src", "main", "java", "com", "sangueprata", "criaturas", "Especie.java")

# id: (habilidade, tipo de movimento, morto-vivo, materiais [(item, chance, min, max)], spawn [(tags, peso, min, max)])
O = "#minecraft:is_overworld"
CRIATURAS = {
    "carnical": ("NENHUMA", "CHAO", True, [("po_de_cripta", .6, 1, 2), ("osso_runico", .25, 1, 1)], [(["#minecraft:is_forest", "#forge:is_plains"], 30, 2, 4)]),
    "afogador": ("AFOGAR", "ANFIBIO", True, [("po_de_cripta", .5, 1, 2), ("glandula_venenosa", .2, 1, 1)], [(["#minecraft:is_river", "#forge:is_swamp", "#minecraft:is_beach"], 40, 1, 3)]),
    "devorador_tumulos": ("VENENO", "CHAO", True, [("po_de_cripta", .8, 1, 3), ("cinza_negra", .15, 1, 1)], [(["#forge:is_spooky", "#forge:is_swamp", "#minecraft:is_taiga"], 15, 1, 1)]),
    "espectro": ("MEDO", "VOO", True, [("essencia_arcana", .5, 1, 1), ("membrana_noturna", .3, 1, 1)], [(["#minecraft:is_taiga", "#forge:is_spooky", "#forge:is_dead"], 18, 1, 2)]),
    "dama_meio_dia": ("FOGO", "VOO", True, [("essencia_arcana", .6, 1, 2), ("brasa_eterna", .3, 1, 1)], [(["#forge:is_plains", "#minecraft:is_savanna"], 6, 1, 1)]),
    "banshee": ("MEDO", "VOO", True, [("essencia_arcana", .7, 1, 2), ("membrana_noturna", .4, 1, 1)], [(["#forge:is_swamp", "#forge:is_spooky"], 8, 1, 1)]),
    "lobisomem": ("SANGRAR", "CHAO", False, [("osso_runico", .6, 1, 2), ("membrana_noturna", .3, 1, 1)], [(["#minecraft:is_forest", "#minecraft:is_taiga"], 12, 1, 1)]),
    "harpia": ("NENHUMA", "VOO", False, [("membrana_noturna", .5, 1, 1), ("osso_runico", .2, 1, 1)], [(["#minecraft:is_mountain", "#forge:is_peak", "#minecraft:is_hill"], 30, 2, 4)]),
    "sereia": ("AFOGAR", "ANFIBIO", False, [("glandula_venenosa", .3, 1, 1), ("essencia_arcana", .25, 1, 1)], [(["#minecraft:is_beach", "#minecraft:is_ocean"], 15, 1, 2)]),
    "aranha_cripta": ("VENENO", "CHAO", False, [("glandula_venenosa", .7, 1, 2)], [(["#minecraft:is_jungle", "#forge:is_dense", "#forge:is_spooky"], 25, 1, 3)]),
    "escorpiao_gigante": ("VENENO", "CHAO", False, [("glandula_venenosa", .6, 1, 2), ("brasa_eterna", .1, 1, 1)], [(["#forge:is_desert", "#minecraft:is_badlands"], 30, 1, 2)]),
    "goblin_toca": ("NENHUMA", "CHAO", False, [("insignia_quebrada", .3, 1, 1), ("coroa", .5, 1, 3)], [(["#minecraft:is_hill", "#minecraft:is_forest", "#forge:is_plateau"], 35, 3, 5)]),
    "troll_pedra": ("ESMAGAR", "CHAO", False, [("osso_runico", .5, 1, 3), ("nucleo_instavel", .2, 1, 1)], [(["#minecraft:is_mountain", "#forge:is_slope"], 8, 1, 1)]),
    "ciclope": ("ESMAGAR", "CHAO", False, [("osso_runico", 1, 2, 4), ("insignia_quebrada", .4, 1, 2)], [(["#minecraft:is_mountain", "#forge:is_peak"], 3, 1, 1)]),
    "golem_runas": ("ESMAGAR", "CHAO", False, [("nucleo_instavel", .8, 1, 2), ("essencia_arcana", .4, 1, 1)], [(["#forge:is_magical", "#minecraft:is_nether"], 6, 1, 1)]),
    "elemental_fogo": ("FOGO", "CHAO", False, [("brasa_eterna", .8, 1, 2)], [(["#minecraft:is_nether"], 25, 1, 2)]),
    "elemental_gelo": ("GELO", "CHAO", False, [("nucleo_instavel", .5, 1, 1), ("essencia_arcana", .3, 1, 1)], [(["#forge:is_snowy", "#forge:is_cold"], 10, 1, 1)]),
    "morcego_vampiro": ("DRENO", "VOO", True, [("membrana_noturna", .6, 1, 1)], [(["#minecraft:is_forest", "#minecraft:is_taiga", "#forge:is_spooky"], 25, 2, 4), (["#minecraft:is_nether"], 10, 2, 3)]),
    "vampiro": ("DRENO", "CHAO", True, [("membrana_noturna", .6, 1, 2), ("essencia_arcana", .3, 1, 1)], [(["#forge:is_spooky", "#minecraft:is_taiga"], 6, 1, 1)]),
    "lobo_sombrio": ("SANGRAR", "CHAO", False, [("osso_runico", .4, 1, 1)], [(["#minecraft:is_taiga", "#forge:is_snowy", "#minecraft:is_forest"], 35, 2, 4)]),
    "cavaleiro_gelido": ("GELO", "CHAO", True, [("cinza_negra", .4, 1, 2), ("insignia_quebrada", .5, 1, 1)], [(["#forge:is_snowy"], 6, 1, 1), (["#minecraft:is_nether"], 4, 1, 1)]),
    "basilisco": ("PETRIFICAR", "CHAO", False, [("escama_de_dragao", .25, 1, 1), ("glandula_venenosa", .8, 1, 3)], [(["#forge:is_swamp", "#minecraft:is_jungle"], 4, 1, 1)]),
    "grifo": ("SANGRAR", "VOO", False, [("membrana_noturna", .6, 1, 2), ("osso_runico", .5, 1, 2)], [(["#minecraft:is_mountain", "#forge:is_plateau"], 5, 1, 1)]),
    "serpe": ("VENENO", "VOO", False, [("escama_de_dragao", .35, 1, 1), ("glandula_venenosa", .6, 1, 2)], [(["#minecraft:is_jungle", "#minecraft:is_badlands", "#forge:is_swamp"], 4, 1, 1), (["#minecraft:is_nether"], 3, 1, 1)]),
    # chefes: não nascem sozinhos (entram nas masmorras e por ovo)
    "guardiao_bosque": ("ESMAGAR", "CHAO", False, [("nucleo_instavel", 1, 3, 5), ("essencia_arcana", 1, 3, 5), ("coroa", 1, 40, 60)], []),
    "rainha_cripta": ("VENENO", "CHAO", False, [("glandula_venenosa", 1, 6, 10), ("cinza_negra", 1, 2, 4), ("coroa", 1, 40, 60)], []),
    "vampiro_ancestral": ("DRENO", "CHAO", True, [("membrana_noturna", 1, 5, 8), ("essencia_arcana", 1, 3, 5), ("coroa", 1, 50, 70)], []),
    "renegado": ("SANGRAR", "CHAO", False, [("insignia_quebrada", 1, 4, 6), ("osso_runico", 1, 3, 5), ("coroa", 1, 40, 60)], []),
    "rei_espectro": ("MEDO", "CHAO", True, [("essencia_arcana", 1, 6, 9), ("cinza_negra", 1, 3, 5), ("coroa", 1, 60, 80)], []),
    "dragao_anciao": ("FOGO", "VOO", False, [("escama_de_dragao", 1, 6, 10), ("brasa_eterna", 1, 4, 8), ("coroa", 1, 100, 150)], []),
}

VARS = {  # Bedrock -> variáveis do mod
    "q.modified_distance_moved": "query.sp_dist", "q.modified_move_speed": "query.sp_vel",
    "q.target_x_rotation": "query.sp_olhar_x", "q.target_y_rotation": "query.sp_olhar_y",
    "q.life_time": "query.sp_tempo", "v.attack_time": "query.sp_ataque",
}

def troca_vars(v):
    if isinstance(v, (int, float)):
        return v
    for a, b in VARS.items():
        v = v.replace(a, b)
    if re.search(r"\b(q|v|query|variable)\.(?!sp_)", v):
        raise ValueError("variável Molang desconhecida: " + v)
    return v

def junta(canal, a, b):
    if a is None:
        return b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a * b if canal == "scale" else a + b
    return f"({a}) * ({b})" if canal == "scale" else f"({a}) + ({b})"

def funde(anims):
    ossos = {}
    for an in anims:
        for osso, canais in an.get("bones", {}).items():
            o = ossos.setdefault(osso, {})
            for canal, val in canais.items():
                if not isinstance(val, list):
                    val = [val] * 3
                atual = o.get(canal, [None] * 3)
                o[canal] = [junta(canal, atual[i], troca_vars(val[i])) for i in range(3)]
    return {"loop": True, "animation_length": 1.0, "bones": ossos}

def lang_addon(arq):
    m = {}
    for linha in open(arq, encoding="utf-8"):
        if "=" in linha and not linha.startswith("#"):
            k, v = linha.rstrip("\n").split("=", 1)
            m[k] = v.split("\t")[0].strip()
    return m

def salvar(caminho, dado):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dado, f, ensure_ascii=False, indent=1)

def main():
    todas = {}
    for f in os.listdir(os.path.join(RP, "animations")):
        todas.update(json.load(open(os.path.join(RP, "animations", f)))["animations"])
    pt, en = lang_addon(os.path.join(RP, "texts", "pt_BR.lang")), lang_addon(os.path.join(RP, "texts", "en_US.lang"))
    lang = {"pt_br": json.load(open(os.path.join(A, "lang", "pt_br.json"), encoding="utf-8")),
            "en_us": json.load(open(os.path.join(A, "lang", "en_us.json"), encoding="utf-8"))}
    linhas_java = []
    for cid, (hab, mov, morto, drops, spawns) in CRIATURAS.items():
        cli = json.load(open(os.path.join(RP, "entity", cid + ".entity.json")))["minecraft:client_entity"]["description"]
        ent = json.load(open(os.path.join(BP, "entities", cid + ".json")))["minecraft:entity"]
        c = ent["components"]
        g = lambda k, d=None: c.get("minecraft:" + k, d)
        chefe = "sp_chefe" in g("type_family", {}).get("family", [])
        # modelo e textura
        shutil.copy(os.path.join(RP, "models", "entity", cid + ".geo.json"), _p(A, "geo", "entity", cid + ".geo.json"))
        shutil.copy(os.path.join(RP, cli["textures"]["default"] + ".png"), _p(A, "textures", "entity", cid + ".png"))
        # animações fundidas por estado
        an = {k: todas[v] for k, v in cli["animations"].items() if not v.startswith("controller")}
        ataque = an.get("golpe") or an.get("morde")
        base = [an["vivo"], ataque] + ([an["asas"]] if "asas" in an else [])
        estados = {"chao": base + [an["anda"]] + ([an["recolhe"]] if "recolhe" in an else [])}
        if "voo" in an:
            estados["ar"] = base + [an["voo"]]
        for poder in ("sopro", "rugido", "conjura"):
            if poder in an:
                for e in list(estados):
                    if "_" not in e:
                        estados[e + "_" + poder] = estados[e] + [an[poder]]
        saida = {"format_version": "1.8.0", "animations": {f"animation.sangueprata.{cid}.{e}": funde(l) for e, l in estados.items()}}
        salvar(_p(A, "animations", "entity", cid + ".animation.json"), saida)
        # loot
        pools = [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": f"sangueprata:{it}",
                  "functions": [{"function": "minecraft:set_count", "count": {"min": a, "max": b}},
                                {"function": "minecraft:looting_enchant", "count": {"min": 0, "max": 1}}]}],
                  "conditions": ([{"condition": "minecraft:killed_by_player"}] +
                                 ([{"condition": "minecraft:random_chance_with_looting", "chance": ch, "looting_multiplier": 0.05}] if ch < 1 else []))}
                 for it, ch, a, b in drops]
        salvar(_p(D, "loot_tables", "entities", cid + ".json"), {"type": "minecraft:entity", "pools": pools})
        # spawns
        for i, (tags, peso, a, b) in enumerate(spawns):
            for tag in tags:  # um arquivo por tag: o holder set não aceita lista de tags
                nome = tag.split(":")[1]
                salvar(_p(D, "forge", "biome_modifier", f"spawn_{cid}_{nome}.json"), {
                    "type": "forge:add_spawns", "biomes": tag,
                    "spawners": {"type": f"sangueprata:{cid}", "weight": max(1, peso // len(tags) + 2), "minCount": a, "maxCount": b}})
        # traduções e ovo
        for lg, src in (("pt_br", pt), ("en_us", en)):
            nome = src.get(f"entity.sp:{cid}.name", cid.replace("_", " ").title())
            lang[lg][f"entity.sangueprata.{cid}"] = nome
            lang[lg][f"item.sangueprata.ovo_{cid}"] = ("Ovo de " if lg == "pt_br" else "") + nome + ("" if lg == "pt_br" else " Spawn Egg")
        salvar(_p(A, "models", "item", f"ovo_{cid}.json"), {"parent": "minecraft:item/template_spawn_egg"})
        cb = g("collision_box", {"width": .6, "height": 1.8})
        cor = cli.get("spawn_egg", {})
        hexa = lambda s: "0x" + s.lstrip("#").upper()
        linhas_java.append(
            f'    {cid.upper()}("{cid}", {g("health")["value"]}, {g("attack", {"damage": 3})["damage"]}, {g("movement")["value"]}f, '
            f'{cb["width"]}f, {cb["height"]}f, {g("scale", {"value": 1})["value"]}f, Movimento.{mov}, Habilidade.{hab}, '
            f'{str(morto).lower()}, {str(chefe).lower()}, {str("voo" in an).lower()}, '
            f'"{"".join(p[0] for p in ("sopro", "rugido", "conjura") if p in an)}", '
            f'{hexa(cor.get("base_color", "#444444"))}, {hexa(cor.get("overlay_color", "#ffffff"))})')
    for lg in lang:
        salvar(os.path.join(A, "lang", lg + ".json"), lang[lg])
    os.makedirs(os.path.dirname(JAVA), exist_ok=True)
    with open(JAVA, "w", encoding="utf-8") as f:
        f.write(MODELO_JAVA.replace("$LINHAS", ",\n".join(linhas_java) + ";"))
    print(len(CRIATURAS), "criaturas")

def _p(*partes):
    c = os.path.join(*partes)
    os.makedirs(os.path.dirname(c), exist_ok=True)
    return c

MODELO_JAVA = '''package com.sangueprata.criaturas;

/** Gerado por ferramentas/criaturas.py a partir do add-on Bedrock. Não edite à mão. */
public enum Especie {
$LINHAS

    public enum Movimento { CHAO, VOO, ANFIBIO }
    public enum Habilidade { NENHUMA, VENENO, FOGO, GELO, DRENO, MEDO, ESMAGAR, SANGRAR, AFOGAR, PETRIFICAR }

    public final String id;
    public final double vida, dano;
    public final float velocidade, largura, altura, escala;
    public final Movimento movimento;
    public final Habilidade habilidade;
    public final boolean mortoVivo, chefe, temVoo;
    /** letras dos poderes animados: s = sopro, r = rugido, c = conjura */
    public final String poderes;
    public final int corOvo, corPinta;

    Especie(String id, double vida, double dano, float velocidade, float largura, float altura, float escala, Movimento movimento,
            Habilidade habilidade, boolean mortoVivo, boolean chefe, boolean temVoo, String poderes, int corOvo, int corPinta) {
        this.id = id; this.vida = vida; this.dano = dano; this.velocidade = velocidade; this.largura = largura; this.altura = altura;
        this.escala = escala; this.movimento = movimento; this.habilidade = habilidade; this.mortoVivo = mortoVivo; this.chefe = chefe;
        this.temVoo = temVoo; this.poderes = poderes; this.corOvo = corOvo; this.corPinta = corPinta;
    }
}
'''

if __name__ == "__main__":
    main()
