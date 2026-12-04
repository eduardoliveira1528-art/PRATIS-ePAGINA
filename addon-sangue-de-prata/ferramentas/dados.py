# -*- coding: utf-8 -*-
"""Conteúdo do addon "Sangue de Prata — Caçadores de Monstros".

Tudo que é jogável (escolas, monstros, itens, receitas, contratos) é
definido aqui. O gerador (gerar.py) transforma estes dados nos pacotes
de comportamento/recursos e no arquivo de dados usado pelo script.
"""

NS = "sp"

# ---------------------------------------------------------------------------
# Escolas de caçadores (classes)
# ---------------------------------------------------------------------------
ESCOLAS = [
    {
        "id": "corvo", "nome": "Escola do Corvo", "titulo": "Mestres das Runas",
        "emblema": "minecraft:amethyst_shard", "emblema_nome": "Fragmento de Ametista",
        "cores": ("#23232e", "#4a4a63", "#9b7fd4"),
        "lema": "A sombra que fala com o vento.",
        "descricao": "Caçadores que trocaram parte da força bruta pelo domínio das runas. "
                     "Têm mais Vigor, recuperam Vigor mais rápido e suas runas causam 50% mais dano.",
        "passiva": "Vigor máximo 150 • Regeneração de Vigor +50% • Runas +50% de dano",
        "conjunto": "Conjunto completo: regeneração de Vigor dobrada.",
        "protecao": (2, 6, 5, 2),
    },
    {
        "id": "javali", "nome": "Escola do Javali", "titulo": "Guardiões de Ferro",
        "emblema": "minecraft:leather", "emblema_nome": "Couro",
        "cores": ("#5b3a22", "#8a5a33", "#c9a26b"),
        "lema": "Quem não recua não cai.",
        "descricao": "Os mais resistentes dos caçadores. Usam armaduras pesadas e suportam golpes "
                     "que derrubariam qualquer outro. Ganham vida extra e resistência permanentes.",
        "passiva": "+4 corações (Vida Extra) • Resistência I • Resistência a empurrões",
        "conjunto": "Conjunto completo: Resistência II.",
        "protecao": (3, 8, 6, 3),
    },
    {
        "id": "lince", "nome": "Escola do Lince", "titulo": "Duelistas Velozes",
        "emblema": "minecraft:rabbit_foot", "emblema_nome": "Pé de Coelho",
        "cores": ("#6b5a2a", "#b39445", "#f0d27a"),
        "lema": "Golpeie antes que o monstro pisque.",
        "descricao": "Espadachins rápidos e precisos. Movem-se mais depressa e têm chance de "
                     "acertar golpes críticos devastadores.",
        "passiva": "Velocidade I • Salto I • 25% de chance de golpe crítico (dano dobrado)",
        "conjunto": "Conjunto completo: chance de crítico sobe para 35%.",
        "protecao": (2, 5, 4, 2),
    },
    {
        "id": "escorpiao", "nome": "Escola do Escorpião", "titulo": "Lâminas Venenosas",
        "emblema": "minecraft:spider_eye", "emblema_nome": "Olho de Aranha",
        "cores": ("#1f3a24", "#3f6b3a", "#a6d65a"),
        "lema": "Uma gota basta.",
        "descricao": "Caçadores que banham as lâminas em toxinas. Envenenam o que tocam, "
                     "são imunes a veneno e suas bombas causam mais dano.",
        "passiva": "Golpes envenenam • Imunidade a veneno • Bombas +50% de dano",
        "conjunto": "Conjunto completo: veneno mais forte (nível II).",
        "protecao": (2, 6, 5, 2),
    },
    {
        "id": "coruja", "nome": "Escola da Coruja", "titulo": "Alquimistas da Noite",
        "emblema": "minecraft:feather", "emblema_nome": "Pena",
        "cores": ("#3a3440", "#6e6477", "#e0c46a"),
        "lema": "Quem conhece o veneno conhece a cura.",
        "descricao": "Mestres da alquimia. Seus elixires duram o dobro, suportam muito mais "
                     "toxicidade e enxergam no escuro como as corujas.",
        "passiva": "Elixires duram 2x • Toxicidade máxima 150 • Visão Noturna permanente",
        "conjunto": "Conjunto completo: toxicidade se dissipa duas vezes mais rápido.",
        "protecao": (2, 6, 5, 2),
    },
    {
        "id": "cervo", "nome": "Escola do Cervo", "titulo": "Rastreadores",
        "emblema": "minecraft:bone", "emblema_nome": "Osso",
        "cores": ("#2e4a3a", "#56785e", "#d9c9a0"),
        "lema": "Toda trilha termina em um monstro.",
        "descricao": "Rastreadores incansáveis. Causam mais dano a monstros e seus medalhões "
                     "sentem criaturas a uma distância muito maior.",
        "passiva": "+30% de dano contra monstros • Medalhão com alcance dobrado (32 blocos)",
        "conjunto": "Conjunto completo: bônus contra monstros sobe para +50%.",
        "protecao": (2, 6, 5, 2),
    },
]

# ---------------------------------------------------------------------------
# Categorias do bestiário
# ---------------------------------------------------------------------------
CATEGORIAS = {
    "necrofago":   {"nome": "Necrófagos",   "parte": "presa_necrofago",  "parte_nome": "Presa de Necrófago",
                    "bomba": "bomba_fogo", "runa": "brasa",
                    "desc": "Comedores de carniça que surgem onde há mortos sem sepultura."},
    "espectro":    {"nome": "Espectros",    "parte": "essencia_espectral", "parte_nome": "Essência Espectral",
                    "bomba": "bomba_prata", "runa": "grilhao",
                    "desc": "Almas presas a este mundo. Lâminas comuns mal os tocam: use prata."},
    "amaldicoado": {"nome": "Amaldiçoados", "parte": "pelo_amaldicoado", "parte_nome": "Pelo Amaldiçoado",
                    "bomba": "bomba_prata", "runa": "brasa",
                    "desc": "Pessoas transformadas em feras por uma maldição antiga."},
    "hibrido":     {"nome": "Híbridos",     "parte": "pena_hibrida", "parte_nome": "Pena de Híbrido",
                    "bomba": "bomba_estilhaco", "runa": "vento",
                    "desc": "Criaturas que misturam formas de animais diferentes. Muitas voam."},
    "draconico":   {"nome": "Dracônicos",   "parte": "escama_draconica", "parte_nome": "Escama Dracônica",
                    "bomba": "bomba_gelo", "runa": "vento",
                    "desc": "Parentes dos dragões: escamas duras, veneno e fogo."},
    "insetoide":   {"nome": "Insetoides",   "parte": "quitina", "parte_nome": "Quitina",
                    "bomba": "bomba_fogo", "runa": "brasa",
                    "desc": "Aracnídeos e escorpiões gigantes que caçam no escuro."},
    "ogroide":     {"nome": "Ogroides",     "parte": "couro_ogroide", "parte_nome": "Couro de Ogroide",
                    "bomba": "bomba_estilhaco", "runa": "encanto",
                    "desc": "Brutos humanoides: goblins, trolls e ciclopes."},
    "elemental":   {"nome": "Elementais",   "parte": "nucleo_elemental", "parte_nome": "Núcleo Elemental",
                    "bomba": "bomba_estilhaco", "runa": "vento",
                    "desc": "Pedra, fogo e gelo animados por magia."},
    "vampirico":   {"nome": "Vampíricos",   "parte": "sangue_vampirico", "parte_nome": "Sangue Vampírico",
                    "bomba": "bomba_prata", "runa": "brasa",
                    "desc": "Bebedores de sangue que se curam a cada mordida."},
    "fera":        {"nome": "Feras Antigas", "parte": "garra_fera", "parte_nome": "Garra de Fera Antiga",
                    "bomba": "bomba_fogo", "runa": "encanto",
                    "desc": "Bestas antigas ligadas às florestas e ao inverno."},
}

RUNAS = [
    {"id": "vento",   "nome": "Runa do Vento",   "custo": 30, "desc": "Rajada em cone que empurra e fere os inimigos."},
    {"id": "brasa",   "nome": "Runa da Brasa",   "custo": 35, "desc": "Jato de fogo em cone que incendeia os inimigos."},
    {"id": "egide",   "nome": "Runa da Égide",   "custo": 40, "desc": "Escudo mágico: absorção e resistência."},
    {"id": "grilhao", "nome": "Runa do Grilhão", "custo": 40, "desc": "Círculo-armadilha que prende e enfraquece monstros."},
    {"id": "encanto", "nome": "Runa do Encanto", "custo": 30, "desc": "Confunde o alvo: lentidão, fraqueza e cegueira."},
]

# ---------------------------------------------------------------------------
# Monstros
#   rig: biped | quad | arach | specter
#   cores: pele, pele2, detalhe, olhos
# ---------------------------------------------------------------------------
NOITE = {"luz_max": 7}
DIA = {"luz_min": 11}

MONSTROS = [
    # ---------------- Necrófagos ----------------
    dict(id="carnical", nome="Carniçal", cat="necrofago", rig="quad",
         P=dict(leg_h=6, leg_w=3, body=(8, 7, 14), head=(7, 6, 7), snout=(5, 3, 3), tail=0, head_y=1),
         cores=("#8a8f7a", "#5d6152", "#c9bc9a", "#ffdd55"), padrao="podre",
         vida=20, dano=4, vel=0.30, caixa=(0.9, 0.9), som="zombie", florins=3,
         spawn=dict(biomas=["forest", "plains", "swamp", "taiga"], **NOITE, peso=40, grupo=(2, 4)),
         lore="Necrófago de bando que vasculha campos de batalha e cemitérios. Sozinho é covarde; "
              "em grupo, cerca a presa e ataca pelos flancos."),
    dict(id="afogador", nome="Afogador", cat="necrofago", rig="biped", anfibio=True,
         P=dict(leg_h=11, leg_w=3, body=(8, 11, 4), arm=(3, 13), head=(8, 8, 7), head_fwd=1, fins=True),
         cores=("#4f7d6a", "#2e4a3f", "#9fc7b0", "#e8f7a0"), padrao="escamas",
         vida=18, dano=4, vel=0.25, caixa=(0.6, 1.8), som="drowned", florins=3,
         spawn=dict(biomas=["swamp", "river", "mangrove_swamp"], luz_max=9, peso=50, grupo=(2, 3)),
         lore="Nasce dos afogados que ninguém velou. Vive em pântanos e margens de rios e "
              "arrasta viajantes descuidados para o fundo."),
    dict(id="devorador_tumulos", nome="Devorador de Túmulos", cat="necrofago", rig="biped",
         P=dict(leg_h=14, leg_w=3, body=(8, 12, 5), arm=(3, 16), head=(7, 8, 7), head_fwd=2, ears=True),
         cores=("#6b5d6e", "#403540", "#c9b8a3", "#ff6040"), padrao="podre",
         vida=40, dano=6, vel=0.27, caixa=(0.7, 2.4), som="witch", florins=8,
         spawn=dict(biomas=["swamp", "roofed"], **NOITE, peso=8, grupo=(1, 1)),
         lore="Necrófago velho e astuto que se alimenta de túmulos. Sua língua longa e "
              "suas garras imundas causam náusea em quem é ferido."),

    # ---------------- Espectros ----------------
    dict(id="espectro", nome="Espectro Noturno", cat="espectro", rig="specter", voa=True, queima_sol=True,
         P=dict(), cores=("#3c4a63", "#1d2433", "#8fb3ff", "#9fe0ff"), padrao="trapos", alfa=185,
         vida=24, dano=5, vel=0.28, caixa=(0.6, 2.0), som="vex", florins=5,
         spawn=dict(biomas=["plains", "forest", "taiga", "swamp", "savanna"], **NOITE, peso=15, grupo=(1, 2)),
         lore="Alma atormentada que vaga à noite. Atravessa o campo como névoa e se desfaz "
              "sob a luz do sol."),
    dict(id="dama_meio_dia", nome="Dama do Meio-Dia", cat="espectro", rig="specter", voa=True,
         P=dict(foice=True), cores=("#e8dcc0", "#a89f80", "#fff6c8", "#ff3020"), padrao="trapos", alfa=200,
         vida=30, dano=6, vel=0.30, caixa=(0.6, 2.0), som="vex", florins=8,
         spawn=dict(biomas=["plains", "savanna"], **DIA, peso=6, grupo=(1, 1)),
         lore="Espectro de uma noiva morta no calor do campo. Aparece ao meio-dia nos campos "
              "abertos e cega quem a encara."),
    dict(id="banshee", nome="Banshee Lamentosa", cat="espectro", rig="specter", voa=True,
         P=dict(cabelo=True), cores=("#a6b5c4", "#5e6c7a", "#e0f0ff", "#c0ffff"), padrao="trapos", alfa=180,
         vida=26, dano=4, vel=0.27, caixa=(0.6, 2.0), som="ghast", florins=7, habilidade=True,
         spawn=dict(biomas=["taiga", "cold", "frozen"], **NOITE, peso=8, grupo=(1, 1)),
         lore="Seu lamento atravessa a neve e enfraquece quem o ouve. Mantenha distância ou "
              "prenda-a com a Runa do Grilhão."),

    # ---------------- Amaldiçoados ----------------
    dict(id="lobisomem", nome="Lobisomem", cat="amaldicoado", rig="biped", habilidade=True,
         P=dict(leg_h=14, leg_w=4, body=(10, 14, 6), arm=(4, 15), head=(8, 8, 8), head_fwd=1,
                snout=(4, 4, 4), ears=True, tail=6),
         cores=("#4a3d33", "#2b221c", "#d9cdbf", "#ffcc00"), padrao="pelo",
         vida=50, dano=8, vel=0.32, caixa=(0.8, 2.5), som="wolf", florins=15,
         spawn=dict(biomas=["taiga", "forest"], **NOITE, peso=5, grupo=(1, 1)),
         lore="Vítima de uma maldição que a transforma em fera nas noites de lua. Regenera as "
              "feridas rapidamente; fogo e prata interrompem a cura."),

    # ---------------- Híbridos ----------------
    dict(id="grifo", nome="Grifo", cat="hibrido", rig="quad", voa=True,
         P=dict(leg_h=9, leg_w=3, body=(10, 9, 18), head=(7, 8, 8), snout=(3, 3, 4), wings=(22, 14),
                tail=10, ears=True, head_y=3),
         cores=("#b08a52", "#f2ead8", "#e0a82e", "#ffef9a"), padrao="penas",
         vida=60, dano=9, vel=0.30, caixa=(1.4, 1.5), som="phantom", florins=20,
         spawn=dict(biomas=["mountains", "extreme_hills"], luz_min=0, peso=5, grupo=(1, 1)),
         lore="Meio ave de rapina, meio felino. Defende o território nas montanhas e mergulha "
              "do céu sobre qualquer intruso."),
    dict(id="harpia", nome="Harpia", cat="hibrido", rig="biped", voa=True,
         P=dict(leg_h=8, leg_w=2, body=(6, 8, 4), arm=(2, 8), head=(6, 6, 6), wings=(14, 10)),
         cores=("#6a5643", "#c7b299", "#3d2f22", "#ffe08a"), padrao="penas",
         vida=16, dano=3, vel=0.30, caixa=(0.6, 1.2), som="parrot", florins=3,
         spawn=dict(biomas=["mountains", "extreme_hills", "stone_beach", "beach"], luz_min=0, peso=15, grupo=(2, 4)),
         lore="Ave com rosto quase humano que vive em bandos nos penhascos. Rouba brilhos e "
              "ataca em revoada."),
    dict(id="sereia", nome="Sereia Sombria", cat="hibrido", rig="specter", voa=True,
         P=dict(cauda_peixe=True, wings=(14, 12), cabelo=True),
         cores=("#3f7f8c", "#1f4850", "#b6e8e0", "#fff36b"), padrao="escamas",
         vida=20, dano=4, vel=0.29, caixa=(0.6, 1.8), som="drowned", florins=5,
         spawn=dict(biomas=["beach", "ocean"], luz_min=0, peso=10, grupo=(1, 3)),
         lore="Canta sobre as ondas para atrair marinheiros. De perto revela dentes de tubarão "
              "e asas membranosas."),

    # ---------------- Dracônicos ----------------
    dict(id="serpe", nome="Serpe Venenosa", cat="draconico", rig="quad", voa=True,
         P=dict(leg_h=8, leg_w=3, body=(8, 8, 16), neck=6, head=(6, 6, 8), snout=(4, 3, 4), horns=True,
                wings=(24, 14), tail=16, head_y=3),
         cores=("#5f6f2e", "#3a4519", "#c9b44a", "#ff5a1f"), padrao="escamas",
         vida=70, dano=10, vel=0.30, caixa=(1.4, 1.4), som="phantom", florins=25,
         spawn=dict(biomas=["jungle", "mesa", "savanna"], luz_min=0, peso=4, grupo=(1, 1)),
         lore="Pequeno parente dos dragões com a cauda carregada de veneno. Caça em voo "
              "rasante sobre selvas e planaltos."),
    dict(id="basilisco", nome="Basilisco", cat="draconico", rig="quad",
         P=dict(leg_h=5, leg_w=3, body=(9, 7, 20), neck=4, head=(7, 6, 8), snout=(5, 3, 4), horns=True,
                tail=18, head_y=1),
         cores=("#6e7a3a", "#3e4721", "#d4c24e", "#ff2a2a"), padrao="escamas",
         vida=55, dano=8, vel=0.25, caixa=(1.2, 1.0), som="hoglin", florins=20,
         spawn=dict(biomas=["desert", "mesa", "jungle"], luz_min=0, peso=6, grupo=(1, 1)),
         lore="Réptil dos desertos cujo veneno paralisa. Diz-se que seu olhar transforma em "
              "pedra — na prática, sua mordida deixa a vítima lenta e envenenada."),

    # ---------------- Insetoides ----------------
    dict(id="aranha_cripta", nome="Aranha da Cripta", cat="insetoide", rig="arach", escala_paredes=True,
         P=dict(thorax=(8, 5, 8), abdomen=(10, 8, 10), head=(6, 5, 5), leg_len=8, leg_h=5),
         cores=("#3b2f3f", "#1e1621", "#9c6bb0", "#ff2020"), padrao="quitina",
         vida=22, dano=4, vel=0.30, caixa=(1.3, 0.9), som="spider", florins=4,
         spawn=dict(biomas=["overworld"], subterraneo=True, **NOITE, peso=30, grupo=(1, 2)),
         lore="Aracnídeo das cavernas e criptas. Sua teia pegajosa deixa as presas lentas "
              "enquanto o veneno faz o resto."),
    dict(id="escorpiao_gigante", nome="Escorpião Gigante", cat="insetoide", rig="arach",
         P=dict(thorax=(8, 4, 10), abdomen=(8, 5, 10), head=(6, 4, 4), leg_len=7, leg_h=4,
                cauda=True, pincas=True),
         cores=("#b9864a", "#7a5530", "#3a2414", "#ff4400"), padrao="quitina",
         vida=30, dano=5, vel=0.28, caixa=(1.3, 0.9), som="spider", florins=6,
         spawn=dict(biomas=["desert", "mesa"], luz_min=0, peso=12, grupo=(1, 2)),
         lore="Caçador das areias. O ferrão injeta um veneno forte; ataque pelas laterais e "
              "fique longe da cauda."),

    # ---------------- Ogroides ----------------
    dict(id="goblin_toca", nome="Goblin das Tocas", cat="ogroide", rig="biped",
         P=dict(leg_h=6, leg_w=3, body=(6, 7, 4), arm=(3, 8), head=(8, 7, 7), ears=True, snout=(2, 2, 2)),
         cores=("#7d8a4b", "#4f5a2c", "#c8b27a", "#ffd000"), padrao="pele",
         vida=10, dano=3, vel=0.33, caixa=(0.6, 1.1), som="vindicator", florins=2,
         spawn=dict(biomas=["forest", "plains", "birch"], luz_max=9, peso=30, grupo=(3, 5)),
         lore="Pequenos, rápidos e sempre em bando. Cavam tocas sob as raízes e atacam quem "
              "passa perto do ninho."),
    dict(id="troll_pedra", nome="Troll de Pedra", cat="ogroide", rig="biped", habilidade=True,
         P=dict(leg_h=14, leg_w=6, body=(16, 16, 10), arm=(6, 22), head=(10, 9, 9), head_fwd=3, snout=(4, 4, 3)),
         cores=("#7d7f86", "#4b4d52", "#a8b062", "#ffb000"), padrao="pedra",
         vida=80, dano=12, vel=0.24, caixa=(1.4, 3.0), som="ravager", florins=25, kb=0.8,
         spawn=dict(biomas=["mountains", "river", "extreme_hills"], luz_min=0, peso=5, grupo=(1, 1)),
         lore="Gigante de pele pétrea que guarda pontes e passagens. Lento, mas cada golpe "
              "esmaga o chão ao redor."),
    dict(id="ciclope", nome="Ciclope", cat="ogroide", rig="biped", habilidade=True,
         P=dict(leg_h=20, leg_w=7, body=(18, 20, 10), arm=(7, 24), head=(12, 12, 11), one_eye=True),
         cores=("#b58b6a", "#7a5a44", "#e8d8c0", "#ffe23a"), padrao="pele",
         vida=120, dano=15, vel=0.22, caixa=(1.6, 4.0), som="ravager", florins=40, kb=1.0,
         spawn=dict(biomas=["cold", "frozen", "mountains"], luz_min=0, peso=2, grupo=(1, 1)),
         lore="Gigante de um olho só que vive nas terras geladas. Seu pisão lança tudo ao "
              "redor para o ar."),

    # ---------------- Elementais ----------------
    dict(id="golem_runas", nome="Golem de Runas", cat="elemental", rig="biped", habilidade=True,
         P=dict(leg_h=12, leg_w=7, body=(16, 14, 10), arm=(6, 20), head=(8, 8, 8)),
         cores=("#6a6d74", "#3d3f45", "#4fe3ff", "#4fe3ff"), padrao="runas",
         vida=100, dano=12, vel=0.20, caixa=(1.4, 2.7), som="irongolem", florins=30, kb=1.0,
         bomba="bomba_estilhaco", runa="vento",
         spawn=dict(biomas=["mountains", "extreme_hills"], subterraneo=True, luz_max=7, peso=3, grupo=(1, 1)),
         lore="Constructo de pedra animado por runas esquecidas. Guarda ruínas antigas e "
              "golpeia o chão com força sísmica."),
    dict(id="elemental_fogo", nome="Elemental de Fogo", cat="elemental", rig="biped", fogo=True, atira=True,
         P=dict(leg_h=11, leg_w=4, body=(8, 12, 5), arm=(4, 12), head=(8, 8, 8)),
         cores=("#ff7a1a", "#b23b0a", "#ffe066", "#ffffff"), padrao="fogo",
         vida=40, dano=6, vel=0.26, caixa=(0.7, 2.0), som="blaze", florins=12,
         bomba="bomba_gelo", runa="vento",
         spawn=dict(biomas=["nether"], luz_min=0, peso=12, grupo=(1, 2), nether=True),
         lore="Chama viva do Nether. Lança bolas de fogo à distância. Bombas de gelo o "
              "apagam com facilidade."),
    dict(id="elemental_gelo", nome="Elemental de Gelo", cat="elemental", rig="biped",
         P=dict(leg_h=13, leg_w=5, body=(12, 14, 8), arm=(5, 18), head=(8, 8, 8)),
         cores=("#a8dcf0", "#5c9ac0", "#ffffff", "#2050ff"), padrao="gelo",
         vida=70, dano=9, vel=0.22, caixa=(1.1, 2.5), som="irongolem", florins=20,
         bomba="bomba_fogo", runa="brasa",
         spawn=dict(biomas=["frozen", "cold"], luz_min=0, peso=5, grupo=(1, 1)),
         lore="Gelo eterno com vontade própria. Seus golpes congelam e deixam o caçador lento. "
              "Fogo é seu ponto fraco."),

    # ---------------- Vampíricos ----------------
    dict(id="morcego_vampiro", nome="Morcego Vampiro", cat="vampirico", rig="quad", voa=True,
         P=dict(leg_h=2, leg_w=1, body=(6, 5, 7), head=(5, 5, 5), ears=True, wings=(14, 8), tail=0, head_y=2),
         cores=("#3a2630", "#1f1218", "#8c2a3a", "#ff2030"), padrao="pelo",
         vida=14, dano=3, vel=0.30, caixa=(0.7, 0.7), som="bat", florins=3,
         spawn=dict(biomas=["forest", "swamp", "roofed", "taiga"], **NOITE, peso=15, grupo=(2, 3)),
         lore="Vampiro inferior em forma de morcego gigante. Cada mordida rouba vida e "
              "fortalece a criatura."),
    dict(id="vampiro", nome="Vampiro Noturno", cat="vampirico", rig="biped", habilidade=True,
         P=dict(leg_h=13, leg_w=3, body=(8, 12, 4), arm=(3, 14), head=(7, 8, 7), ears=True, capa=True),
         cores=("#d8d0d4", "#2a1520", "#8c0f1f", "#ff1a1a"), padrao="nobre",
         vida=40, dano=7, vel=0.30, caixa=(0.6, 2.1), som="evoker", florins=15,
         spawn=dict(biomas=["roofed", "swamp", "taiga"], **NOITE, peso=4, grupo=(1, 1)),
         lore="Vampiro superior de aparência quase humana. Some na névoa e reaparece às "
              "costas da vítima, bebendo o sangue a cada golpe."),

    # ---------------- Feras antigas ----------------
    dict(id="lobo_sombrio", nome="Lobo Sombrio", cat="fera", rig="quad",
         P=dict(leg_h=7, leg_w=3, body=(7, 7, 14), head=(7, 7, 6), snout=(3, 3, 4), ears=True, tail=8, head_y=2),
         cores=("#3a3d48", "#1f2128", "#cfd6e6", "#7fd4ff"), padrao="pelo",
         vida=18, dano=4, vel=0.34, caixa=(0.8, 0.9), som="wolf", florins=3,
         spawn=dict(biomas=["taiga", "cold", "forest"], **NOITE, peso=20, grupo=(3, 4)),
         lore="Lobo de olhos gélidos que serve às antigas forças da floresta. Caça em "
              "matilha e cerca a presa."),

    # ---------------- Chefes ----------------
    dict(id="guardiao_bosque", nome="Guardião do Bosque", cat="fera", rig="biped", chefe=True, habilidade=True,
         P=dict(leg_h=20, leg_w=4, body=(10, 18, 6), arm=(3, 22), head=(8, 10, 8), galhos=True),
         cores=("#5a4630", "#33261a", "#6e9a3c", "#b6ff4d"), padrao="madeira",
         vida=300, dano=10, vel=0.26, caixa=(1.0, 3.6), som="ravager", florins=150, kb=1.0,
         ritual="ritual_guardiao", trofeu="trofeu_guardiao",
         lore="Espírito ancestral da floresta, vestido de casca e musgo. Convoca lobos sombrios "
              "e prende os intrusos com raízes. Fogo e a Runa do Encanto são suas fraquezas."),
    dict(id="vampiro_ancestral", nome="Vampiro Ancestral", cat="vampirico", rig="biped", chefe=True, habilidade=True,
         P=dict(leg_h=16, leg_w=4, body=(10, 16, 5), arm=(4, 17), head=(8, 9, 8), ears=True, wings=(24, 18), capa=True),
         cores=("#b9a9b2", "#1a0f16", "#a01025", "#ff0000"), padrao="nobre",
         vida=350, dano=12, vel=0.30, caixa=(0.9, 2.8), som="evoker", florins=200, kb=0.8,
         ritual="ritual_vampiro", trofeu="trofeu_vampiro",
         lore="O mais antigo dos vampiros, senhor de uma cripta esquecida. Teleporta-se, "
              "convoca morcegos e rouba vida a cada golpe."),
    dict(id="dragao_anciao", nome="Dragão Ancião", cat="draconico", rig="quad", chefe=True, habilidade=True, voa=True,
         fogo=True,
         P=dict(leg_h=12, leg_w=6, body=(18, 16, 32), neck=10, head=(12, 10, 14), snout=(8, 6, 8), horns=True,
                wings=(40, 26), tail=30, head_y=6),
         cores=("#7a1f1f", "#3d0e0e", "#e0b040", "#ffd000"), padrao="escamas",
         vida=500, dano=16, vel=0.30, caixa=(3.0, 2.6), som="enderdragon", florins=300, kb=1.0,
         ritual="ritual_dragao", trofeu="trofeu_dragao",
         lore="Dragão de escamas rubras que dorme há séculos sob as montanhas. Cospe fogo, "
              "lança bolas de fogo e derruba os caçadores com o vento das asas."),
    dict(id="rainha_cripta", nome="Rainha da Cripta", cat="insetoide", rig="arach", chefe=True, habilidade=True,
         escala_paredes=True,
         P=dict(thorax=(14, 8, 14), abdomen=(20, 14, 20), head=(10, 8, 8), leg_len=14, leg_h=9, coroa=True),
         cores=("#2b1f33", "#140c1a", "#c04cff", "#ff00ff"), padrao="quitina",
         vida=280, dano=11, vel=0.28, caixa=(2.6, 1.6), som="spider", florins=180, kb=1.0,
         ritual="ritual_rainha", trofeu="trofeu_rainha",
         lore="Mãe de todas as aranhas das criptas. Cospe teias que imobilizam e convoca suas "
              "crias para defendê-la."),
]

# Efeitos especiais quando o MONSTRO acerta alguém (aplicados pelo script)
AO_ACERTAR = {
    "devorador_tumulos": [["nausea", 160, 0]],
    "dama_meio_dia": [["blindness", 60, 0]],
    "serpe": [["poison", 120, 1]],
    "basilisco": [["poison", 100, 0], ["slowness", 80, 1]],
    "aranha_cripta": [["slowness", 60, 1]],
    "escorpiao_gigante": [["poison", 120, 1]],
    "elemental_gelo": [["slowness", 100, 2]],
    "lobisomem": [["hunger", 100, 1]],
    "rainha_cripta": [["poison", 100, 1]],
    "guardiao_bosque": [["slowness", 40, 1]],
    "afogador": [["mining_fatigue", 100, 0]],
}
ROUBO_VIDA = {"morcego_vampiro": 0.5, "vampiro": 0.6, "vampiro_ancestral": 0.5}

# ---------------------------------------------------------------------------
# Itens
# ---------------------------------------------------------------------------
ELIXIRES = [
    dict(id="elixir_seiva", nome="Elixir da Seiva", cor="#d64545", tox=20,
         efeitos=[["regeneration", 600, 1]], desc="Regeneração II por 30s.",
         receita=["minecraft:glistering_melon_slice", "minecraft:sweet_berries"]),
    dict(id="elixir_olho_coruja", nome="Elixir Olho de Coruja", cor="#e0c46a", tox=10,
         efeitos=[["night_vision", 3600, 0]], desc="Visão Noturna por 3 min.",
         receita=["minecraft:glow_berries", "minecraft:feather"]),
    dict(id="elixir_furia", nome="Elixir da Fúria", cor="#ff7b00", tox=25,
         efeitos=[["strength", 800, 1]], desc="Força II por 40s.",
         receita=["minecraft:blaze_powder", "sp:pelo_amaldicoado"]),
    dict(id="elixir_pele_pedra", nome="Elixir Pele de Pedra", cor="#8f8f8f", tox=25,
         efeitos=[["resistance", 800, 1]], desc="Resistência II por 40s.",
         receita=["sp:couro_ogroide", "minecraft:iron_ingot"]),
    dict(id="elixir_vento", nome="Elixir do Vento Leste", cor="#8fe3ff", tox=15,
         efeitos=[["speed", 1200, 1], ["jump_boost", 1200, 1]], desc="Velocidade II e Salto II por 60s.",
         receita=["minecraft:sugar", "sp:pena_hibrida"]),
    dict(id="elixir_carvalho", nome="Elixir do Carvalho", cor="#5fa83a", tox=30,
         efeitos=[["health_boost", 2400, 1], ["instant_health", 1, 1]], desc="Vida Extra II por 2 min e cura instantânea.",
         receita=["minecraft:golden_apple", "sp:garra_fera"]),
    dict(id="elixir_sombra", nome="Elixir da Sombra", cor="#4b3b6b", tox=20,
         efeitos=[["invisibility", 1200, 0]], desc="Invisibilidade por 60s.",
         receita=["sp:essencia_espectral", "minecraft:fermented_spider_eye"]),
    dict(id="elixir_sangue", nome="Elixir Sede de Sangue", cor="#8c0f1f", tox=30,
         efeitos=[], especial="sede", desc="Por 45s, cada golpe recupera 25% do dano causado.",
         receita=["sp:sangue_vampirico", "minecraft:redstone"]),
    dict(id="elixir_mare", nome="Elixir da Maré", cor="#2f6fd6", tox=10,
         efeitos=[["water_breathing", 3600, 0], ["conduit_power", 3600, 0]], desc="Respiração e visão aquática por 3 min.",
         receita=["minecraft:pufferfish", "minecraft:kelp"]),
    dict(id="elixir_salamandra", nome="Elixir da Salamandra", cor="#ff4a1a", tox=20,
         efeitos=[["fire_resistance", 2400, 0]], desc="Resistência ao Fogo por 2 min.",
         receita=["sp:nucleo_elemental", "minecraft:magma_cream"]),
    dict(id="antidoto", nome="Antídoto do Caçador", cor="#e8f0d0", tox=0,
         efeitos=[], especial="antidoto", desc="Remove venenos e efeitos negativos e reduz a toxicidade em 50.",
         receita=["minecraft:honeycomb", "minecraft:sweet_berries"]),
    dict(id="elixir_mutacao", nome="Elixir da Mutação", cor="#7a2fd6", tox=0,
         efeitos=[], especial="mutacao", desc="Desfaz a mutação da sua escola, permitindo escolher outra.",
         receita=["sp:mutageno", "sp:mutageno", "minecraft:nether_wart", "minecraft:ghast_tear"]),
]

BOMBAS = [
    dict(id="bomba_prata", nome="Bomba de Poeira de Prata", cor="#d8dde6",
         desc="Fere monstros e devasta espectros, vampiros e amaldiçoados.",
         receita=["minecraft:gunpowder", "sp:lingote_prata"], qtd=2),
    dict(id="bomba_fogo", nome="Bomba Incendiária", cor="#ff5a1a",
         desc="Explode em chamas que incendeiam tudo ao redor.",
         receita=["minecraft:gunpowder", "minecraft:blaze_powder"], qtd=2),
    dict(id="bomba_gelo", nome="Bomba de Geada", cor="#8fd8ff",
         desc="Congela e deixa os inimigos muito lentos.",
         receita=["minecraft:gunpowder", "minecraft:snowball", "minecraft:ice"], qtd=2),
    dict(id="bomba_estilhaco", nome="Bomba de Estilhaços", cor="#5a5a5a",
         desc="Explosão de estilhaços que não destrói blocos.",
         receita=["minecraft:gunpowder", "minecraft:gunpowder", "minecraft:flint", "minecraft:iron_nugget"], qtd=2),
]

TROFEUS = {
    "trofeu_guardiao": dict(nome="Troféu: Coroa do Guardião", cor="#6e9a3c", desc="Na mão secundária: Regeneração I."),
    "trofeu_vampiro": dict(nome="Troféu: Presas do Ancestral", cor="#a01025", desc="Na mão secundária: Visão Noturna e roubo de vida de 10%."),
    "trofeu_dragao": dict(nome="Troféu: Chifre do Dragão", cor="#e0b040", desc="Na mão secundária: Resistência ao Fogo e Força I."),
    "trofeu_rainha": dict(nome="Troféu: Coroa da Rainha", cor="#c04cff", desc="Na mão secundária: imunidade a veneno e lentidão."),
}

RITUAIS = {
    "ritual_guardiao": dict(nome="Totem do Bosque Antigo", chefe="guardiao_bosque", cor="#6e9a3c",
                            receita=["sp:garra_fera", "sp:garra_fera", "minecraft:moss_block", "minecraft:bone", "minecraft:oak_sapling"]),
    "ritual_vampiro": dict(nome="Cálice de Sangue Ancestral", chefe="vampiro_ancestral", cor="#a01025",
                           receita=["sp:sangue_vampirico", "sp:sangue_vampirico", "sp:sangue_vampirico", "minecraft:gold_ingot", "minecraft:redstone_block"]),
    "ritual_dragao": dict(nome="Ovo de Brasas", chefe="dragao_anciao", cor="#e0b040",
                          receita=["sp:escama_draconica", "sp:escama_draconica", "sp:escama_draconica", "minecraft:blaze_rod", "minecraft:diamond"]),
    "ritual_rainha": dict(nome="Casulo da Rainha", chefe="rainha_cripta", cor="#c04cff",
                          receita=["sp:quitina", "sp:quitina", "sp:quitina", "minecraft:cobweb", "minecraft:spider_eye"]),
}

# Loja do Diário: (item, quantidade, preço em florins)
LOJA = [
    ("sp:lingote_prata", 2, 12),
    ("sp:elixir_seiva", 1, 10),
    ("sp:elixir_olho_coruja", 1, 6),
    ("sp:elixir_furia", 1, 18),
    ("sp:elixir_pele_pedra", 1, 18),
    ("sp:elixir_vento", 1, 12),
    ("sp:antidoto", 1, 8),
    ("sp:bomba_prata", 2, 14),
    ("sp:bomba_fogo", 2, 12),
    ("sp:bomba_gelo", 2, 12),
    ("sp:bomba_estilhaco", 2, 10),
    ("sp:mutageno", 1, 120),
]
