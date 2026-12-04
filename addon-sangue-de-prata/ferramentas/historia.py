"""
Mundo, nações, reinos além do véu e a campanha do modo história.

Tudo aqui é original. A estrutura da saga se inspira nos grandes temas das histórias de
caçadores de monstros (um cataclismo antigo que misturou mundos, um sangue raro capaz de abrir
portais, cavaleiros espectrais de um mundo moribundo, um império do sul que avança sobre os
reinos do norte, um círculo de magas com seus próprios planos, um assassino de reis), mas os
nomes, personagens, lugares e acontecimentos são próprios deste add-on.
"""

MUNDO = {
    "nome": "Ermeria",
    "titulo": "A Saga do Sangue de Prata",
    "resumo": (
        "Ermeria é um continente velho, remendado por um cataclismo. Há mil e quinhentos anos, na "
        "Noite das Três Luas, três luas se alinharam e o véu entre os mundos rasgou. Por aquelas "
        "fendas vieram os necrófagos, os espectros, os dragões e até os próprios humanos, que "
        "chegaram como náufragos de um mundo distante e acabaram ficando. Os Ilvanos, o povo das "
        "estrelas que já habitava estas terras, recuaram para as florestas e as ilhas. "
        "Para sobreviver aos monstros, as primeiras magas criaram os caçadores: crianças que "
        "passavam pela Prova das Mutações e saíam dela com olhos de gato, sangue de prata e o "
        "dever de caçar. Hoje as escolas estão quase vazias, os reis se desconfiam e o império do "
        "sul cobiça o norte. E nas noites frias, cavaleiros de gelo voltam a ser vistos no céu."
    ),
    "eras": [
        ("Antes das Luas", "Os Ilvanos vivem sozinhos em Ermeria e guardam o segredo dos portais."),
        ("A Noite das Três Luas", "O véu se rasga. Monstros e humanos chegam de outros mundos."),
        ("A Era das Torres", "As primeiras magas fundam a Academia da Lua Violeta e dominam a Corrente, a força que move a magia."),
        ("A Prova das Mutações", "Nascem as oito escolas de caçadores e suas fortalezas."),
        ("O Expurgo", "Turbas incendeiam fortalezas. Poucas escolas sobrevivem."),
        ("Os Quatro Tronos", "Valmora, Tharnvale, Brumária e Solcárdia dividem o continente."),
        ("Agora", "O Sangue da Aurora desperta numa menina, e a Hoste Gélida volta a cavalgar."),
    ],
    "conceitos": [
        ("A Corrente", "A força que corre por baixo do mundo e que as magas aprendem a puxar. Quem puxa demais se queima."),
        ("O Sangue da Aurora", "Herança rara dos Ilvanos. Quem o carrega pode abrir portais entre os mundos, e todos o querem."),
        ("A Grande Geada", "O frio que está matando o mundo da Hoste Gélida. Para fugir dele, seus cavaleiros caçam o Sangue da Aurora."),
        ("O Véu", "A fronteira entre Ermeria e os outros mundos. Desde a Noite das Três Luas ele está fino em alguns lugares."),
        ("Os Ilvanos", "O povo das estrelas, longevo e orgulhoso, que hoje vive escondido nas florestas e ilhas."),
    ],
}

# Cada nação ocupa um quarto do mundo, ao redor da sua capital.
NACOES = [
    dict(id="solcardia", nome="Império de Solcárdia", capital="Aurásia", governante="Imperatriz Seraphine Auren",
         titulo="Imperatriz", direcao="sul",
         cores=("#7a1a12", "#e8b830"), brasao="sol",
         lema="Um só sol sobre todas as terras.",
         desc=("O império do sul, rico em ouro, sal e legiões disciplinadas. A Imperatriz Seraphine "
               "acredita que uma profecia lhe promete o Sangue da Aurora, e por isso suas tropas "
               "avançam devagar sobre os reinos do norte."),
         persona=("Fria, paciente e brilhante. Fala pouco e nunca promete o que não pode cumprir. "
                  "Respeita os caçadores, mas os trata como ferramentas."),
         materiais=dict(muro=["minecraft:smooth_sandstone", "minecraft:sandstone"], torre=["minecraft:cut_sandstone", "minecraft:sandstone"],
                        telhado=["minecraft:red_terracotta", "minecraft:hardened_clay"], madeira=["minecraft:acacia_planks", "minecraft:planks"],
                        tronco=["minecraft:stripped_acacia_log", "minecraft:acacia_log", "minecraft:log2"], chao=["minecraft:smooth_sandstone", "minecraft:sandstone"],
                        la=["minecraft:red_wool", "minecraft:wool"], destaque=["minecraft:gold_block"]),
         falas=["O sol não pede licença para nascer, caçador.",
                "Minhas legiões trazem estradas, leis e pão. O norte chama isso de invasão.",
                "Uma profecia é só um mapa. Eu prefiro ter o mapa."]),
    dict(id="brumaria", nome="Principado de Brumária", capital="Porto Névoa", governante="Príncipe Orsolo Vane",
         titulo="Príncipe", direcao="oeste",
         cores=("#3a4a52", "#c8d0d8"), brasao="ancora",
         lema="A maré sempre volta.",
         desc=("Um principado de portos, pântanos e mercadores, onde todo segredo tem preço. "
               "O Príncipe Orsolo odeia magas e desconfia de todos. Elowen, a menina do Sangue da "
               "Aurora, é sua sobrinha desaparecida."),
         persona=("Desconfiado, irônico, cercado de espiões. Esconde uma culpa antiga pela morte da "
                  "irmã, mãe de Elowen."),
         materiais=dict(muro=["minecraft:cobblestone"], torre=["minecraft:stone_bricks", "minecraft:stonebrick"],
                        telhado=["minecraft:dark_oak_planks", "minecraft:planks"], madeira=["minecraft:spruce_planks", "minecraft:planks"],
                        tronco=["minecraft:dark_oak_log", "minecraft:log2", "minecraft:log"], chao=["minecraft:gravel"],
                        la=["minecraft:gray_wool", "minecraft:wool"], destaque=["minecraft:lantern"]),
         falas=["Em Porto Névoa até as gaivotas trabalham para alguém.",
                "Magas. Prometem milagres e entregam incêndios.",
                "Se encontrar a minha sobrinha, caçador, traga-a viva. Só isso importa."]),
    dict(id="valmora", nome="Reino de Valmora", capital="Castelgrís", governante="Rei Aldric III, o Grisalho",
         titulo="Rei", direcao="norte",
         cores=("#22355e", "#d8dce6"), brasao="torre",
         lema="Pedra que não cede.",
         desc=("O reino das montanhas frias e das minas de prata. É o mais velho aliado dos caçadores. "
               "O Rei Aldric é cansado e teimoso, mas honrado, e é o primeiro a perceber que a Hoste "
               "Gélida voltou."),
         persona="Velho soldado, voz grave, pouca paciência para cortesãos. Paga as dívidas em dia.",
         materiais=dict(muro=["minecraft:stone_bricks", "minecraft:stonebrick"], torre=["minecraft:deepslate_bricks", "minecraft:stone_bricks"],
                        telhado=["minecraft:deepslate_tiles", "minecraft:stone_bricks"], madeira=["minecraft:spruce_planks", "minecraft:planks"],
                        tronco=["minecraft:spruce_log", "minecraft:log"], chao=["minecraft:cobblestone"],
                        la=["minecraft:blue_wool", "minecraft:wool"], destaque=["minecraft:iron_block"]),
         falas=["Meu avô pagou caçadores com prata. Eu pago com prata e respeito.",
                "O inverno chegou cedo este ano. Cedo demais.",
                "Valmora não se curva. Nem ao sol do sul, nem ao gelo do céu."]),
    dict(id="tharnvale", nome="Reino de Tharnvale", capital="Rosaverde", governante="Rainha Maelis de Tharn",
         titulo="Rainha", direcao="leste",
         cores=("#2a5a2a", "#e0c060"), brasao="carvalho",
         lema="Raízes fundas, galhos altos.",
         desc=("Terra de bosques, pomares e arqueiros, vizinha das florestas onde os Ilvanos ainda vivem. "
               "A Rainha Maelis negocia com todos: com o império, com os Ilvanos e com o Círculo Violeta."),
         persona="Calorosa na superfície, calculista por dentro. Lembra o nome de todos que conhece.",
         materiais=dict(muro=["minecraft:mossy_stone_bricks", "minecraft:mossy_cobblestone"], torre=["minecraft:stone_bricks", "minecraft:stonebrick"],
                        telhado=["minecraft:dark_oak_planks", "minecraft:planks"], madeira=["minecraft:birch_planks", "minecraft:planks"],
                        tronco=["minecraft:oak_log", "minecraft:log"], chao=["minecraft:dirt_path", "minecraft:grass_path", "minecraft:gravel"],
                        la=["minecraft:green_wool", "minecraft:wool"], destaque=["minecraft:moss_block"]),
         falas=["Em Tharnvale plantamos árvores para netos que ainda não nasceram.",
                "Os Ilvanos não são inimigos, caçador. São vizinhos com memória longa.",
                "Toda coroa é um acordo. A minha só é mais bem escrita."]),
]

# Os reinos além do véu: lugares distantes, isolados por névoa, alcançados pelo Portal Violeta.
REINOS = [
    dict(id="brumas", nome="Ilha das Brumas", desc="Ilha perdida entre os mundos, coberta de névoa cinzenta, ruínas ilvanas e árvores mortas. Lá o tempo corre diferente.",
         nevoa="#9aa3ad", inicio=6, fim=40, monstros=["sp:espectro", "sp:banshee", "sp:afogador"], chefe=None,
         chao=["minecraft:moss_block", "minecraft:grass_block"], base=["minecraft:stone"], pedra=["minecraft:mossy_cobblestone", "minecraft:cobblestone"],
         agua=True, deslocamento=(-24000, 18000)),
    dict(id="cinzas", nome="Ermo das Cinzas", desc="Um mundo que queimou. Chão de basalto, rios de lava e céu cor de brasa, onde o Dragão Ancião guarda o Coração de Brasas.",
         nevoa="#8a3010", inicio=8, fim=48, monstros=["sp:elemental_fogo"], chefe="sp:dragao_anciao",
         chao=["minecraft:blackstone", "minecraft:basalt"], base=["minecraft:basalt", "minecraft:blackstone"], pedra=["minecraft:magma", "minecraft:magma_block"],
         agua=False, deslocamento=(26000, 9000)),
    dict(id="gelo", nome="Gelo Eterno", desc="O mundo moribundo da Hoste Gélida. Um deserto branco sob um céu pálido, de onde partem os cavaleiros de gelo.",
         nevoa="#c8d8f0", inicio=6, fim=44, monstros=["sp:cavaleiro_gelido", "sp:elemental_gelo"], chefe="sp:rei_espectro",
         chao=["minecraft:snow", "minecraft:snow_block"], base=["minecraft:packed_ice"], pedra=["minecraft:blue_ice", "minecraft:packed_ice"],
         agua=False, deslocamento=(4000, -27000)),
]

PERSONAGENS = [
    ("Elowen de Brumária", "Menina de cabelos cor de cinza e olhos verdes. Carrega o Sangue da Aurora. Fugiu para a Ilha das Brumas quando a Hoste Gélida atacou o navio de sua mãe."),
    ("Arquimaga Isolde Vaelmar", "Senhora da Academia da Lua Violeta e líder do Círculo Violeta. Quer proteger Elowen, e também usá-la."),
    ("Kaldrith, o Rei-Espectro", "Senhor da Hoste Gélida. Seu mundo morre na Grande Geada, e ele acredita que o Sangue da Aurora é a única saída."),
    ("Draven, o Regicida", "Caçador renegado, sem escola, que vende a espada a quem pagar mais. Alguém pagou pela cabeça de um rei."),
    ("Mestre da sua escola", "Quem o treinou. Sabe mais sobre a Noite das Três Luas do que admite."),
]

# ---------------------------------------------------------------------------
# Campanha
# Tipos de objetivo:
#   falar  alvo: "mestre" | "arquimaga" | "elowen" | "mercador" | "rei:<nacao>"
#   ir     alvo: "encruzilhada" | "academia" | "vila" | "capital:<nacao>" | "fortaleza"
#   matar  alvo: "*" (qualquer monstro) | "cat:<categoria>" | "sp:<id>"   qtd: n
#   reino  alvo: "<id do reino>" (entrar)
#   chefe  alvo: "sp:<id>" (derrotar; o script faz o chefe surgir quando necessário)
#   escolha (final)
# ---------------------------------------------------------------------------

CAPITULOS = [
    dict(id="prologo", ato="Prólogo", nome="O Sangue Desperta",
         texto=("Você sobreviveu à Prova das Mutações. Seu mestre o espera na fortaleza: um caçador "
                "só é caçador depois de ouvir a primeira lição."),
         objetivos=[dict(tipo="falar", alvo="mestre", desc="Fale com o mestre da sua escola")],
         fim="\"Bom. Agora prove que a lição entrou na cabeça e não só nos ouvidos.\"",
         recompensa=dict(florins=20, xp=30)),
    dict(id="contrato", ato="Ato I · Ecos da Noite das Três Luas", nome="O Primeiro Contrato",
         texto="Monstros rondam as estradas desde a última lua cheia. Cace-os, como um caçador deve.",
         objetivos=[dict(tipo="matar", alvo="*", qtd=5, desc="Abata 5 monstros")],
         fim="Os corpos ainda fumegam quando você limpa a lâmina. As pessoas da estrada falam de outra coisa: cavaleiros no céu.",
         recompensa=dict(florins=30, xp=60, itens=[["sp:elixir_seiva", 2]])),
    dict(id="encruzilhada", ato="Ato I · Ecos da Noite das Três Luas", nome="Rumores na Encruzilhada",
         texto=("Todas as estradas de Ermeria se cruzam na Encruzilhada. Vá até lá e depois a um povoado: "
                "os mercadores sempre sabem das últimas notícias."),
         objetivos=[dict(tipo="ir", alvo="encruzilhada", desc="Vá até a Encruzilhada"),
                    dict(tipo="falar", alvo="mercador", desc="Converse com um mercador de povoado")],
         fim=("O mercador baixa a voz: \"Cavaleiros de gelo, caçador. Passaram sobre o povoado procurando "
              "uma menina de cabelo cinza. O Rei Aldric, em Castelgrís, está pagando bem por qualquer notícia.\""),
         recompensa=dict(florins=25, xp=60)),
    dict(id="rei_grisalho", ato="Ato II · Coroas e Conspirações", nome="O Rei Grisalho",
         texto="Siga para o norte, até Castelgrís, capital de Valmora. O Rei Aldric quer falar com um caçador.",
         objetivos=[dict(tipo="ir", alvo="capital:valmora", desc="Chegue a Castelgrís (Valmora, ao norte)"),
                    dict(tipo="falar", alvo="rei:valmora", desc="Fale com o Rei Aldric III")],
         fim=("\"Necrófagos nas minhas estradas e cavaleiros no meu céu. Limpe as estradas primeiro. "
              "Depois falamos dos cavaleiros.\""),
         recompensa=dict(florins=30, xp=80)),
    dict(id="estradas", ato="Ato II · Coroas e Conspirações", nome="Sangue nas Estradas",
         texto="Os necrófagos estão devorando viajantes nas estradas de Valmora. Cace-os e volte ao rei.",
         objetivos=[dict(tipo="matar", alvo="cat:necrofago", qtd=6, desc="Abata 6 necrófagos"),
                    dict(tipo="falar", alvo="rei:valmora", desc="Volte ao Rei Aldric")],
         fim=("Aldric entrega o Selo de Valmora. \"A menina que os cavaleiros caçam se chama Elowen. "
              "Sobrinha de Orsolo, de Brumária. As magas da Lua Violeta sabem mais do que eu. Vá até elas.\""),
         recompensa=dict(florins=60, xp=120, itens=[["sp:selo_valmora", 1]])),
    dict(id="torre", ato="Ato II · Coroas e Conspirações", nome="A Torre da Lua Violeta",
         texto="Vá até a Academia da Lua Violeta e fale com a Arquimaga Isolde Vaelmar.",
         objetivos=[dict(tipo="ir", alvo="academia", desc="Chegue à Academia da Lua Violeta"),
                    dict(tipo="falar", alvo="arquimaga", desc="Fale com a Arquimaga")],
         fim=("\"Elowen carrega o Sangue da Aurora. Quando a Hoste atacou, ela se jogou num portal "
              "e foi parar na Ilha das Brumas. Para abrir o caminho até lá, o Portal Violeta precisa "
              "do consentimento dos quatro tronos. Traga-me os selos.\""),
         recompensa=dict(florins=40, xp=100)),
    dict(id="coroas", ato="Ato II · Coroas e Conspirações", nome="As Quatro Coroas",
         texto=("O Portal Violeta só se abre com os selos das quatro nações. Você já tem o de Valmora. "
                "Visite os outros governantes, em qualquer ordem."),
         objetivos=[dict(tipo="falar", alvo="rei:tharnvale", desc="Fale com a Rainha Maelis (Rosaverde, a leste)"),
                    dict(tipo="falar", alvo="rei:brumaria", desc="Fale com o Príncipe Orsolo (Porto Névoa, a oeste)"),
                    dict(tipo="falar", alvo="rei:solcardia", desc="Fale com a Imperatriz Seraphine (Aurásia, ao sul)")],
         fim="Com os quatro selos na bolsa, você sente o ar ficar mais frio. Alguém mais está atrás da menina.",
         recompensa=dict(florins=80, xp=150)),
    dict(id="brumas", ato="Ato III · Além das Brumas", nome="A Ilha das Brumas",
         texto=("Entregue os selos à Arquimaga e atravesse o Portal Violeta, no jardim da Academia. "
                "Encontre Elowen na Ilha das Brumas."),
         objetivos=[dict(tipo="falar", alvo="arquimaga", desc="Entregue os selos à Arquimaga"),
                    dict(tipo="reino", alvo="brumas", desc="Atravesse o Portal Violeta até a Ilha das Brumas"),
                    dict(tipo="matar", alvo="cat:espectro", qtd=4, desc="Afaste 4 espectros da ilha"),
                    dict(tipo="falar", alvo="elowen", desc="Encontre e fale com Elowen")],
         fim=("Elowen o encara com olhos verdes e cansados. \"Você não é um deles. Ótimo. Me tire daqui "
              "antes que o frio chegue.\" Vocês voltam juntos à Academia."),
         recompensa=dict(florins=100, xp=200)),
    dict(id="regicida", ato="Ato III · Além das Brumas", nome="O Regicida",
         texto=("Um corvo chega à Academia: um caçador renegado atacou Castelgrís e o Rei Aldric está "
                "ferido. Volte a Valmora e enfrente o assassino."),
         objetivos=[dict(tipo="ir", alvo="capital:valmora", desc="Volte a Castelgrís"),
                    dict(tipo="chefe", alvo="sp:renegado", desc="Derrote Draven, o Regicida"),
                    dict(tipo="falar", alvo="rei:valmora", desc="Fale com o Rei Aldric")],
         fim=("Aldric, enfaixado, ri baixo. \"Pagaram em ouro do sul, mas a carta tinha cheiro de "
              "pântano. Alguém quer os reinos brigando enquanto o gelo chega.\""),
         recompensa=dict(florins=150, xp=250, itens=[["sp:mutageno", 1]])),
    dict(id="cinzas", ato="Ato III · Além das Brumas", nome="O Coração de Brasas",
         texto=("Para fechar o caminho da Hoste, Elowen precisa de um fogo que não se apaga: o Coração "
                "de Brasas, guardado pelo Dragão Ancião no Ermo das Cinzas. Use o Portal Violeta."),
         objetivos=[dict(tipo="reino", alvo="cinzas", desc="Atravesse o portal até o Ermo das Cinzas"),
                    dict(tipo="chefe", alvo="sp:dragao_anciao", desc="Derrote o Dragão Ancião")],
         fim="Do peito do dragão você tira uma brasa do tamanho de um punho, quente mesmo através da luva.",
         recompensa=dict(florins=200, xp=300, itens=[["sp:coracao_brasas", 1]])),
    dict(id="hoste", ato="Ato IV · A Grande Geada", nome="A Hoste Gélida",
         texto="A neve cai fora de época na Academia. A Hoste Gélida veio buscar Elowen. Defenda a torre!",
         objetivos=[dict(tipo="ir", alvo="academia", desc="Volte à Academia"),
                    dict(tipo="matar", alvo="sp:cavaleiro_gelido", qtd=8, desc="Derrote 8 cavaleiros gélidos")],
         fim=("Os últimos cavaleiros se desfazem em flocos. Elowen aperta o Coração de Brasas: \"Agora "
              "eu sei o caminho até o mundo deles. E dessa vez nós vamos até lá.\""),
         recompensa=dict(florins=150, xp=300)),
    dict(id="geada", ato="Ato IV · A Grande Geada", nome="O Rei-Espectro",
         texto="Atravesse o Portal Violeta até o Gelo Eterno e derrote Kaldrith, o Rei-Espectro.",
         objetivos=[dict(tipo="reino", alvo="gelo", desc="Atravesse o portal até o Gelo Eterno"),
                    dict(tipo="chefe", alvo="sp:rei_espectro", desc="Derrote Kaldrith, o Rei-Espectro")],
         fim=("A coroa de gelo de Kaldrith racha e cai. Por um instante você vê um rosto cansado por baixo "
              "da máscara. \"Nosso mundo... morre de qualquer jeito\", ele sussurra, e se desfaz."),
         recompensa=dict(florins=300, xp=500)),
    dict(id="epilogo", ato="Epílogo", nome="O Destino de Elowen",
         texto="Volte à Academia. Elowen quer conversar sobre o que fazer daqui para frente.",
         objetivos=[dict(tipo="falar", alvo="elowen", desc="Fale com Elowen na Academia"),
                    dict(tipo="escolha", alvo="final", desc="Ajude Elowen a escolher o seu caminho")],
         fim="A saga termina, mas Ermeria continua cheia de contratos. O caminho é seu.",
         recompensa=dict(florins=500, xp=800)),
]

FINAIS = [
    dict(id="cacadora", nome="A Caçadora", botao="\"Venha comigo. Eu ensino você a caçar.\"",
         texto=("Elowen corta o cabelo cinzento, pega uma espada curta e segue com você pelas estradas. "
                "Anos depois, contam nas tavernas de uma caçadora de olhos verdes que abre portais no meio da luta.")),
    dict(id="maga", nome="A Maga", botao="\"Fique na Academia. Aprenda a controlar esse poder.\"",
         texto=("Elowen sobe a escada em espiral e não desce por muitos anos. Quando desce, é Arquimaga, e o "
                "Círculo Violeta passa a ajudar os caçadores em vez de usá-los.")),
    dict(id="rainha", nome="A Herdeira", botao="\"Volte para Brumária. O trono é seu por direito.\"",
         texto=("Elowen volta a Porto Névoa. Orsolo abdica, envergonhado, e a nova princesa assina a paz com "
                "Solcárdia. Pela primeira vez em um século, os quatro tronos se sentam à mesma mesa.")),
]
