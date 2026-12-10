// Livro do Caçador: manual ilustrado do addon (capítulos, símbolos e receitas com ícones)
import { ActionFormData } from "@minecraft/server-ui";
import { ilus } from "./ilustracoes.js";
import { DADOS } from "./dados.js";
import { dosesMax } from "./meditacao.js";
import { st } from "./estado.js";

const BLOCOS = { "sp:quadro_avisos": "Quadro de Avisos", "sp:bancada_alquimia": "Bancada de Alquimia", "sp:minerio_prata": "Minério de Prata" };
const LETRA_COR = ["§e", "§b", "§a", "§d", "§6", "§c", "§9"];

function nome(id) {
  return DADOS.nomes[id] || BLOCOS[id] || DADOS.vanilla[id] || id;
}
function icone(id) {
  return DADOS.icones[id];
}

/** Botão com ícone (o ícone some sem erro se a textura não existir). */
function botao(f, texto, id) {
  const ic = id ? icone(id) : undefined;
  if (ic) f.button(texto, ic);
  else f.button(texto);
}

// ---------------------------------------------------------------------------
// Capítulos de texto
// ---------------------------------------------------------------------------

const CAPITULOS = [
  {
    titulo: "I. Primeiros Passos",
    icone: "sp:diario",
    paginas: [
      "§l§4☠ Bem-vindo, caçador ☠§r\n\n" +
        "Você sobreviveu à Prova das Mutações. Seu sangue não é mais humano: agora você caça os monstros que assombram o mundo.\n\n" +
        "§6► Ao entrar no mundo§f você escolhe uma das §l8 escolas§r§f. Você recebe:\n" +
        "§7 • §fColar da escola\n§7 • §fEspada de aço e espada de prata da escola\n§7 • §fArmadura completa (já vestida)\n" +
        "§7 • §fGravura de Runas, elixires, óleo, bombas e florins\n\n" +
        "Depois você desperta na §lfortaleza§r da escola, que vira seu ponto de renascimento.",
      "§l§6★ As duas espadas ★§r\n\n" +
        "§f⚔ §lPrata§r§f: use contra §cmonstros§f. Causa +60% de dano (+2).\n" +
        "§7⚔ §lAço§r§f: use contra pessoas, animais e criaturas comuns.\n\n" +
        "§cEspectros e vampiros§f recebem só §lmetade§r§f do dano de lâminas que não são de prata.\n\n" +
        "§6► O colar vibra§f quando há monstros por perto. Use o colar para ver quais monstros estão próximos e a que distância.",
      "§l§6★ O Diário ★§r\n\n" +
        "O §6Diário do Caçador§f guarda tudo o que você precisa:\n" +
        "§7 • §fFicha (nível, vigor, toxicidade, florins)\n§7 • §fMinha Escola e viagem até a fortaleza\n" +
        "§7 • §fBestiário\n§7 • §fQuadro de Contratos\n§7 • §fMercador\n§7 • §fMeditar\n§7 • §fMapa de fortalezas e povoados\n\n" +
        "§e► Dica: §fagache e use o Diário para §lmeditar§r§f na hora.",
    ],
  },
  {
    titulo: "III. Combate, Óleos e Bombas",
    icone: "sp:espada_prata",
    paginas: [
      "§l§6★ Óleos de lâmina ★§r\n\n" +
        "Cada óleo dá §a+50% de dano§f contra uma categoria de monstro por §l40 golpes§r§f.\n\n" +
        "§7Como usar:§f segure o óleo e use. O óleo ativo e as cargas aparecem na barra de ação.\n\n" +
        "Veja no capítulo §lMonstros§r qual óleo serve contra cada categoria.",
      "§l§6★ Bombas ★§r\n\nArremesse como bola de neve. Elas não quebram blocos.\n\n" +
        "§f◆ Poeira de Prata: §7dano extra em espectros e amaldiçoados\n" +
        "§c◆ Incendiária: §7coloca fogo nos inimigos\n" +
        "§b◆ de Geada: §7congela (lentidão forte)\n" +
        "§8◆ de Estilhaços: §7dano em área\n\n" +
        "§2Escola da Víbora: §fbombas causam +50% de dano.",
      "§l§6★ Contratos e florins ★§r\n\n" +
        "Aceite caçadas no §lQuadro de Avisos§r§f dos povoados, com o mestre da fortaleza ou pelo Diário.\n\n" +
        "Ao concluir, você recebe §eflorins§f na hora. Os contratos mudam a cada dia do jogo.\n\n" +
        "Monstros também deixam florins e partes que servem para a alquimia.",
    ],
  },
  {
    titulo: "IV. Runas e Vigor",
    icone: "sp:gravura_runas",
    paginas: [
      "§l§b★ Gravura de Runas ★§r\n\nCom a Gravura na mão:\n" +
        "§f► §lUsar§r§f: lança a runa selecionada\n§f► §lAgachar + usar§r§f: troca de runa\n\n" +
        "Cada runa gasta §bVigor§f, que se recupera sozinho com o tempo.\n\n" +
        "§3Escola do Grifo:§f vigor máximo 150, recupera mais rápido e as runas ficam mais fortes.",
      "§l§b★ As cinco runas ★§r\n\n" +
        DADOS.runas.map((r) => `§b◆ §l${r.nome}§r\n§7${r.desc || ""}`).join("\n\n"),
    ],
  },
  {
    titulo: "V. Alquimia e Meditação",
    icone: "sp:elixir_seiva",
    paginas: [
      "§l§a★ Toxicidade ★§r\n\n" +
        "Cada elixir aumenta a §aToxicidade§f. Acima do limite vem a §coverdose§f (náusea e veneno).\n" +
        "A toxicidade cai sozinha com o tempo ou com o §lAntídoto§r§f.\n\n" +
        "§6Escola da Mantícora:§f elixires duram o dobro e o limite de toxicidade é 150.\n" +
        "§7Escola do Lobo:§f elixires duram 25% a mais.",
      "§l§a★ Elixires ★§r\n\n" +
        Object.values(DADOS.elixires)
          .map((e) => `§a◆ §l${e.nome}§r §7(tox ${e.tox})\n§f${e.desc}`)
          .join("\n"),
      "§l§d★ Meditação ★§r\n\n" +
        "§f► Agache e use o §6Diário§f\n► ou agache e use uma §cfogueira§f com a mão vazia\n► ou escolha §lMeditar§r§f no Diário\n\n" +
        "Ao terminar: §c♥ vida cheia§f, §bvigor cheio§f e §atoxicidade zerada§f.\n\n" +
        "§lElixires:§r§f só os que §lestão no seu inventário§r§f voltam a ter §e3 doses§f (§65 na Mantícora§f).\n" +
        "§cSe beber a última dose, ela não volta.§f Guarde sempre ao menos 1.\n\n" +
        "§7Não dá para meditar com inimigos perto, logo depois de lutar ou dentro d'água.",
    ],
  },
  {
    titulo: "VIII. Fortalezas, Povoados e Regiões",
    icone: "sp:quadro_avisos",
    paginas: [
      "§l§6★ Fortalezas ★§r\n\nAs 8 fortalezas ficam em um anel a cerca de 650 blocos do início do mundo. Cada uma tem:\n" +
        "§7 • §fmuralhas, torres e portão com o brasão\n§7 • §fsalão com forja, alquimia, livros e baús\n" +
        "§7 • §f4 bruxos da escola e o §6mestre§f\n" +
        "§7 • §fpaisagem própria em volta (dunas, neve, lava, mangue...)\n\n" +
        "§6► Mestre:§f lições, §lArsenal§r§f (compre peças da escola), contratos e \"fazer daqui meu lar\".\n" +
        "§7► Bruxos:§f conversas e conselhos sobre monstros.",
      "§l§6★ Povoados ★§r\n\nAo explorar, povoados surgem pelo mapa. O estilo depende do terreno:\n\n" +
        Object.values(DADOS.vilas).map((v) => `§6◆ §f${v.nome} §7— ${v.regiao}`).join("\n") +
        "\n\nCada povoado tem §lQuadro de Avisos§r§f (contratos), §emercador§f, carroças e casas mobiliadas.",
      "§l§6★ Moradores ★§r\n\nCada morador tem nome, ofício, casa e cama.\n\n" +
        "§7 • §fDe dia vai ao posto de trabalho (forja, forno, tear, altar, cais...)\n" +
        "§7 • §fConversa com os vizinhos e senta para descansar\n" +
        "§7 • §fÀ noite volta para casa e dorme\n" +
        "§7 • §fFoge quando monstros aparecem\n\n" +
        "§6► Fale com eles:§f boatos, conselhos e a loja do ofício (em florins).",
      "§l§6★ Terras de Ermeria ★§r\n\nO mundo não usa os biomas comuns: cada terreno virou uma região de Ermeria, " +
        "com céu, névoa, água, grama e folhas próprias.\n\n" +
        "§a◆ §fCampos de Ermeria §7— pólen de dia, vaga-lumes à noite\n" +
        "§f◆ §fBosque de Prata §7— folhas prateadas caindo\n" +
        "§2◆ §fMata Antiga §7— troncos caídos e folhas douradas\n" +
        "§8◆ §fFloresta Sombria §7— névoa, teias e esporos\n" +
        "§7◆ §fTaiga Cinzenta §7— podzol, bagas e neblina\n" +
        "§b◆ §fPinhal da Geada §7— neve fina e gelo",
      "§l§6★ Terras de Ermeria ★§r\n\n" +
        "§6◆ §fCharneca Uivante §7— pedregulhos, cascalho e vento\n" +
        "§3◆ §fPântano das Brumas §7— lama, névoa densa e vaga-lumes\n" +
        "§c◆ §fTerras Rubras §7— terra grossa, areia vermelha e poeira\n" +
        "§e◆ §fDunas de Ocre §7— pilares de arenito\n" +
        "§f◆ §fErmos Gelados §7— blocos de gelo azul\n" +
        "§a◆ §fSelva Esmeralda §7— musgo e vaga-lumes\n" +
        "§6◆ §fCânions de Ferrugem §7— rochas vermelhas e poeira\n" +
        "§3◆ §fRio de Ermeria §7— águas verde-azuladas\n\n" +
        "§7Os mares e os picos nevados continuam como antes. As regiões só aparecem em terreno novo (mundo novo ou áreas ainda não visitadas).",
      "§l§6★ Regiões ★§r\n\nAo entrar em outro tipo de terreno, o nome da região aparece na tela.\n\n" +
        "O §lMapa§r§f do Diário mostra as coordenadas das fortalezas descobertas e do povoado mais próximo.\n\n" +
        "§7Dica: ative \"Mostrar coordenadas\" nas configurações do mundo.",
    ],
  },
  {
    titulo: "IX. Caminhos de Magia",
    icone: "sp:grimorio_violeta",
    paginas: [
      "§l§d★ Dois caminhos ★§r\n\nAlém da caça, há outras formas de poder. Você pode seguir §lum§r§f deles, nunca os dois:\n\n" +
        "§d◆ Lua Violeta§f — magia da torre. Gasta §bVigor§f e cresce com estudo.\n" +
        "§5◆ Sombras§f — pacto proibido. Gasta a §cprópria vida§f e cresce com almas.\n\n" +
        "§7Nos dois: use o livro para lançar e §lagache e use§r§7 para trocar de feitiço.",
      "§l§d★ Aprendiz da Lua Violeta ★§r\n\nFale com a §5Arquimaga§f na torre: §e50 florins§f e §d8 ametistas§f.\n\n" +
        "§d1º Círculo:§f Seta Arcana, Luz da Lua\n§d2º Círculo:§f Passo Etéreo, Prisão de Cristal\n§d3º Círculo:§f Escudo Prismático, Chuva de Estrelas\n\n" +
        "Cada acerto conta como §destudo§f. Com estudo e florins, faça o exame com a Arquimaga (o 3º pede também um chefe derrotado).",
      "§l§5★ Magia das Sombras ★§r\n\nFaça o §5Tomo das Sombras§f (livro, 2 obsidianas chorosas, fungo do Nether e osso) e sele o pacto.\n\n" +
        "§51ª Marca:§f Toque Necrótico, Dardo de Sombra\n§52ª Marca:§f Névoa Sombria, Passo do Corvo\n§53ª Marca:§f Pacto de Sangue, Colheita de Almas\n\n" +
        "Cada monstro abatido dá uma §5alma§f (chefes dão 10). 40 almas: 2ª Marca. 120 almas e a alma de um chefe: 3ª Marca.",
      "§l§c★ Corrupção ★§r\n\nCada feitiço sombrio deixa Corrupção (mostrada no Diário). Quanto mais alta, mais fortes os feitiços, e mais alto o preço:\n\n" +
        "§740%+§f as magas recusam você\n§750%+§f almas rondam você\n§780%+§f as sombras sussurram e escurecem a vista\n§7100%§f o pacto cobra: definhar e escuridão\n\n" +
        "Ela baixa devagar sem usar magia, ou de uma vez com a Arquimaga (§e60 florins§f).",
    ],
  },
  {
    titulo: "X. Símbolos da Tela",
    icone: "sp:colar_lince",
    paginas: [
      "§l§6★ Barra de ação ★§r\n\n" +
        "§bVigor ||||||||§f  energia para as runas\n" +
        "§aTox ||||§f  toxicidade (fica §cvermelha§f na overdose)\n" +
        "§f| Runa da Brasa§f  runa selecionada (com a Gravura na mão)\n" +
        "§6| Óleo 32§f  golpes restantes do óleo\n" +
        "§c§l(!) Colar vibra: 3§r§f  monstros perto\n\n" +
        "§e§lEsquiva!§r§f  Escola do Gato desviou de um golpe\n" +
        "§6Contrato: Carniçal 2/6§f  progresso do contrato",
      "§l§6★ Cores do livro ★§r\n\n" +
        "§c■ §fmonstros e perigo\n§a■ §falquimia e cura\n§b■ §frunas e vigor\n§6■ §fescolas, florins e contratos\n" +
        "§d■ §fmeditação e mutações\n§4■ §fchefes\n\n" +
        "§7Nas receitas, cada letra colorida é um ingrediente. A legenda e os botões com ícone mostram qual é.",
    ],
  },
];

// ---------------------------------------------------------------------------
// Navegação
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function abrirLivro(p) {
  const f = new ActionFormData()
    .title(ilus("§l§0Livro do Caçador", "abertura"))
    .body("§o\"Conheça o monstro antes de sacar a lâmina.\"§r\n\n§7Escolha um capítulo:");
  /** @type {[string, string, () => any][]} */
  const itens = [
    ["I. Primeiros Passos", "sp:diario", () => capitulo(p, CAPITULOS[0])],
    ["II. As Oito Escolas", "sp:colar_lobo", () => escolas(p)],
    ["III. Combate, Óleos e Bombas", "sp:espada_prata", () => capitulo(p, CAPITULOS[1])],
    ["IV. Runas e Vigor", "sp:gravura_runas", () => capitulo(p, CAPITULOS[2])],
    ["V. Alquimia e Meditação", "sp:elixir_seiva", () => capitulo(p, CAPITULOS[3])],
    ["VI. Receitas", "sp:bancada_alquimia", () => receitas(p)],
    ["VII. Monstros e Fraquezas", "sp:oleo_vampirico", () => monstros(p)],
    ["VIII. Fortalezas e Povoados", "sp:quadro_avisos", () => capitulo(p, CAPITULOS[4])],
    ["IX. Caminhos de Magia", "sp:grimorio_violeta", () => capitulo(p, CAPITULOS[5])],
    ["X. Símbolos da Tela", "sp:colar_lince", () => capitulo(p, CAPITULOS[6])],
  ];
  for (const [t, ic] of itens) botao(f, "§l" + t, ic);
  f.button("Fechar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined || r.selection >= itens.length) return;
  return itens[r.selection][2]();
}

// ilustração de cada capítulo (primeira página) e das páginas especiais
const ILUS_CAP = { I: "cap_passos", III: "cap_combate", IV: "cap_runas", V: "cap_alquimia", VIII: "cap_fortalezas", IX: "cap_magia" };

function ilusPagina(cap, pag) {
  if (cap.paginas[pag].includes("Terras de Ermeria")) return "terras";
  if (pag > 0) return "";
  return ILUS_CAP[cap.titulo.split(".")[0]] || "";
}

/** @param {import("@minecraft/server").Player} p */
async function capitulo(p, cap, pag = 0) {
  const n = cap.paginas.length;
  const f = new ActionFormData().title(ilus(`${cap.titulo} §8(${pag + 1}/${n})`, ilusPagina(cap, pag))).body(cap.paginas[pag]);
  const acoes = [];
  if (pag < n - 1) {
    f.button("Próxima página ►");
    acoes.push(() => capitulo(p, cap, pag + 1));
  }
  if (pag > 0) {
    f.button("◄ Página anterior");
    acoes.push(() => capitulo(p, cap, pag - 1));
  }
  f.button("Índice");
  acoes.push(() => abrirLivro(p));
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  return acoes[r.selection]();
}

// ---------------------------------------------------------------------------
// Escolas
// ---------------------------------------------------------------------------

const PECAS = ["colar", "espada_aco", "espada_prata", "capacete", "peitoral", "calcas", "botas"];

/** @param {import("@minecraft/server").Player} p */
async function escolas(p) {
  const f = new ActionFormData().title(ilus("II. As Oito Escolas", "cap_escolas")).body("§7Cada escola tem estilo, passiva, fortaleza, mestre e equipamento próprios.");
  for (const id of DADOS.ordemEscolas) botao(f, `§l${DADOS.escolas[id].nome}§r\n§8${DADOS.escolas[id].titulo}`, "sp:colar_" + id);
  f.button("Índice");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= DADOS.ordemEscolas.length) return abrirLivro(p);
  return escola(p, DADOS.ordemEscolas[r.selection]);
}

/** @param {import("@minecraft/server").Player} p */
async function escola(p, id) {
  const e = DADOS.escolas[id];
  const f = new ActionFormData()
    .title(ilus(e.nome, "e_" + id))
    .body(
      `§l${e.titulo}§r\n§o"${e.lema}"§r\n\n${e.descricao}\n\n§e★ Passiva: §f${e.passiva}\n§b★ ${e.conjunto}\n\n` +
        `§6♜ Fortaleza: §f${e.fortaleza.nome}\n§6☺ Mestre: §f${e.mestre}\n§7◆ Emblema das receitas: §f${e.emblema_nome}\n\n` +
        "§7Toque numa peça para ver a receita:",
    );
  for (const peca of PECAS) botao(f, nome(`sp:${peca}_${id}`), `sp:${peca}_${id}`);
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= PECAS.length) return escolas(p);
  return receita(p, `sp:${PECAS[r.selection]}_${id}`, () => escola(p, id));
}

// ---------------------------------------------------------------------------
// Receitas
// ---------------------------------------------------------------------------

/** @type {[string, string, (id: string) => boolean][]} */
const GRUPOS = [
  ["Ferramentas e blocos", "sp:diario", (id) => !/(elixir|antidoto|oleo|bomba|ritual|espada|capacete|peitoral|calcas|botas|colar)/.test(id)],
  ["Espadas do caçador", "sp:espada_prata", (id) => /^sp:espada_(aco|prata)$/.test(id)],
  ["Equipamento das escolas", "sp:peitoral_lobo", (id) => /(espada_.*_|capacete|peitoral|calcas|botas|colar)/.test(id)],
  ["Elixires", "sp:elixir_seiva", (id) => /(elixir|antidoto)/.test(id)],
  ["Óleos de lâmina", "sp:oleo_necrofago", (id) => id.includes("oleo")],
  ["Bombas", "sp:bomba_prata", (id) => id.includes("bomba")],
  ["Rituais de chefes", "sp:ritual_dragao", (id) => id.includes("ritual")],
];

/** @param {import("@minecraft/server").Player} p */
async function receitas(p) {
  const f = new ActionFormData()
    .title(ilus("VI. Receitas", "cap_receitas"))
    .body(
      "§7Onde criar:\n§f► §lMesa de Trabalho§r§f: equipamentos e ferramentas\n" +
        "§a► §lBancada de Alquimia§r§f: elixires, óleos, bombas e rituais\n§6► §lFornalha§r§f: Prata Bruta → Lingote de Prata",
    );
  for (const [t, ic] of GRUPOS) botao(f, t, ic);
  f.button("Índice");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= GRUPOS.length) return abrirLivro(p);
  return grupo(p, r.selection);
}

/** @param {import("@minecraft/server").Player} p */
async function grupo(p, gi, ordemEscola = "") {
  const [titulo, , filtro] = GRUPOS[gi];
  let lista = DADOS.receitas.filter((r) => filtro(r.res));
  // equipamento das escolas: primeiro escolhe a escola
  if (gi === 2 && !ordemEscola) {
    const f = new ActionFormData().title(titulo).body("§7Escolha a escola:");
    for (const id of DADOS.ordemEscolas) botao(f, DADOS.escolas[id].nome, "sp:colar_" + id);
    f.button("Voltar");
    const r = await f.show(p);
    if (r.canceled || r.selection === undefined) return;
    if (r.selection >= DADOS.ordemEscolas.length) return receitas(p);
    return grupo(p, gi, DADOS.ordemEscolas[r.selection]);
  }
  if (ordemEscola) lista = lista.filter((r) => r.res.endsWith("_" + ordemEscola));
  const f = new ActionFormData().title(titulo).body(`§7${lista.length} receita(s). Toque para ver.`);
  for (const r of lista) botao(f, `${nome(r.res)}${r.n > 1 ? " §8x" + r.n : ""}`, r.res);
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= lista.length) return ordemEscola ? grupo(p, gi) : receitas(p);
  return receita(p, lista[r.selection].res, () => grupo(p, gi, ordemEscola));
}

function ondeObter(id) {
  if (id === "sp:prata_bruta") return "Minere o §fMinério de Prata§7 (subsolo, Y -48 a 48).";
  if (id === "sp:lingote_prata") return "Funda Prata Bruta na fornalha ou compre com o mercador.";
  if (id === "sp:mutageno") return "Cai dos chefes; também é vendido pelo mercador.";
  if (DADOS.partes[id]) {
    const cat = DADOS.categorias[DADOS.partes[id]];
    return `Cai de monstros da categoria §f${cat.nome}§7.`;
  }
  if (id.startsWith("sp:trofeu")) return "Cai do chefe correspondente.";
  if (id.startsWith("minecraft:")) return "Item comum do Minecraft.";
  return "";
}

/** @param {import("@minecraft/server").Player} p */
async function receita(p, res, voltar) {
  const rs = DADOS.receitas.filter((r) => r.res === res);
  if (rs.length === 0) {
    await new ActionFormData().title(nome(res)).body(`§7${ondeObter(res) || "Este item não tem receita."}`).button("Voltar").show(p);
    return voltar();
  }
  const r = rs[0];
  const local = r.tipo === "forno" ? "§6Fornalha" : r.bancada === "alquimia" ? "§aBancada de Alquimia" : "§fMesa de Trabalho";
  let corpo = `§l${nome(r.res)}§r${r.n > 1 ? " §7x" + r.n : ""}\n§7Onde: ${local}\n\n`;
  /** @type {string[]} */
  let ingredientes = [];
  if (r.tipo === "formato") {
    const letras = Object.keys(r.chave);
    const cor = (l) => LETRA_COR[letras.indexOf(l) % LETRA_COR.length];
    for (const linha of r.padrao) {
      corpo += "   " + [...linha.padEnd(3, " ")].map((c) => (c === " " ? "§8[  ]" : `§8[${cor(c)}§l${c}§r§8]`)).join(" ") + "\n";
    }
    corpo += "\n";
    for (const l of letras) corpo += `${cor(l)}§l${l}§r§f = ${nome(r.chave[l])}\n`;
    ingredientes = letras.map((l) => r.chave[l]);
  } else {
    const cont = {};
    for (const i of r.ing) cont[i] = (cont[i] || 0) + 1;
    corpo += r.tipo === "forno" ? "§fColoque na fornalha:\n" : "§fIngredientes (em qualquer posição):\n";
    for (const i in cont) corpo += `§a◆ §f${nome(i)}${cont[i] > 1 ? " §7x" + cont[i] : ""}\n`;
    ingredientes = Object.keys(cont);
  }
  if (DADOS.elixires[r.res]) {
    const e = DADOS.elixires[r.res];
    corpo += `\n§aEfeito: §f${e.desc}\n§aToxicidade: §f${e.tox}`;
    if (e.especial !== "mutacao") corpo += `\n§dMeditação: §frepõe até ${dosesMax(st(p))} doses se você tiver pelo menos 1.`;
  }
  corpo += "\n\n§7Toque num ingrediente para ver de onde ele vem:";
  const f = new ActionFormData().title(nome(r.res)).body(corpo);
  for (const i of ingredientes) botao(f, nome(i), i);
  f.button("Voltar");
  const sel = await f.show(p);
  if (sel.canceled || sel.selection === undefined) return;
  if (sel.selection >= ingredientes.length) return voltar();
  const ing = ingredientes[sel.selection];
  if (DADOS.receitas.some((x) => x.res === ing)) return receita(p, ing, () => receita(p, res, voltar));
  await new ActionFormData().title(nome(ing)).body(`§7${ondeObter(ing)}`).button("Voltar").show(p);
  return receita(p, res, voltar);
}

// ---------------------------------------------------------------------------
// Monstros
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
async function monstros(p) {
  const cats = Object.keys(DADOS.categorias);
  const f = new ActionFormData().title(ilus("VII. Monstros e Fraquezas", "cap_monstros")).body("§7Cada categoria tem um óleo, uma bomba e uma runa que funcionam melhor.");
  for (const c of cats) botao(f, `§l${DADOS.categorias[c].nome}`, "sp:oleo_" + c);
  f.button("Índice");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= cats.length) return abrirLivro(p);
  const cid = cats[r.selection];
  const c = DADOS.categorias[cid];
  const runa = DADOS.runas.find((x) => x.id === c.runa);
  const ms = Object.values(DADOS.monstros).filter((m) => m.cat === cid);
  const corpo =
    `${c.desc}\n\n§a◆ Óleo: §f${nome("sp:oleo_" + cid)}\n§c◆ Bomba: §f${nome("sp:" + c.bomba)}\n§b◆ Runa: §f${runa ? runa.nome : "-"}\n\n` +
    ms.map((m) => `${m.chefe ? "§4☠ " : "§c• "}§l${m.nome}§r\n§7  ${m.habitat}`).join("\n");
  const capa = ms.find((m) => !m.chefe) || ms[0];
  await new ActionFormData().title(ilus(c.nome, capa ? "m_" + capa.id : "")).body(corpo).button("Voltar").show(p);
  return monstros(p);
}
