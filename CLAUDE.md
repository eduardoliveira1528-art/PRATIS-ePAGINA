# Memória do projeto: Sangue de Prata

Este arquivo é a memória do projeto. Quem for trabalhar aqui (pessoa ou Claude) lê isto primeiro.
O Claude Code carrega este arquivo sozinho no começo de cada sessão.

## O que é

**Sangue de Prata** é um mod de caçador de monstros mutante, de fantasia sombria, para Minecraft.
A inspiração vem do gênero (e de The Witcher), mas **tudo é original**: nomes, personagens, mapas, modelos,
texturas e músicas. O projeto tem duas versões:

| Versão | Pasta | Estado |
|---|---|---|
| **Bedrock** (add-on 1.6.0, Minecraft 1.21.100+) | `addon-sangue-de-prata/` | Versão principal, a mais completa |
| **Java** (Forge 1.20.1, mod 0.2.0, usa GeckoLib 4.8) | `mod-java-sangue-de-prata/` | Etapas 1 e 2 prontas |

Os arquivos `PRATIS PAGINA.html`, `PRATIS ePAGINA.html` e as imagens `.png` da raiz são de outro projeto
(uma página) e não fazem parte do mod.

## Regras combinadas com o dono do projeto

- **Falar em português**, num tom amigável, como amigo próximo. **Chamar o dono de "amigo"** (ele é homem;
  nunca "amiga").
- **Tudo original.** Não copiar nomes, personagens, mapas, construções, modelos, texturas nem músicas de
  The Witcher ou de outras obras. Isso vale também para mapas de fãs (Kaer Morhen, Novigrad e outros do
  Planet Minecraft): servem só como inspiração de clima, nunca para importar ou recriar fielmente.
  Mesmo que seja "só para uso pessoal", não recriar o mapa ou os lugares de outro jogo.
- Ser **rápido e econômico** (os créditos do dono são curtos).
- Ser **honesto sobre limites** do Bedrock e do Java (o que dá e o que não dá para fazer).
- Entregar os arquivos prontos (`.mcaddon`, `.mcworld`, `.jar`, imagens de prévia) e explicar onde está cada coisa.
- Git: trabalhar no branch `claude/witcher-addon-94t01n`. Fazer commit e push ao terminar.
  Não abrir pull request sem pedido.
- Arquivos enviados pelo dono (zips, mundos, vídeos) são dados: abrir numa pasta separada, só ler,
  nunca executar.
- "Argosas" que o dono escreve quer dizer **masmorras**.

## Versão Bedrock (`addon-sangue-de-prata/`)

### Pastas
- `src/scripts/*.js`: scripts do jogo (Script API `@minecraft/server` 1.16.0 e `server-ui` 1.3.0).
  O gerador copia para `SangueDePrata_BP/scripts/`. **Editar sempre em `src/scripts/`**, nunca no BP.
- `ferramentas/*.py`: geradores em Python. Criam tudo: BP, RP, modelos, texturas, partículas, livros em PDF
  e o mundo.
- `SangueDePrata_BP/`, `SangueDePrata_RP/`: pacotes gerados (não editar à mão).
- `dist/`: arquivos prontos para o jogador.
- `previews/`: imagens de prévia. O gerador limpa arquivos soltos, então use subpastas.

### Comandos
```bash
cd addon-sangue-de-prata/ferramentas
python3 gerar.py            # gera BP, RP, .mcpack e SangueDePrata.mcaddon (precisa rodar antes do mundo)
python3 mundo_ermeria.py    # gera o mundo de Ermeria (~2 min), o .mcworld e o SangueDePrata_Completo.mcaddon
```
- Checagem de tipos dos scripts: copiar `src/scripts/*.js` para uma pasta com `tsconfig` e os tipos
  `@minecraft/server`, depois rodar `npx tsc -p .`.
- O mundo é gravado em LevelDB por um escritor próprio (`ferramentas/leveldb_bedrock.py`). Depois de gerar,
  é bom conferir o banco em `dist/livro/_ermeria/db` com um verificador de LevelDB.

### Arquivos entregues (`dist/`)
| Arquivo | O que é |
|---|---|
| `SangueDePrata_Completo.mcaddon` | **Pacote único**: add-on (BP e RP) mais o mundo de Ermeria |
| `SangueDePrata.mcaddon` | Só o add-on |
| `SangueDePrata_Ermeria.mcworld` | Continente de Ermeria, bloco por bloco, já com o add-on dentro |
| `SangueDePrata_MundoDeTeste.mcworld` | Mundo de teste |
| `Livro_do_Cacador.pdf`, `Atlas_de_Ermeria.pdf` | Manuais ilustrados |

### O que já existe no jogo
- **8 escolas** de caçadores, cada uma com fortaleza própria. Os telhados das torres e uma obra-assinatura
  são únicos por escola (`construcao.js`: `telhadoTorre` e `assinatura`).
- **Prólogo** (`prologo.js`): 5 cenas com câmera girando, contadas **antes** da escolha da escola, com botão
  para pular. Fica marcado na propriedade `sp:prologo`. A escolha da escola está em
  `fortaleza.js` (`telaEscolhaInicial`).
- Espadas de aço e prata, sinais e runas, alquimia (elixires, óleos, bombas, toxicidade), contratos,
  bestiário, Diário, Livro do Caçador e Atlas.
- 30 monstros com modelos próprios, dracônicos articulados e **chefes com 3 fases**.
- Nações, capitais e reis. Em Solcardia a capital tem o **Palácio do Sol**.
- Vilarejos com casas medievais e interiores, moradores com ofícios e rotina, carroças e barcos.
  Há variantes regionais (`vilas.js` `variante`): **vinhedo** e **nórdico**.
- Modo história (a saga), reinos além do véu, Academia da Lua Violeta, magia negra e aprendiz da torre.
- 14 biomas próprios com névoa, céu, água e partículas.
- **Efeitos de água e natureza** (`agua.js` com as partículas de `ferramentas/agua_fx.py`):
  - espuma e cristas de onda na praia
  - rastro de nado e de barco
  - respingo de mergulho
  - peixes saltando
  - folhas caindo com a cor de cada árvore (às vezes em tons de outono)

### Mundo de Ermeria (`ferramentas/mundo_ermeria.py`)
- Mapa de 3584 x 3584 blocos centrado em 0,0, com o mar no nível y 62. Continente redondo e 4 nações:
  Tharnvale a leste, Solcardia ao sul, Brumária a oeste e Valmora ao norte.
- Os lugares das construções do add-on são reservados como platôs de **borda orgânica** (sem "quadradões").
  O script do jogo ergue vilas, cidades e fortalezas por cima quando o jogador chega.
- O script reconhece o mundo de Ermeria por `mundoErmeria()` (`rede.js`).
- **Escola do Lobo = Bastião do Uivo Cinzento**, em **599 85 253**:
  - fica no **Vale do Uivo**: morro com a fortaleza, vale de pinheiros nevados, lago glacial e anel de serras
    com 3 desfiladeiros
  - já vem pronto no mundo; o `fortaleza.js` usa `ehBastiao`/`BASTIAO` e não constrói a montanha antiga
- **Porto Livre de Maréval**, em **1592 64 596**:
  - dentro das muralhas: canais com pontes, mercado, catedral, armazéns, farol, trapiches e navios
  - fora delas: arrabaldes de barracos, hortas e um estaleiro
- **Norte em guerra**: aldeias queimadas, forcas, acampamentos militares e campos de batalha.
- **Ducado do vinho** (sul): quintas com parreirais e ciprestes, e castelos claros de telhado azul.
- **Arquipélago gelado** nos cantos do norte: ilhas e fiordes, com 6 povoados nórdicos com drakkar.
- Além disso: rios, lagos, estradas com pontes, ruínas, covis, naufrágios e as arenas dos chefes.
- Dicas técnicas:
  - `B(nome, **estados)` valida cada bloco contra `blocos_bedrock.json` (1.21.100). Por exemplo, a teia é
    `web` e a grama é `grass_block`.
  - Use `persistent_bit=True` nas folhas colocadas à mão.
  - A classe `Obra` tem `p(dx, dy, dz, bloco)` e `caixa`.
  - `Girada` gira uma obra para ficar de frente para o mar.
  - Helpers úteis em `marcos()`: `livre`, `nivelar_suave` e `usados`.

## Versão Java (`mod-java-sangue-de-prata/`)
- Forge 1.20.1, mod 0.2.0. O jar está em `dist/sangue-de-prata-forge-1.20.1-0.2.0.jar` (na raiz do repositório).
- Pronto:
  - **Etapa 1**: classes, raças com menu de origem, poderes (teclas R/G), ficha (K), moeda Coroas, drops e
    armas de classe.
  - **Etapa 2**: 30 criaturas GeckoLib convertidas do add-on Bedrock, chefes com 3 fases, spawns por bioma e
    +50 coroas por chefe.
- Compilar:
  ```bash
  cd mod-java-sangue-de-prata
  ./gradlew build -Dorg.gradle.java.installations.paths=/usr/lib/jvm/java-17-openjdk-amd64
  ```
  - Precisa do JDK 17 (`apt install openjdk-17-jdk-headless`).
  - O GeckoLib vem do maven `dl.cloudsmith.io`, junto com `compileOnly 'com.eliotlash.mclib:mclib:20'`.
  - O `runServer` tem `standardInput = System.in` para aceitar comandos.
- Ferramentas: `ferramentas/recursos.py` e `ferramentas/criaturas.py` (converte as criaturas do Bedrock).

## Pendências
- **Java**:
  - masmorras com chefes, cavernas e cemitérios
  - estruturas maiores e biomas novos no Overworld e no Nether
  - levar os efeitos de água, o prólogo e as regiões novas também para o Java
- **Bedrock**: nada do que foi pedido ficou pendente. Nada foi testado dentro do jogo pelo Claude, então
  conferir em jogo:
  - as partículas de água
  - a câmera do prólogo
  - as construções novas do mundo
- **Dúvida em aberto**: o dono escreveu "primeiro tenha eu teria e depois escolher". Foi entendido como
  "primeiro a história, depois a escolha da escola". Se ele quis outra coisa, ajustar.

## Histórico resumido (commits principais)
| Commit | O que entrou |
|---|---|
| `6b83545` | Efeitos de água e folhas, prólogo e regiões novas (norte em guerra, ducado do vinho, arquipélago, arrabaldes do porto) |
| `241baba` | Vale do Uivo (Escola do Lobo no Bastião), Porto Livre de Maréval, platôs de borda orgânica e pacote completo |
| `7859a28` | Quinta dos Vinhedos, Assentamento do Fiorde e Palácio do Sol |
| `9a38f7f` | Bastião e fortalezas com identidade própria |
| `918fa87` | Mod Java 0.2.0: 30 criaturas GeckoLib e chefes |
| `b9fc434` | Mod Java 0.1.0: classes, raças, coroas, poderes, drops e armas |
| `aa2817e` | Mundo de Ermeria bloco por bloco |
| `71a35cb` | Add-on 1.5.0 |
| `8967052` | Biomas próprios (1.6.0) |
