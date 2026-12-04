# Sangue de Prata: Caçadores de Monstros
### Addon para Minecraft Bedrock (1.21.50 ou superior)

Um addon de **caçador de monstros mutante**, no estilo de RPGs de fantasia sombria. Você escolhe uma
das **6 escolas de caçadores**, usa espadas de **aço e de prata**, lança **runas mágicas**, prepara
**elixires, óleos e bombas** e caça **27 monstros**. Quatro deles são **chefes**. Também há contratos e
um bestiário que vai sendo preenchido conforme você caça.

> Os nomes, os personagens e o visual são originais do addon. A inspiração está no gênero e nas mecânicas
> (medalhão que vibra, sinais mágicos, alquimia com toxicidade, prata contra monstros e contratos),
> sem copiar personagens ou artes de nenhum jogo existente.

![Bestiário](previews/_bestiario.png)
![Itens](previews/_itens.png)

---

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

1. **Use o Diário do Caçador** e entre em *Escolher Escola*. Ao aceitar as mutações você recebe o
   medalhão da escola e um kit inicial com espadas de aço e de prata, a Gravura de Runas, elixires,
   um óleo, bombas e florins.
2. **Espada de prata contra monstros e espada de aço contra o resto.** A prata causa +60% de dano (+2) nos
   monstros do addon. Espectros e vampiros **recebem só metade do dano** de lâminas que não sejam de prata.
3. **O medalhão vibra.** Com ele no inventário, a barra de ação avisa quando há monstros a até 16 blocos.
   Ao usar o medalhão, os monstros próximos aparecem destacados e listados no chat.
4. **Runas.** Com a **Gravura de Runas** na mão:
   - **usar**: lança a runa selecionada;
   - **agachar + usar**: troca a runa.
   As runas gastam **Vigor**, que se recupera sozinho e aparece na barra de ação.
5. **Alquimia.** Construa a **Bancada de Alquimia**. Nela você prepara elixires, óleos, bombas e
   rituais com partes de monstros. Cada elixir aumenta a **Toxicidade**. Se passar do limite,
   vem a overdose (náusea e veneno).
6. **Contratos.** No Diário, abra o *Quadro de Contratos*, aceite uma caçada e receba os florins
   automaticamente ao concluí-la. Os contratos mudam a cada dia do jogo.
7. **Mercador.** Gaste florins com elixires, bombas, prata e mutágenos, ou venda partes de monstros.
8. **Chefes.** Prepare um item de ritual e use-o: o chefe surge à sua frente depois de 3 segundos.

### Barra de ação (HUD)
`Vigor ||||||||  Tox ||||  | Runa da Brasa | Óleo 32 (!) Medalhão vibra: 3`

---

## As 6 escolas (classes)

| Escola | Estilo | Passiva | Bônus do conjunto completo | Emblema (receitas) |
|---|---|---|---|---|
| **Corvo** | Mestres das Runas | Vigor máx. 150, Vigor regenera +50%, runas +50% de dano e duram mais | Regeneração de Vigor dobrada | Fragmento de Ametista |
| **Javali** | Guardiões de Ferro | +4 corações, Resistência I, armadura mais pesada | Resistência II | Couro |
| **Lince** | Duelistas Velozes | Velocidade I, Salto I, 25% de crítico (dano dobrado) | Crítico 35% | Pé de Coelho |
| **Escorpião** | Lâminas Venenosas | Golpes envenenam, imune a veneno, bombas +50% de dano | Veneno nível II | Olho de Aranha |
| **Coruja** | Alquimistas da Noite | Elixires duram 2x, Toxicidade máx. 150, Visão Noturna | Toxicidade cai 2x mais rápido | Pena |
| **Cervo** | Rastreadores | +30% de dano contra monstros, medalhão com alcance de 32 blocos | +50% contra monstros | Osso |

Cada escola tem **capacete, peitoral, calças, botas, espada de aço, espada de prata e medalhão**
próprios. Para trocar de escola, beba o **Elixir da Mutação**.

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

**Habilidades dos chefes**
- **Guardião do Bosque**: invoca Lobos Sombrios, prende os jogadores com raízes e se cura abaixo de 50% da vida.
- **Vampiro Ancestral**: teleporta-se às suas costas, invoca morcegos e, ferido, drena a vida de todos ao redor.
- **Dragão Ancião**: voa, cospe fogo em linha, lança rajadas de bolas de fogo e empurra tudo com as asas.
- **Rainha da Cripta**: invoca aranhas e cospe teias que prendem (os blocos de teia somem sozinhos).

Os chefes deixam **Troféus** e **Mutágenos**. O troféu dá um bônus quando fica na **mão secundária**.

O **Bestiário** do Diário mostra cada criatura. A história, os atributos e as **fraquezas**
(óleo, bomba e runa) só aparecem depois que você abate a primeira.

---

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
| Ferramentas | Diário do Caçador, Medalhões (6) |
| Blocos | Minério de Prata, Bancada de Alquimia |

### Receitas principais
- **Lingote de Prata**: funda Prata Bruta na fornalha.
- **Bancada de Alquimia**: `Garrafa | Suporte de Poções | Garrafa` / `Tábua x3` / `Tábua | _ | Tábua`.
- **Espadas do Caçador**: na diagonal, 2 lingotes (de ferro ou de prata) + graveto.
- **Espadas de escola**: espada do caçador + 2 emblemas + diamante (aço) ou + 2 lingotes de prata (prata).
- **Armaduras de escola**: ferro, couro e o emblema da escola (o livro de receitas mostra o formato).
- **Medalhão**: corrente em cima, lingote + emblema + lingote no meio, lingote embaixo.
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

Os modelos 3D, as texturas, os ícones, as entidades, as regras de spawn, os loots, as receitas e
os pacotes `.mcaddon` são todos recriados.

---

## Observações
- Os monstros usam a categoria de população `monster`: só aparecem fora do modo **Pacífico**.
- Para testar rápido no criativo, use os ovos de invocação (*Invocar ...*) ou comandos como
  `/summon sp:grifo` e `/give @s sp:ritual_dragao`.
- Os sons dos monstros reaproveitam sons do próprio Minecraft, então o addon não traz arquivos de áudio.
