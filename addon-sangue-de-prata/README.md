# Sangue de Prata: Caçadores de Monstros
### Addon para Minecraft Bedrock (1.21.100 ou superior)

Um addon de **caçador de monstros mutante**, no estilo de RPGs de fantasia sombria. Você escolhe uma
das **8 escolas de caçadores** (cada uma com sua fortaleza), usa espadas de **aço e de prata**, lança **runas mágicas**, prepara
**elixires, óleos e bombas** e caça **27 monstros**. Quatro deles são **chefes**. Também há contratos e
um bestiário que vai sendo preenchido conforme você caça.

> Os nomes, os personagens e o visual são originais do addon. A inspiração está no gênero e nas mecânicas
> (colar que vibra, sinais mágicos, alquimia com toxicidade, prata contra monstros e contratos),
> sem copiar personagens ou artes de nenhum jogo existente.

![Bestiário](previews/_bestiario.png)
![Itens](previews/_itens.png)

---

## Arquivos prontos (pasta `dist/`)

| Arquivo | O que é |
|---|---|
| `SangueDePrata.mcaddon` | O addon. Abra o arquivo para importar no Minecraft. |
| `SangueDePrata_Ermeria.mcworld` | **O continente de Ermeria montado bloco por bloco**, com o addon ativado: nações, montanhas, rios, lagos, costa, florestas, estradas, ruínas, covis e os lugares dos chefes. Veja *Mundo de Ermeria* abaixo. |
| `SangueDePrata_MundoDeTeste.mcworld` | Mundo de teste já com o addon ativado (sobrevivência, comandos ligados, coordenadas visíveis e inventário mantido ao morrer). |
| `Livro_do_Cacador.pdf` | Manual ilustrado: escolas, combate, alquimia, todas as receitas com ícones, bestiário, mapa e símbolos da tela. |
| `Atlas_de_Ermeria.pdf` | Atlas e Crônicas: mapa do continente, nações e brasões, fortalezas com paisagem, povoados e moradores, estradas, carroças e navios, reinos, a crônica e os personagens. |

## Livro do Caçador (dentro do jogo)
Você recebe o **Livro do Caçador** ao entrar no mundo. Ele também está no Diário e tem receita própria:
livro + pepita de ferro. O livro tem 9 capítulos com ícones:
- primeiros passos;
- as 8 escolas, com as peças de cada uma;
- combate;
- runas;
- alquimia e meditação;
- **todas as receitas** (grade com letras coloridas, legenda e botões com o ícone de cada ingrediente);
- monstros e fraquezas;
- fortalezas e povoados;
- símbolos da tela.

Ao tocar num ingrediente, o livro abre a receita dele ou mostra onde consegui-lo.

## Instalação

1. Baixe **`dist/SangueDePrata.mcaddon`** e abra o arquivo no dispositivo onde o Minecraft está
   instalado. O jogo importa os dois pacotes sozinho.
   - Se preferir, importe separadamente `SangueDePrata_BP.mcpack` e `SangueDePrata_RP.mcpack`.
2. Crie um mundo ou edite um existente e ative:
   - **Pacotes de Comportamento**: *Sangue de Prata (Comportamento)*. O pacote de recursos é ativado junto.
   - Em **Experimentos** não é preciso ligar nada: o addon usa só a API estável de scripts
     (`@minecraft/server 1.16.0` e `@minecraft/server-ui 1.3.0`).
3. Entre no mundo. Depois de 3 segundos você recebe o **Diário do Caçador**.

---

## Como jogar

1. **Escolha sua escola ao entrar.** Assim que você entra no mundo aparece a tela **A Prova das Mutações**
   com as 8 escolas. Ao aceitar, você recebe o **colar**, as **espadas de aço e de prata** e a **armadura
   completa** da escola (já vestida), além da Gravura de Runas, elixires, um óleo, bombas e florins.
   Em seguida você é levado até a **fortaleza da escola**, que vira seu ponto de renascimento.
   Se fechar a tela, ela volta em alguns segundos (ou abra pelo Diário).
2. **Espada de prata contra monstros e espada de aço contra o resto.** A prata causa +60% de dano (+2) nos
   monstros do addon. Espectros e vampiros **recebem só metade do dano** de lâminas que não sejam de prata.
3. **O colar vibra.** Com ele no inventário, a barra de ação avisa quando há monstros a até 16 blocos.
   Ao usar o colar, os monstros próximos aparecem destacados e listados no chat.
4. **Runas.** Com a **Gravura de Runas** na mão:
   - **usar**: lança a runa selecionada;
   - **agachar + usar**: troca a runa.
   As runas gastam **Vigor**, que se recupera sozinho e aparece na barra de ação.
5. **Alquimia.** Construa a **Bancada de Alquimia**. Nela você prepara elixires, óleos, bombas e
   rituais com partes de monstros. Cada elixir aumenta a **Toxicidade**. Se passar do limite,
   vem a overdose (náusea e veneno).
6. **Contratos.** No Diário, no **Quadro de Avisos** dos povoados ou com o mestre, abra o *Quadro de Contratos*, aceite uma caçada e receba os florins
   automaticamente ao concluí-la. Os contratos mudam a cada dia do jogo.
7. **Mercador.** Fale com o mercador dos povoados (ou use o Diário). Gaste florins com elixires, bombas, prata e mutágenos, ou venda partes de monstros.
8. **Chefes.** Prepare um item de ritual e use-o: o chefe surge à sua frente depois de 3 segundos.

### Meditação
- **Como meditar:** agache e use o **Diário**, agache e use uma **fogueira** com a mão vazia, ou escolha
  *Meditar* no Diário.
- **Duração:** 1, 3 ou 6 horas, ou até o amanhecer, o meio-dia ou o anoitecer. O tempo do mundo avança.
- **Ao terminar:** vida e vigor cheios, toxicidade zerada e efeitos negativos removidos.
- **Elixires:** **só os que estão no seu inventário** são reabastecidos, até **3 doses** de cada
  (**5** na Escola da Mantícora). Se você bebeu a última dose de um elixir, ele não volta: guarde sempre
  ao menos 1. O Elixir da Mutação nunca é reabastecido.
- **Restrições:** não dá para meditar com inimigos por perto, logo depois de uma luta ou dentro d'água.
  Se você se mexer ou um monstro chegar, a meditação é interrompida.

### Barra de ação (HUD)
`Vigor ||||||||  Tox ||||  | Runa da Brasa | Óleo 32 (!) Colar vibra: 3`

---

## As 8 escolas (classes)

| Escola | Estilo | Passiva | Bônus do conjunto completo | Emblema (receitas) |
|---|---|---|---|---|
| **Lobo** | Equilíbrio e Versatilidade | +15% de dano contra monstros • Vigor máximo +25 • Elixires duram 25% mais • Adrenalina: Força e Regeneração com pouca vida | +25% de dano contra monstros. | Osso |
| **Gato** | Agilidade e Imprevisibilidade | Velocidade I • Salto I • 25% de chance de crítico (dano dobrado) • 15% de chance de esquivar | crítico 35% e esquiva 25%. | Linha |
| **Grifo** | Mestres dos Sinais | Vigor máximo 150 • Regeneração de Vigor +50% • Runas +50% de dano e duram mais | regeneração de Vigor dobrada. | Pena |
| **Urso** | Força Bruta e Resistência | +4 corações (Vida Extra) • Resistência I • Armadura mais pesada | Resistência II. | Couro |
| **Víbora** | Furtividade e Venenos | Golpes envenenam • Imune a veneno • Invisível ao se agachar • Bombas +50% de dano | veneno mais forte (nível II). | Olho de Aranha |
| **Mantícora** | Mestres da Alquimia | Elixires duram 2x • Toxicidade máxima 150 • Visão Noturna permanente | toxicidade se dissipa duas vezes mais rápido. | Pó de Pedra Luminosa |
| **Garça** | Guardiões das Águas | Respiração Aquática permanente • Força do Conduíte na água • +30% de dano contra necrófagos e híbridos | Regeneração I enquanto estiver na água. | Fragmento de Prismarinho |
| **Lince** | Rastreadores Sombrios | +30% de dano contra monstros • Colar com alcance de 32 blocos • Visão Noturna ao se agachar | bônus contra monstros sobe para +50%. | Pé de Coelho |

Cada escola tem **capacete, peitoral, calças, botas, espada de aço, espada de prata e colar** próprios,
com cores, formato de lâmina e brasão diferentes. Para trocar de escola, beba o **Elixir da Mutação**.

A armadura é um **modelo 3D vestido sobre o corpo**, e não só uma textura. Cada escola tem silhueta própria:
pele de lobo no capuz, máscara de lenço do Gato, elmo com crista do Grifo, capuz de pele com orelhas e
ombreiras pesadas do Urso, turbante da Mantícora, casaco longo da Garça, capuz pontudo do Lince.
O capacete mostra os **olhos de mutação** (pupila em fenda na cor da escola).
Por cima vêm as **bainhas das duas espadas cruzadas nas costas** (com os punhos sobre os ombros), correias
com fivela, bolsa de ervas e frascos no cinto, ombreiras em camadas, joelheiras salientes e o capuz caindo
sobre os ombros. Visual: `previews/armaduras/armaduras_3d.png`.

As **espadas** também são modelos 3D na mão (no lugar do desenho plano): cada escola tem lâmina e guarda
próprias, como a guarda em asas do Grifo, a lâmina curva da Mantícora, a guarda de serpente da Víbora e o
aro da Garça. A prata tem lâmina clara e pomo dourado. Visual: `previews/armaduras/espadas_3d.png`.

Os **personagens** (bruxos, mestres, magas, a arquimaga, reis e rainhas, guardas, Elowen e o mercador) têm
modelos 3D próprios: armadura da escola e duas espadas cruzadas nas costas dos bruxos, manto com pele nos
mestres, vestes longas e gola alta nas magas, coroa, manto de veludo e gola de arminho na realeza, chapéu de
ferro, tabardo e escudo nos guardas, capa de viagem e trança na Elowen, chapéu e mochila no mercador.
Visual: `previews/personagens/personagens_3d.png`.

### Fortalezas
Cada escola tem uma fortaleza construída na primeira vez que alguém escolhe aquela escola. As 8 ficam em
um anel a cerca de 650 blocos do ponto de nascimento do mundo. Cada uma tem muralhas e torres no estilo
da escola, portão com o brasão, salão principal com estandarte, biblioteca, forja, alquimia, baús com
suprimentos, Quadro de Avisos, pátio de treino com bonecos, além de **4 bruxos da escola e o mestre**.

| Escola | Fortaleza | Mestre |
|---|---|---|
| Escola do Lobo | **Bastião do Uivo Cinzento** | Mestre Varek, o Grisalho |
| Escola do Gato | **Caravançará das Dunas Douradas** | Mestra Zahira das Dunas |
| Escola do Grifo | **Cidadela das Asas Brancas** | Mestre Halvard Asabranca |
| Escola do Urso | **Forte da Presa Gélida** | Mestre Gorm Pele-de-Ferro |
| Escola da Víbora | **Covil da Víbora Negra** | Mestra Nyssa Presa-Negra |
| Escola da Mantícora | **Santuário das Areias Rubras** | Mestre Azrael, o Rubro |
| Escola da Garça | **Mosteiro da Névoa sobre as Águas** | Mestra Ilsa Águas-Calmas |
| Escola do Lince | **Refúgio da Floresta Sombria** | Mestre Orvan Olhos-de-Sombra |

- **Mestre**: lições da escola, **Arsenal** (compre peças da sua escola com florins), contratos e
  "fazer desta fortaleza meu lar".
- **Bruxos**: falas da escola e conselhos sobre monstros. Eles andam pelo pátio, mas não saem da fortaleza.
- No Diário, *Minha Escola → Viajar para a Fortaleza* leva você de volta (espera de 2 minutos entre viagens).

Em volta de cada fortaleza o terreno é moldado com uma **paisagem própria**: dunas e oásis com palmeiras
(Gato), colina de bétulas e rochas brancas (Grifo), neve, pinheiros e lago gelado (Urso), pináculos de
basalto com lava (Víbora), mesas vermelhas (Mantícora), fosso com mangue e vitórias-régias (Garça) e
mata fechada de carvalho escuro (Lince). O Lobo fica na montanha.

Visual das 8 fortalezas (gerado a partir do código de construção):
`previews/construcoes/fortalezas_1.png`, `previews/construcoes/fortalezas_2.png` e
`previews/construcoes/fortalezas_paisagem.png`.

### Povoados e regiões
Enquanto você explora, **povoados** aparecem pelo mapa (aproximadamente um a cada 300 blocos). O estilo de
cada um depende do terreno onde ele surge:

| Região | Povoado | Onde aparece |
|---|---|---|
| Pântanos Sombrios | Aldeia do Charco | pântanos e mangues (casas sobre palafitas) |
| Ilhas Geladas | Vila dos Fiordes | neve e gelo |
| Areias Ardentes | Oásis dos Mercadores | desertos |
| Campos do Pomar | Vila do Pomar | planícies |
| Costa das Brumas | Porto dos Pescadores | praias e litoral (palafitas) |
| Bosques Antigos | Aldeia dos Lenhadores | florestas densas |

Visual dos 6 povoados: `previews/construcoes/povoados.png`.

Cada povoado tem praça com **Quadro de Avisos** (contratos), casas mobiliadas, plantações, um **mercador**,
carroças e, no litoral, barcos e estaleiro.

**Moradores:** cada um tem nome, ofício (camponês, taverneiro, ferreiro, padeiro, herbalista, escriba, tecelã,
pescador, sacerdote ou criança), aparência própria, casa, cama e posto de trabalho. Trabalham de dia, conversam,
sentam, dormem à noite e fogem de monstros. Ao falar com um, você ouve boatos e pode comprar o que ele vende.
Visual: `previews/povo/moradores.png`, `previews/veiculos/carrocas.png`.
Ao entrar em cada tipo de terreno, o nome da região aparece na tela. O *Mapa* do Diário mostra as
coordenadas das fortalezas e do povoado conhecido mais próximo.

> **Sobre biomas:** o Minecraft Bedrock não permite que addons criem biomas novos na geração do mundo.
> Por isso as regiões usam os biomas que já existem (pântano, neve, deserto, planície, praia e floresta)
> e o addon acrescenta nomes, povoados e monstros próprios para cada uma.

---

## Bestiário: 27 monstros em 10 categorias

| Monstro | Categoria | Vida | Onde encontrar |
|---|---|---|---|
| Carniçal | Necrófagos | 20 | Florestas, planícies, pântanos, taigas: à noite |
| Afogador | Necrófagos | 18 | Pântanos, rios, manguezais (anfíbio) |
| Devorador de Túmulos | Necrófagos | 40 | Pântanos e florestas escuras: à noite |
| Espectro Noturno | Espectros | 24 | Planícies, florestas, taigas, pântanos, savanas: à noite (queima no sol) |
| Dama do Meio-Dia | Espectros | 30 | Planícies e savanas: **de dia** |
| Banshee Lamentosa | Espectros | 26 | Taigas e terras frias: à noite (grito que enfraquece) |
| Lobisomem | Amaldiçoados | 50 | Taigas e florestas: à noite (regenera; fogo interrompe) |
| Grifo | Híbridos | 60 | Montanhas (voa) |
| Harpia | Híbridos | 16 | Montanhas, costões, praias (voa, em bando) |
| Sereia Sombria | Híbridos | 20 | Praias e oceanos (voa) |
| Serpe Venenosa | Dracônicos | 70 | Selvas, badlands, savanas (voa, veneno) |
| Basilisco | Dracônicos | 55 | Desertos, badlands, selvas (veneno e lentidão) |
| Aranha da Cripta | Insetoides | 22 | Cavernas (escala paredes, teia) |
| Escorpião Gigante | Insetoides | 30 | Desertos e badlands (veneno forte) |
| Goblin das Tocas | Ogroides | 10 | Florestas e planícies (bandos de 3 a 5) |
| Troll de Pedra | Ogroides | 80 | Montanhas e rios (golpe no chão) |
| Ciclope | Ogroides | 120 | Terras frias e montanhas (pisão que arremessa) |
| Golem de Runas | Elementais | 100 | Subsolo de montanhas (golpe sísmico) |
| Elemental de Fogo | Elementais | 40 | Nether (bolas de fogo à distância) |
| Elemental de Gelo | Elementais | 70 | Terras congeladas (golpes congelantes) |
| Morcego Vampiro | Vampíricos | 14 | Florestas, pântanos, taigas: à noite (rouba vida) |
| Vampiro Noturno | Vampíricos | 40 | Florestas escuras, pântanos, taigas: à noite (teleporta, rouba vida) |
| Lobo Sombrio | Feras Antigas | 18 | Taigas, terras frias, florestas: à noite (matilha) |
| **Guardião do Bosque** (chefe) | Feras Antigas | 300 | Ritual: *Totem do Bosque Antigo* |
| **Vampiro Ancestral** (chefe) | Vampíricos | 350 | Ritual: *Cálice de Sangue Ancestral* |
| **Dragão Ancião** (chefe) | Dracônicos | 500 | Ritual: *Ovo de Brasas* |
| **Rainha da Cripta** (chefe) | Insetoides | 280 | Ritual: *Casulo da Rainha* |

**Lutas de chefe em 3 fases**

Cada chefe muda de fase com 66% e 33% da vida. Na troca ele ruge, fica invulnerável por um instante,
empurra quem está perto e libera poderes novos. Um título na tela anuncia a fase, e o nome dele mostra
o número da fase. Os poderes ficam mais frequentes a cada fase. Os ataques fortes são **avisados no chão**
por um círculo de partículas antes de acertar, então dá para desviar. Na fase final o chefe ganha força,
velocidade e uma aura.

| Chefe | Fase I | Fase II | Fase III |
|---|---|---|---|
| **Dragão Ancião** | *Senhor das Alturas*: sopro de fogo (a fumaça avisa a linha), bolas de fogo, vento das asas | *Céu em Chamas*: chuva de meteoros nos círculos de fogo | *Fúria Ancestral*: sobe aos céus e mergulha no círculo marcado |
| **Guardião do Bosque** | *Raízes Despertas*: raízes que prendem, lobos sombrios | *Fúria da Mata*: anel de espinhos (pule!), cipó que puxa | *Coração da Floresta*: nuvens de esporos, regeneração |
| **Vampiro Ancestral** | *Senhor da Cripta*: teleporte às costas, morcegos | *Sede de Sangue*: dreno de sangue em feixe, some na névoa e ataca | *Noite Eterna*: escuridão, chuva de sangue, ilusões |
| **Rainha da Cripta** | *Ninhada*: crias e teia | *Peçonha*: teia em todos, cusparada de veneno | *Mãe Furiosa*: salto esmagador, ninhadas maiores |
| **Kaldrith, o Rei-Espectro** | *Coroa de Gelo*: estacas de gelo, cavaleiros gélidos | *Nevasca*: some na neve e congela a área | *Grande Geada*: prisão de gelo em volta do jogador |
| **Draven, o Regicida** | *Mercenário*: bombas de fogo e gelo, investida, esquiva | *Sinais Proibidos*: cone de fogo, escudo, rajada que empurra | *Último Contrato*: bebe poções, investidas triplas |

**Dracônicos articulados.** O Dragão Ancião, a Serpe, o Basilisco e o Grifo têm esqueleto próprio:
pescoço em vértebras, mandíbula que abre (mordida, sopro e rugido), chifres curvos, cauda em segmentos
que ondula, patas com coxa, canela, pé e garras, e asas com braço, antebraço e dedos com membranas
recortadas. As asas batem em onda no voo e ficam recolhidas nas costas em terra. A textura tem o dobro
da resolução comum, com escamas, ventre em placas e veias nas asas.

**NPCs no combate.** Monstros atacam moradores, guardas e NPCs, e eles levam dano. Moradores e guardas
podem morrer. Os NPCs importantes (bruxos, mestres, mercadores, magas, reis e Elowen) recuam e se
recuperam quando a vida chega à metade, para não quebrar missões. O jogador continua sem conseguir ferir NPCs.

Os chefes deixam **Troféus** e **Mutágenos**. O troféu dá um bônus quando fica na **mão secundária**.

O **Bestiário** do Diário mostra cada criatura. A história, os atributos e as **fraquezas**
(óleo, bomba e runa) só aparecem depois que você abate a primeira.

---

## Terras de Ermeria: biomas próprios

O mundo não usa os biomas comuns. Assim como os grandes addons de natureza, cada bioma de terra firme é
**substituído** (`minecraft:replace_biomes`) por uma região de Ermeria. O relevo, o clima e as regras de criaturas e
estruturas continuam os mesmos, mas a **renderização** muda inteira:

- **céu** e **névoa colorida** de cada região: de longe, o horizonte ganha o tom do lugar (dourado nos campos,
  cinza-azulado na taiga, verde-escuro no pântano, ferrugem nos cânions);
- cor da **água** (e da névoa debaixo d'água), da **grama** e das **folhas**;
- **superfície** com manchas próprias: podzol, terra grossa, musgo, lama, cascalho, areia vermelha;
- **decoração** gerada junto com o terreno: flores, tapetes de folhas, pedregulhos, troncos caídos, cogumelos,
  bagas, teias, pilares de arenito e de pedra musgosa, blocos de gelo;
- **partículas de ambiente**: folhas prateadas e douradas caindo, vaga-lumes à noite, pólen, névoa rasteira,
  poeira levada pelo vento, neve fina e esporos.

![Biomas de Ermeria](previews/_biomas_cenas.png)

| Região | Substitui | Destaques |
|---|---|---|
| Campos de Ermeria | planícies | névoa dourada, flores, fardos de feno, pólen e vaga-lumes |
| Bosque de Prata | bosques de bétula | folhas pálidas, lírios, folhas prateadas caindo |
| Mata Antiga | floresta | troncos caídos, cogumelos, musgo e folhas douradas |
| Floresta Sombria | floresta escura | névoa fechada, teias, pilares musgosos, esporos e sons de caverna |
| Taiga Cinzenta | taigas | podzol, terra grossa, bagas, neblina |
| Pinhal da Geada | taiga nevada | neve fina, gelo compacto |
| Charneca Uivante | colinas e penhascos | cascalho, pedregulhos, flores da charneca, poeira |
| Pântano das Brumas | pântano e mangue | lama, água turva, névoa densa, arbustos de vaga-lumes |
| Terras Rubras | savanas | terra grossa, areia vermelha, capim seco |
| Dunas de Ocre | deserto | pilares de arenito, capim seco, névoa de areia |
| Ermos Gelados | planícies e montes de gelo | blocos de gelo azul e compacto, neve fina |
| Selva Esmeralda | selvas | musgo, orquídeas, vaga-lumes |
| Cânions de Ferrugem | mesas | rochas vermelhas, névoa cor de ferrugem |
| Rio de Ermeria | rios | água verde-azulada |

> **Limites do Bedrock:** biomas próprios exigem o Minecraft **1.21.100 ou mais novo**. Eles só aparecem em terreno
> gerado depois de ativar o addon: num mundo antigo, as áreas já exploradas continuam como estavam. Oceanos, praias,
> picos nevados, cavernas e o Nether ficam com o visual vanilla. A névoa dos reinos além do véu continua tendo
> prioridade sobre a névoa do bioma.

![Cores de cada região](previews/_biomas.png)

### Monstros de cada região

Cada região tem os seus caçados. Fora delas (cavernas, mares, picos e Nether), valem as regras antigas.

| Região | Monstros |
|---|---|
| Campos de Ermeria | Dama do Meio-Dia, Carniçal |
| Bosque de Prata | Espectro Noturno, Goblin das Tocas |
| Mata Antiga | Lobisomem, Goblin das Tocas |
| Floresta Sombria | Vampiro Noturno, Morcego Vampiro, Devorador de Túmulos |
| Taiga Cinzenta | Lobo Sombrio, Lobisomem |
| Pinhal da Geada | Banshee Lamentosa, Lobo Sombrio |
| Charneca Uivante | Grifo, Harpia, Troll de Pedra |
| Pântano das Brumas | Afogador, Devorador de Túmulos, Carniçal |
| Terras Rubras | Serpe Venenosa, Carniçal |
| Dunas de Ocre | Escorpião Gigante, Basilisco |
| Ermos Gelados | Elemental de Gelo, Ciclope |
| Selva Esmeralda | Basilisco, Morcego Vampiro |
| Cânions de Ferrugem | Escorpião Gigante, Harpia |
| Rio de Ermeria | Afogador, Troll de Pedra |

### Modelos novos

Todos os 30 monstros têm modelos articulados novos, com esqueleto próprio, mandíbula, membros em partes, caudas, mantos e trapos que balançam, além de animações de cada espécie (andar, flutuar, voar, atacar, rugir e conjurar).

![Criaturas](previews/criaturas/_todas.png)

### Efeitos especiais e impacto

- **Cada monstro tem efeitos próprios presos ao corpo:**
  - o elemental de fogo arde em chamas e solta brasas;
  - o de gelo solta flocos e névoa fria;
  - espectros e banshee deixam rastros de alma;
  - vampiros soltam sombra e gotas de sangue;
  - aranhas, escorpião e serpe pingam veneno;
  - o golem brilha com runas;
  - o guardião solta folhas e esporos;
  - a harpia e o grifo perdem penas;
  - o dragão solta fumaça e brasas pela boca.
- **Todo ataque tem a sua rajada:** respingo, faíscas, estilhaços ou explosão.
- **Os chefes** soltam uma onda do seu elemento quando rugem e uma coluna quando conjuram.
- **Golpes pesados tremem a câmera:** dragão, ciclope, guardião, troll, golem, rainha, rei-espectro, elementais, cavaleiro gélido, escorpião, lobisomem e outros. Quanto mais forte a criatura e mais perto você estiver, mais forte o tremor.
- **Pisões com onda de choque:**
  - troll, ciclope, golem, elementais e cavaleiro gélido dão um aviso de poeira antes;
  - a onda fere, empurra e treme a tela;
  - quem pular a tempo escapa.
- **As trocas de fase dos chefes** sacodem a tela de todos por perto.
- **O carniçal estoura ao morrer:**
  - o estouro fere e envenena quem estiver colado;
  - fica uma nuvem de veneno no chão por 5 segundos.

### Chefes maiores

Os chefes cresceram: o **Dragão Ancião** tem 2,4× o tamanho (cerca de 7 blocos de envergadura no chão) e o sopro sai da boca com alcance de 20 blocos. A Rainha da Cripta tem 1,7×, o Guardião do Bosque 1,6×, o Rei Espectro 1,5×, o Vampiro Ancestral 1,4× e o Renegado 1,3×.

## Mundo de Ermeria (montado bloco por bloco)

![Mapa do mundo de Ermeria](previews/mundo/_ermeria_mapa.png)

Um continente original com ~3.400 blocos de largura, feito por `ferramentas/mundo_ermeria.py`
bloco a bloco (não é gerado pelo jogo). O relevo segue o próprio mapa do addon: capitais,
fortalezas, Academia, povoados e estradas ficam exatamente onde os scripts esperam.

| Nação | Paisagem |
|---|---|
| **Valmora** (norte) | Taiga Cinzenta, Pinhal da Geada e os Ermos Gelados, com picos de até ~220 blocos e o Lago Gélido congelado. |
| **Tharnvale** (leste) | Mata Antiga, Bosque de Prata, a Floresta Sombria na costa, a Charneca Uivante na fronteira norte e o Lago Espelho. |
| **Solcárdia** (sul) | Terras Rubras em degraus, Dunas Ocre com o Oásis de Âmbar e os Cânions de Ferrugem com camadas de terracota. |
| **Brumária** (oeste) | Pântano das Brumas cheio de poças, mangues e vitórias-régias, o Poço das Brumas e a costa de praias. |
| Encruzilhada (centro) | Os Campos de Ermeria, floridos, onde começa o jogo. |

- **Rios:** Prateado, Uivante, Dourado e das Sombras, com vales cavados e pontes nas estradas.
- **Marcos feitos à mão:** ruínas de torres e muralhas, círculos de pedras, acampamentos
  abandonados, torres de vigia, naufrágios na praia e covis abertos nos morros (teias e ossos).
- **Lugares dos chefes:** Ninho do Dragão Ancião (cratera queimada no pico mais alto), Cripta da
  Rainha, Árvore-Mãe do Guardião, Trono Gelado do Rei Espectro, Santuário do Vampiro Ancestral,
  Cidadela Rubra do Renegado e Arena do Cavaleiro Gélido.
- **Subsolo:** pedra e ardósia com veios de carvão, ferro, cobre, ouro, redstone, lápis, diamante e esmeralda.
- Em volta do continente há **mar sem fim** (gerador plano com camadas de água).
- As cidades, fortalezas, povoados e a Academia continuam sendo erguidos pelos scripts quando você
  chega perto: o chão delas já vem aplainado. A repintura das *Paisagens de Ermeria* fica desligada
  nesse mundo (o terreno já vem pronto) e não surgem povoados no mar.
- Cada região usa o número de um bioma do jogo (o arquivo do mundo não guarda biomas de addon);
  esses biomas ganharam o céu, a névoa, a água, as cores e os monstros da região de Ermeria.

**Limites do Bedrock:** não dá para testar o mundo dentro do jogo daqui. O banco de dados foi
conferido com o LevelDB da própria Mojang (todas as chaves lidas, checksums ok) e os blocos usam os
estados da 1.21.100. Mundos feitos fora do jogo podem ter pequenos detalhes de luz ou de água que o
jogo arruma sozinho ao carregar os chunks.

## Livro ilustrado

As telas do **Livro do Caçador** e do **Diário** mostram ilustrações grandes no alto da página, como um livro de verdade:
- cada **capítulo** tem a sua capa: mapa, escolas, espadas, círculo de runas, bancada de alquimia, receitas, monstros, fortalezas e a torre dos magos;
- cada **escola** mostra a própria fortaleza;
- cada **monstro do Bestiário** aparece no cenário da sua região. Antes de abater o primeiro, você só vê a **silhueta escura com um "?"**;
- as páginas das **Terras de Ermeria** mostram as paisagens das regiões, e o **Mapa** do Diário mostra o mapa do continente.

![Livro ilustrado](previews/_livro_ilustrado.png)

> Como funciona: o Bedrock não deixa um script pôr imagens grandes num formulário. Por isso o pacote de recursos
> acrescenta um painel de imagem à tela de formulários (`ui/server_form.json`, sem substituir o arquivo original),
> e o script marca o título de cada tela com um código invisível que escolhe a ilustração. Outros formulários não mudam.

## Caminhos de magia

Além da caça, há dois caminhos de poder. O jogador escolhe **um**, nunca os dois. Nos dois, use o livro
para lançar e **agache e use** para trocar de feitiço.

| | **Aprendiz da Lua Violeta** | **Magia das Sombras** |
|---|---|---|
| Como entrar | Arquimaga da torre: 50 florins + 8 ametistas | Fabricar o *Tomo das Sombras* e selar o pacto |
| Custo dos feitiços | Vigor | A própria vida |
| Como evoluir | Estudo (cada acerto) + florins, no exame com a Arquimaga | Almas dos monstros abatidos (chefes valem 10) |
| Nível 1 | Seta Arcana, Luz da Lua (cura em grupo) | Toque Necrótico (rouba vida), Dardo de Sombra |
| Nível 2 | Passo Etéreo (teleporte curto), Prisão de Cristal | Névoa Sombria, Passo do Corvo |
| Nível 3 | Escudo Prismático (devolve golpes), Chuva de Estrelas | Pacto de Sangue, Colheita de Almas |

A **Corrupção** do caminho sombrio deixa os feitiços mais fortes, mas cobra seu preço:
- com 40% ou mais, as magas recusam você;
- com 50%, almas rondam você;
- com 80%, as sombras escurecem a vista;
- com 100%, o pacto cobra (definhar e escuridão).

Ela baixa devagar sem magia, ou de uma vez com a Arquimaga por 60 florins.

## Itens

| Tipo | Itens |
|---|---|
| Materiais | Minério de Prata (gerado no subsolo, Y -48 a 48), Prata Bruta, Lingote de Prata, Florim, Mutágeno Ancestral, 10 partes de monstros (uma por categoria) |
| Armas | Espada de Aço do Caçador, Espada de Prata do Caçador, mais um par de espadas para cada escola (14 no total) |
| Armaduras | 6 conjuntos completos (24 peças) com textura própria no corpo do jogador |
| Runas | Gravura de Runas com 5 runas: **Vento** (empurrão), **Brasa** (fogo), **Égide** (escudo), **Grilhão** (armadilha), **Encanto** (confusão) |
| Elixires (12) | Seiva (regeneração), Olho de Coruja (visão noturna), Fúria (força), Pele de Pedra (resistência), Vento Leste (velocidade e salto), Carvalho (vida extra), Sombra (invisibilidade), Sede de Sangue (roubo de vida), Maré (respiração aquática), Salamandra (resistência ao fogo), Antídoto, Mutação |
| Óleos (10) | Um para cada categoria: +50% de dano contra ela por 40 golpes |
| Bombas (4) | Poeira de Prata, Incendiária, de Geada e de Estilhaços (não quebra blocos) |
| Rituais (4) | Invocam os chefes |
| Troféus (4) | Bônus na mão secundária |
| Ferramentas | Diário do Caçador, Colares (8) |
| Blocos | Minério de Prata, Bancada de Alquimia, Quadro de Avisos |
| NPCs | 8 mestres, bruxos das 8 escolas, mercador |

### Receitas principais
- **Lingote de Prata**: funda Prata Bruta na fornalha.
- **Bancada de Alquimia**: `Garrafa | Suporte de Poções | Garrafa` / `Tábua x3` / `Tábua | _ | Tábua`.
- **Espadas do Caçador**: na diagonal, 2 lingotes (de ferro ou de prata) + graveto.
- **Espadas de escola**: espada do caçador + 2 emblemas + diamante (aço) ou + 2 lingotes de prata (prata).
- **Armaduras de escola**: ferro, couro e o emblema da escola (o livro de receitas mostra o formato).
- **Colar**: corrente em cima, lingote de prata + emblema + lingote de prata no meio, lingote de prata embaixo.
- **Quadro de Avisos**: `Papel x3` / `Tábua x3` / `Graveto | _ | Graveto`.
- **Gravura de Runas**: lingote de prata no centro com 4 fragmentos de ametista em cruz.
- **Elixires, óleos, bombas e rituais**: receitas sem formato na **Bancada de Alquimia**
  (garrafa + ingredientes). O livro de receitas da bancada mostra todas.

---

## Estrutura do projeto

```
addon-sangue-de-prata/
├── dist/                    # pacotes prontos (.mcaddon / .mcpack)
├── SangueDePrata_BP/        # pacote de comportamento (gerado)
├── SangueDePrata_RP/        # pacote de recursos (gerado)
├── src/scripts/             # código do jogo (JavaScript, Script API estável)
│   ├── main.js              # eventos e laço principal (HUD, vigor, toxicidade, passivas)
│   ├── combate.js           # prata, óleos, escolas, runas, elixires e bombas
│   ├── chefes.js            # habilidades de monstros, chefes e rituais
│   ├── ui.js                # Diário: ficha, escolas, bestiário, contratos, loja, guia
│   ├── estado.js            # dados de cada jogador (propriedades dinâmicas)
│   └── util.js
├── ferramentas/
│   ├── dados.py             # TODO o conteúdo: escolas, monstros, itens, receitas
│   ├── modelos.py           # geometria e texturas procedurais dos monstros
│   ├── icones.py            # pixel art dos itens, blocos e armaduras
│   ├── dragoes.py           # rig articulado dos dracônicos
│   ├── criaturas.py         # modelos e animações dos outros 26 monstros
│   ├── biomas.py            # regiões de Ermeria: biomas, névoas, decoração e partículas
│   ├── biomas_vanilla.py    # relevo, clima e tags dos biomas substituídos
│   ├── efeitos.py           # partículas e efeitos especiais de cada monstro
│   ├── ilustracoes.py       # ilustrações do livro e do bestiário (JSON UI)
│   ├── mundo_ermeria.py     # o continente de Ermeria bloco por bloco (.mcworld)
│   ├── leveldb_bedrock.py   # gravador do banco de dados de mundo do Bedrock (LevelDB da Mojang)
│   ├── blocos_bedrock.json  # blocos e estados da 1.21.100 (para validar cada bloco)
│   ├── arte/criaturas/      # renders das criaturas usados nas ilustrações
│   └── gerar.py             # monta os pacotes
└── previews/                # imagens de pré-visualização dos modelos
```

### Regenerar os pacotes
Para mudar monstros, valores, receitas ou textos, edite `ferramentas/dados.py` (ou os scripts em
`src/scripts/`) e rode:

```bash
pip install pillow
python3 ferramentas/gerar.py
```
Depois de `gerar.py`, gere o livro em PDF e o mundo de teste:
```bash
python3 ferramentas/livro_pdf.py   # dist/Livro_do_Cacador.pdf (precisa do Playwright/Chromium)
python3 ferramentas/mundo.py       # dist/SangueDePrata_MundoDeTeste.mcworld
python3 ferramentas/mundo_ermeria.py  # dist/SangueDePrata_Ermeria.mcworld (precisa de numpy; ~3 min)
```


Os modelos 3D, as texturas, os ícones, as entidades, as regras de spawn, os loots, as receitas e
os pacotes `.mcaddon` são todos recriados.

---

## Observações
- Os monstros usam a categoria de população `monster`: só aparecem fora do modo **Pacífico**.
- Para testar rápido no criativo, use os ovos de invocação (*Invocar ...*) ou comandos como
  `/summon sp:grifo` e `/give @s sp:ritual_dragao`.
- Os sons dos monstros reaproveitam sons do próprio Minecraft, então o addon não traz arquivos de áudio.
