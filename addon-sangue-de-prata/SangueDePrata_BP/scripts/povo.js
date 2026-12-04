// Moradores de Ermeria: identidade, rotina diária, conversas, saudações, medo e comércio.
//
// O corpo (modelo, roupas, animações) vem do pacote de recursos; aqui fica o "juízo" de cada morador.
// Cada um tem nome, ofício, temperamento, casa, cama e lugar de trabalho. As horas do dia decidem
// para onde ele vai; para andar até lá, o script põe um marco invisível (sp:destino_k) no destino
// e o morador segue até ele com o próprio sistema de caminhos do jogo (abrindo portas).
import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DADOS } from "./dados.js";
import { chao } from "./construcao.js";
import { nacaoDe } from "./rede.js";
import { dist, contarItem, removerItem, darItem } from "./util.js";

const TIPO = "sp:aldeao";
const N_CANAIS = 16;

export const OFICIOS = ["campones", "taverneiro", "ferreiro", "padeiro", "herbalista", "escriba", "tecela", "pescador", "sacerdote", "crianca"];
const NOME_OFICIO = [
  ["Camponês", "Camponesa"], ["Taverneiro", "Taverneira"], ["Ferreiro", "Ferreira"], ["Padeiro", "Padeira"], ["Herbanário", "Herbanária"],
  ["Escriba", "Escriba"], ["Tecelão", "Tecelã"], ["Pescador", "Pescadora"], ["Irmão da Capela", "Irmã da Capela"], ["Menino", "Menina"],
];
const O = Object.fromEntries(OFICIOS.map((o, i) => [o, i]));

// nomes de uso comum no continente (nenhum personagem conhecido)
const NOMES_H = ["Aldric", "Bertolt", "Casimir", "Dagmar", "Emeric", "Florian", "Gotthard", "Hamon", "Ivo", "Jurek", "Konrad", "Lorenz", "Matthis",
  "Odo", "Pavel", "Radek", "Sigmar", "Tibor", "Ulrich", "Wendel", "Bruno", "Edmund", "Gero", "Lothar", "Milo", "Oswin", "Rupert", "Stanek",
  "Albin", "Benedek", "Cyprian", "Ditmar", "Ferenc", "Gunnar", "Hartwig", "Jaromir", "Kilian", "Leopold", "Marek", "Norbert"];
const NOMES_M = ["Adela", "Berta", "Clotilde", "Dorota", "Elsbeth", "Frida", "Gisela", "Hedwig", "Irmgard", "Jadwiga", "Klara", "Liesl", "Magda",
  "Ottilie", "Petra", "Radka", "Sabine", "Tekla", "Ursula", "Vesna", "Walburga", "Zofia", "Agnes", "Brigida", "Edda", "Hilde", "Ida",
  "Mechtild", "Rosvita", "Alma", "Benigna", "Dragana", "Eliska", "Gerda", "Helka", "Jutta", "Kunigunde", "Ludmila", "Marta", "Nadja"];
const ALCUNHAS = ["do Moinho", "da Ponte", "Pé-Ligeiro", "o Velho", "a Moça", "Três-Dedos", "das Colmeias", "Mão-Firme", "do Vau", "Barba-Ruiva",
  "do Outeiro", "Olho-Vivo", "Meia-Lua", "da Fonte", "Cabeça-Dura", "do Salgueiro", "Fala-Mansa", "da Encosta", "Bom-Garfo", "do Pomar"];

const TEMPERAMENTOS = ["alegre", "rabugento", "medroso", "curioso", "devoto", "fofoqueiro", "cansado"];
const DESC_TEMP = {
  alegre: "Sorri fácil e conhece o nome de todo mundo.", rabugento: "Reclama de tudo, mas é o primeiro a ajudar quando a coisa aperta.",
  medroso: "Olha duas vezes para cada sombra.", curioso: "Faz perguntas demais para um forasteiro.",
  devoto: "Não sai de casa sem pedir proteção à Chama Antiga.", fofoqueiro: "Sabe da vida de toda a vila — e de algumas vizinhas.",
  cansado: "Trabalha desde antes do galo e parece não dormir nunca.",
};

// ---------------------------------------------------------------------------
// falas
// ---------------------------------------------------------------------------

const SAUDA = {
  alegre: ["Bom dia, viajante!", "Que bom ver gente nova por aqui!", "Seja bem-vindo a {vila}!", "Belo dia para andar, não acha?"],
  rabugento: ["Hum. Mais um forasteiro.", "Não pise na minha horta.", "Se veio pedir comida, a taverna é ali.", "Passe, passe..."],
  medroso: ["Ah! Você me assustou.", "Essas espadas... são para monstros, não é?", "Fique longe da mata depois do sol se pôr."],
  curioso: ["De onde você vem? Do norte?", "Essa espada é de prata mesmo?", "Já viu um monstro de perto? Como é?"],
  devoto: ["Que a Chama Antiga guarde seus passos.", "Bênçãos sobre a sua estrada.", "Vá com fé, caçador."],
  fofoqueiro: ["Psiu! Sabia que o ferreiro anda de olho na padeira?", "Você é o caçador de quem todos falam?", "Chegou na hora certa, tem novidade!"],
  cansado: ["Dia longo...", "Ah, bom dia... ou boa tarde, já nem sei.", "Se for trabalho, volte amanhã."],
};
const SAUDA_NOITE = ["Boa noite. Não ande sozinho por aí.", "Já é tarde, caçador.", "Feche bem a porta esta noite."];
const SAUDA_CACADOR = ["Um caçador de prata! Agora durmo tranquilo.", "Os olhos... você é mesmo um deles.", "Ouvi dizer que vocês não sentem frio. É verdade?"];

const ASSUNTOS = [
  { a: "Esse céu não me engana: chove antes do anoitecer.", r: { alegre: "Melhor! A horta agradece.", rabugento: "Você diz isso toda semana.", padrao: "Então é bom recolher a roupa." } },
  { a: "Ouvi uivos perto do moinho outra vez.", r: { medroso: "Não diga isso! Eu passo por lá todo dia.", devoto: "Vou acender uma vela a mais hoje.", padrao: "Alguém devia chamar um caçador de prata." } },
  { a: "Os coletores de {gov} vieram de novo cobrar o dízimo.", r: { rabugento: "Cobram o grão e ainda levam as galinhas.", alegre: "Pelo menos a estrada ficou consertada.", padrao: "Este ano vai ser apertado." } },
  { a: "O preço do sal subiu outra vez.", r: { fofoqueiro: "É que o mercador anda gastando tudo na taverna.", padrao: "Vamos salgar menos carne este inverno." } },
  { a: "Viu o caçador que passou ontem? Que olhos estranhos.", r: { curioso: "Dizem que eles enxergam no escuro!", medroso: "Me deu arrepios.", padrao: "Enquanto cuidar dos monstros, que olhe como quiser." } },
  { a: "As crianças acharam pegadas enormes no barro do riacho.", r: { medroso: "Ninguém sai depois do sino hoje.", rabugento: "Deve ser a vaca do vizinho de novo.", padrao: "Vou avisar o guarda do caminho." } },
  { a: "Dizem que em {outra} a colheita foi boa.", r: { alegre: "Então vamos levar umas peças para trocar!", padrao: "Lá a terra é melhor que a nossa." } },
  { a: "Sonhei com uma menina de cabelos de cinza e olhos verdes.", r: { devoto: "Sonhos assim são avisos.", fofoqueiro: "Você e seus sonhos... conta tudo!", padrao: "Coisa estranha de sonhar." } },
  { a: "A taverna vai ter música hoje à noite.", r: { alegre: "Finalmente! Vou lavar a melhor camisa.", cansado: "Eu vou é dormir.", padrao: "Se o taverneiro não aguar a cerveja..." } },
  { a: "Os caminhos de {regiao} andam perigosos.", r: { medroso: "Eu nem saio mais da vila.", curioso: "O que será que acordou na mata?", padrao: "Só com escolta, e de dia." } },
];
const ASSUNTO_OFICIO = {
  ferreiro: ["O carvão encareceu desde o inverno.", "Um caçador pediu para eu afiar prata. Prata!", "O fole está furado de novo."],
  padeiro: ["Acabou a farinha boa; esta está cheia de joio.", "Acordei antes do galo para assar o pão de festa.", "O forno está puxando mal."],
  taverneiro: ["Ontem um caçador bebeu três canecas e nem cambaleou.", "Alguém quebrou duas cadeiras ontem.", "Chegou um barril novo do sul."],
  herbalista: ["As ervas do charco murcharam este ano.", "Achei raiz-de-lobo perto das pedras antigas.", "Febre de pântano anda pela vila."],
  escriba: ["Copiei três cartas para o senhor da terra hoje.", "Os registros dizem que esta vila tem duzentos anos.", "A tinta congelou no tinteiro."],
  tecela: ["O tear novo ficou uma beleza.", "Encomendaram um manto azul para um casamento.", "A lã deste ano veio áspera."],
  pescador: ["Os peixes sumiram desde a lua cheia.", "Vi uma sombra grande sob o barco.", "A rede rasgou num tronco afundado."],
  campones: ["As cenouras estão crescendo tortas.", "Os corvos não deixam o trigo em paz.", "A cerca do pasto caiu de novo."],
  sacerdote: ["Pouca gente veio à capela esta semana.", "O sino precisa de corda nova.", "Rezei pelos viajantes da estrada."],
  crianca: ["Eu vi um sapo do tamanho de um gato!", "Amanhã a gente brinca de caçador e monstro!", "Minha mãe disse que eu não posso ir ao riacho."],
};
const FECHOS = ["Pois é.", "Bem, voltemos ao trabalho.", "Vamos ver no que dá.", "Que os deuses ajudem.", "Depois conversamos mais.", "Hum... é verdade."];
const MEDO = ["Socorro! Um {m}!", "Corram! {m} na vila!", "Fujam para dentro de casa!", "Caçador! Ali, um {m}!"];
const BOATOS = [
  "Contam que nas ruínas a leste há um baú que ninguém consegue abrir.",
  "Um mercador jurou ter visto luzes dançando sobre o pântano.",
  "Dizem que os magos da Academia compram olhos de monstro a peso de ouro.",
  "Meu avô dizia que as estradas velhas foram feitas por gente que não era gente.",
  "Na última lua, um lobo branco foi visto rondando a montanha do norte.",
  "Ouvi que o rei manda recompensas a quem limpar as estradas de monstros.",
];

// ---------------------------------------------------------------------------
// comércio por ofício (preços em florins)
// ---------------------------------------------------------------------------

const LOJA = {
  taverneiro: [["minecraft:bread", 3, 2, "Pão da casa"], ["minecraft:cooked_beef", 2, 3, "Assado do dia"], ["minecraft:honey_bottle", 1, 3, "Hidromel"], ["minecraft:mushroom_stew", 1, 2, "Ensopado"]],
  ferreiro: [["minecraft:iron_ingot", 3, 6, "Barras de ferro"], ["minecraft:shield", 1, 10, "Escudo reforçado"], ["minecraft:shears", 1, 3, "Tesoura"], ["minecraft:iron_axe", 1, 8, "Machado"]],
  padeiro: [["minecraft:bread", 4, 2, "Pães"], ["minecraft:pumpkin_pie", 2, 3, "Tortas de abóbora"], ["minecraft:cake", 1, 6, "Bolo de festa"], ["minecraft:cookie", 8, 2, "Biscoitos"]],
  herbalista: [["minecraft:golden_carrot", 2, 5, "Raiz dourada"], ["minecraft:sweet_berries", 8, 2, "Bagas"], ["minecraft:glow_berries", 4, 3, "Bagas-de-luz"], ["minecraft:honey_bottle", 1, 3, "Mel de urze"]],
  escriba: [["minecraft:paper", 8, 2, "Papel"], ["minecraft:book", 2, 4, "Livros em branco"], ["minecraft:empty_map", 1, 5, "Mapa em branco"], ["minecraft:writable_book", 1, 4, "Caderno"]],
  tecela: [["minecraft:white_wool", 8, 3, "Lã"], ["minecraft:lead", 2, 4, "Cordas"], ["minecraft:red_carpet", 4, 2, "Tapetes"], ["minecraft:white_banner", 1, 4, "Estandarte"]],
  pescador: [["minecraft:cooked_cod", 4, 3, "Bacalhau assado"], ["minecraft:cooked_salmon", 3, 3, "Salmão"], ["minecraft:fishing_rod", 1, 5, "Vara de pescar"], ["minecraft:kelp", 8, 1, "Alga seca"]],
  campones: [["minecraft:carrot", 8, 2, "Cenouras"], ["minecraft:potato", 8, 2, "Batatas"], ["minecraft:apple", 4, 2, "Maçãs"], ["minecraft:wheat", 16, 2, "Trigo"]],
};

// blocos que cada ofício encara ao trabalhar
const POSTO = {
  ferreiro: ["anvil", "smithing_table", "blast_furnace", "grindstone"], padeiro: ["smoker", "furnace", "cake"], taverneiro: ["barrel", "brewing_stand"],
  herbalista: ["cauldron", "brewing_stand"], escriba: ["lectern", "cartography_table", "bookshelf"], tecela: ["loom"], campones: ["composter", "hay_block", "crafting_table"],
  pescador: ["barrel"], sacerdote: ["candle", "lectern"], crianca: [],
};

// horário de cada ofício: [acorda, começa, termina, dorme] em horas (0-24)
const HORARIO = {
  campones: [5, 6, 16, 21], taverneiro: [8, 9, 23.5, 24], ferreiro: [6, 7, 17, 22], padeiro: [3.5, 4, 12, 20], herbalista: [6, 8, 15, 22],
  escriba: [7, 8, 17, 23], tecela: [6, 7, 17, 21.5], pescador: [4, 5, 13, 20.5], sacerdote: [5, 5.5, 9, 21], crianca: [7, 8, 19, 20],
};

// ---------------------------------------------------------------------------
// utilidades
// ---------------------------------------------------------------------------

const sorte = (l) => l[Math.floor(Math.random() * l.length)];

function hashTexto(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return (h >>> 0) / 4294967296;
}

function hora() {
  return ((world.getTimeOfDay() / 1000 + 6) % 24 + 24) % 24;
}

function chuva(dim) {
  try {
    return dim.getWeather() !== "Clear";
  } catch (e) {
    return false;
  }
}

function yawPara(de, para) {
  return (Math.atan2(-(para.x - de.x), para.z - de.z) * 180) / Math.PI;
}

function inteiro(p) {
  return { x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) };
}

function dados(e) {
  const v = e.getDynamicProperty("sp:povo");
  if (typeof v !== "string") return undefined;
  try {
    return JSON.parse(v);
  } catch (err) {
    return undefined;
  }
}

function salvarDados(e, d) {
  e.setDynamicProperty("sp:povo", JSON.stringify(d));
}

function nomeCompleto(d) {
  return d.al ? `${d.n} ${d.al}` : d.n;
}

function oficioDe(d) {
  return NOME_OFICIO[d.o][d.v % 2];
}

function etiqueta(d) {
  return `§f${nomeCompleto(d)}\n§7${oficioDe(d)}`;
}

function preencher(txt, d) {
  const vila = d.vila || {};
  let gov = "o senhor da terra";
  try {
    const n = nacaoDe(vila.x ?? 0, vila.z ?? 0, world.getDefaultSpawnLocation());
    /** @type {any} */
    const nacoes = DADOS.nacoes;
    if (n && nacoes[n]) gov = nacoes[n].governante;
  } catch (e) {
    /* nada */
  }
  return txt
    .replaceAll("{vila}", vila.n || "nossa vila")
    .replaceAll("{regiao}", vila.r || "estas terras")
    .replaceAll("{gov}", gov)
    .replaceAll("{outra}", outraVila(vila) || "outras vilas");
}

function outraVila(vila) {
  try {
    const v = world.getDynamicProperty("sp:lista_vilas");
    if (typeof v !== "string") return undefined;
    const l = JSON.parse(v).filter((x) => x.nome !== vila.n);
    return l.length ? sorte(l).nome : undefined;
  } catch (e) {
    return undefined;
  }
}

function quebrar(txt, largura = 34) {
  const palavras = txt.split(" ");
  const linhas = [];
  let atual = "";
  for (const p of palavras) {
    if ((atual + " " + p).trim().length > largura) {
      linhas.push(atual.trim());
      atual = p;
    } else atual += " " + p;
  }
  if (atual.trim()) linhas.push(atual.trim());
  return linhas.join("\n");
}

function acao(e, n) {
  try {
    if (e.getProperty("sp:acao") !== n) e.setProperty("sp:acao", n);
  } catch (err) {
    /* entidade saindo */
  }
}

// ---------------------------------------------------------------------------
// criação
// ---------------------------------------------------------------------------

/** Cria um morador com ofício e aparência dados (ou sorteados). */
function criarMorador(dim, pos, oficio, fem, extra) {
  let e;
  try {
    e = dim.spawnEntity(TIPO, pos);
  } catch (err) {
    return undefined;
  }
  const o = O[oficio] ?? 0;
  const v = (fem ? 1 : 0) + (Math.random() < 0.5 ? 2 : 0);
  e.triggerEvent(`sp:prof_${o}`);
  e.triggerEvent(`sp:var_${v}`);
  const nomes = fem ? NOMES_M : NOMES_H;
  const d = {
    n: sorte(nomes),
    al: oficio === "crianca" ? "" : Math.random() < 0.45 ? sorte(ALCUNHAS) : "",
    o, v,
    t: sorte(TEMPERAMENTOS),
    idade: oficio === "crianca" ? 6 + Math.floor(Math.random() * 7) : 19 + Math.floor(Math.random() * 50),
    ...extra,
  };
  salvarDados(e, d);
  e.nameTag = etiqueta(d);
  return e;
}

/**
 * Povoa um conjunto de casas (infos de casaMedieval, relativas à origem).
 * @param {import("@minecraft/server").Dimension} dim
 * @param {{x:number,y:number,z:number}} origem
 * @param {any[]} casas
 * @param {{nome:string, regiao:string, tipo:string, max?:number, praca?:{x:number,z:number}, raioPraca?:number}} ctx
 */
export function povoarCasas(dim, origem, casas, ctx) {
  const abs = (r) => (r ? { x: origem.x + r.x, y: origem.y + r.y, z: origem.z + r.z } : undefined);
  const praca = ctx.praca ? { x: origem.x + ctx.praca.x, y: origem.y, z: origem.z + ctx.praca.z } : { ...origem };
  const taverna = casas.find((c) => c.papel === "taverna");
  const vila = { x: origem.x, y: origem.y, z: origem.z, n: ctx.nome, r: ctx.regiao, t: ctx.tipo, p: praca, rp: ctx.raioPraca || 5, tav: taverna ? abs(taverna.dentro) : undefined };
  const papelOficio = { taverna: "taverneiro", ferraria: "ferreiro", padaria: "padeiro", herbanaria: "herbalista", escriba: "escriba", tecela: "tecela", capela: "sacerdote", celeiro: "campones" };
  const agua = ctx.tipo === "costa" || ctx.tipo === "pantano";
  const fila = [];
  // ofícios primeiro, depois as casas comuns (com famílias)
  const ordenadas = [...casas].sort((a, b) => (papelOficio[a.papel] ? 0 : 1) - (papelOficio[b.papel] ? 0 : 1));
  for (const c of ordenadas) {
    const casa = { porta: abs(c.porta), dentro: abs(c.dentro), cama: abs(c.cama || c.dentro), trab: abs(c.trabalho || c.dentro), papel: c.papel };
    const of = papelOficio[c.papel];
    if (of) {
      const fem = of === "tecela" ? Math.random() < 0.75 : Math.random() < 0.4;
      fila.push({ of, fem, casa });
      if (c.papel === "taverna" && Math.random() < 0.6) fila.push({ of: "campones", fem: !fem, casa: { ...casa, trab: casa.dentro } });
      continue;
    }
    const fem = Math.random() < 0.5;
    fila.push({ of: agua && Math.random() < 0.5 ? "pescador" : "campones", fem, casa });
    if (Math.random() < 0.45) fila.push({ of: agua && Math.random() < 0.3 ? "pescador" : "campones", fem: !fem, casa });
    if (Math.random() < 0.45) fila.push({ of: "crianca", fem: Math.random() < 0.5, casa });
  }
  const max = Math.min(ctx.max ?? N_CANAIS, N_CANAIS);
  let k = 0;
  for (const f of fila.slice(0, max)) {
    const pos = f.casa.dentro || f.casa.porta;
    if (!pos) continue;
    criarMorador(dim, { x: pos.x + 0.5, y: pos.y, z: pos.z + 0.5 }, f.of, f.fem, { k: k++ % N_CANAIS, casa: f.casa, vila });
  }
}

// ---------------------------------------------------------------------------
// movimento por marcos
// ---------------------------------------------------------------------------

/** @type {Map<string, any>} estado volátil por morador */
const mem = new Map();

function memoria(e) {
  let m = mem.get(e.id);
  if (!m) {
    m = { fase: "", alvo: undefined, desde: system.currentTick, ultimoPasso: system.currentTick, ultimaPos: e.location, falaAte: 0, conversa: undefined,
      cooldownConversa: system.currentTick + 200 + Math.floor(Math.random() * 400), acenos: new Map(), medoAte: 0, gritou: 0, chegou: false, pausaAte: 0, emUI: false };
    mem.set(e.id, m);
  }
  return m;
}

function arLivre(dim, p) {
  try {
    const b = dim.getBlock(p);
    if (!b) return false;
    return b.isAir || b.typeId.startsWith("sp:destino_");
  } catch (err) {
    return false;
  }
}

function lugarDePe(dim, p) {
  if (arLivre(dim, p) && arLivre(dim, { x: p.x, y: p.y + 1, z: p.z })) return p;
  for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) {
    for (const dy of [0, 1, -1]) {
      const q = { x: p.x + dx, y: p.y + dy, z: p.z + dz };
      if (arLivre(dim, q) && arLivre(dim, { x: q.x, y: q.y + 1, z: q.z })) {
        try {
          const baixo = dim.getBlock({ x: q.x, y: q.y - 1, z: q.z });
          if (baixo && !baixo.isAir && !baixo.isLiquid) return q;
        } catch (err) {
          /* nada */
        }
      }
    }
  }
  return undefined;
}

function tirarMarco(e, d) {
  if (!d.m) return;
  try {
    const b = e.dimension.getBlock(d.m);
    if (b && b.typeId === `sp:destino_${d.k}`) b.setType("minecraft:air");
  } catch (err) {
    /* fora do mundo carregado */
  }
  d.m = undefined;
}

/** Manda o morador caminhar até p (bloco inteiro onde ele deve ficar de pé). */
function irPara(e, d, m, p) {
  const alvo = lugarDePe(e.dimension, inteiro(p));
  tirarMarco(e, d);
  m.alvo = alvo || inteiro(p);
  m.desde = system.currentTick;
  m.chegou = false;
  if (!alvo) {
    salvarDados(e, d);
    return;
  }
  try {
    const b = e.dimension.getBlock(alvo);
    if (b && (b.isAir || b.typeId.startsWith("sp:destino_"))) b.setType(`sp:destino_${d.k ?? 0}`);
    d.m = alvo;
  } catch (err) {
    /* nada */
  }
  salvarDados(e, d);
  acao(e, 0);
  e.triggerEvent(`sp:ir_${d.k ?? 0}`);
}

function jogadorPerto(e, r) {
  try {
    return e.dimension.getPlayers({ location: e.location, maxDistance: r }).length > 0;
  } catch (err) {
    return true;
  }
}

/** Chegou? Se ficou preso, e ninguém está olhando, dá um empurrão (teleporte). */
function acompanhar(e, d, m) {
  if (!m.alvo) return true;
  const c = { x: m.alvo.x + 0.5, y: m.alvo.y, z: m.alvo.z + 0.5 };
  const dd = dist(e.location, c);
  if (dd < 1.6 || (m.chegou && dd < 2.6)) {
    m.chegou = true;
    tirarMarco(e, d);
    salvarDados(e, d);
    e.triggerEvent("sp:parar");
    return true;
  }
  const andou = dist(e.location, m.ultimaPos) > 0.6;
  if (andou) {
    m.ultimaPos = e.location;
    m.ultimoPasso = system.currentTick;
  }
  const parado = system.currentTick - m.ultimoPasso;
  if (parado > 300 || system.currentTick - m.desde > 1800) {
    if (!jogadorPerto(e, 20) || dd > 64) {
      try {
        e.teleport(c);
      } catch (err) {
        /* nada */
      }
      m.chegou = true;
      tirarMarco(e, d);
      salvarDados(e, d);
      e.triggerEvent("sp:parar");
      return true;
    }
    if (parado > 300) {
      // tenta de novo depois de um passeio curto
      m.ultimoPasso = system.currentTick;
      e.triggerEvent(`sp:ir_${d.k ?? 0}`);
    }
  } else if (parado > 140 && parado % 140 < 20) {
    e.triggerEvent(`sp:ir_${d.k ?? 0}`);
  }
  return false;
}

// ---------------------------------------------------------------------------
// posturas: deitar, sentar, encarar o trabalho
// ---------------------------------------------------------------------------

const DIR_CAMA = [{ x: 0, z: 1 }, { x: -1, z: 0 }, { x: 0, z: -1 }, { x: 1, z: 0 }]; // S, W, N, E: do pé para a cabeceira
const DIR_ESCADA = [{ x: 1, z: 0 }, { x: -1, z: 0 }, { x: 0, z: 1 }, { x: 0, z: -1 }]; // E, W, S, N: lado alto do degrau

function procurar(dim, centro, raio, teste) {
  let melhor, md = Infinity;
  for (let dx = -raio; dx <= raio; dx++)
    for (let dy = -1; dy <= 1; dy++)
      for (let dz = -raio; dz <= raio; dz++) {
        const p = { x: centro.x + dx, y: centro.y + dy, z: centro.z + dz };
        let b;
        try {
          b = dim.getBlock(p);
        } catch (err) {
          continue;
        }
        if (!b || !teste(b)) continue;
        const ddd = dx * dx + dy * dy + dz * dz;
        if (ddd < md) {
          md = ddd;
          melhor = b;
        }
      }
  return melhor;
}

function deitar(e, d) {
  const centro = inteiro(e.location);
  const pe = procurar(e.dimension, d.casa?.cama || centro, 2, (b) => b.typeId === "minecraft:bed" && b.permutation.getState("head_piece_bit") === false);
  if (!pe) return false;
  const dir = DIR_CAMA[Number(pe.permutation.getState("direction")) & 3];
  const p = { x: pe.location.x + 0.5 - dir.x * 0.45, y: pe.location.y + 0.5625, z: pe.location.z + 0.5 - dir.z * 0.45 };
  try {
    e.teleport(p, { rotation: { x: 0, y: yawPara(p, { x: p.x - dir.x, y: p.y, z: p.z - dir.z }) } });
  } catch (err) {
    return false;
  }
  e.triggerEvent("sp:dormir");
  acao(e, 6);
  return true;
}

function sentar(e) {
  const b = procurar(e.dimension, inteiro(e.location), 3, (x) => x.typeId.endsWith("_stairs") && x.permutation.getState("upside_down_bit") === false && (() => {
    try {
      const cima = x.above();
      return !!cima && cima.isAir;
    } catch (err) {
      return false;
    }
  })());
  if (!b) return false;
  const dir = DIR_ESCADA[Number(b.permutation.getState("weirdo_direction")) & 3];
  const p = { x: b.location.x + 0.5, y: b.location.y + 0.5, z: b.location.z + 0.5 };
  if (e.dimension.getEntities({ location: p, maxDistance: 0.6, type: TIPO }).length) return false;
  try {
    e.teleport(p, { rotation: { x: 0, y: yawPara(p, { x: p.x - dir.x, y: p.y, z: p.z - dir.z }) } });
  } catch (err) {
    return false;
  }
  e.triggerEvent("sp:parar");
  acao(e, 5);
  return true;
}

function encararPosto(e, d) {
  const tipos = POSTO[OFICIOS[d.o]] || [];
  if (!tipos.length) return;
  const b = procurar(e.dimension, inteiro(e.location), 2, (x) => tipos.some((t) => x.typeId.includes(t)));
  if (!b) return;
  try {
    e.setRotation({ x: 15, y: yawPara(e.location, { x: b.location.x + 0.5, y: 0, z: b.location.z + 0.5 }) });
  } catch (err) {
    /* nada */
  }
}

// ---------------------------------------------------------------------------
// fala
// ---------------------------------------------------------------------------

function falar(e, d, m, linha, tempo = 70) {
  const txt = preencher(linha, d);
  try {
    e.nameTag = `§f${nomeCompleto(d)}\n§7«${quebrar(txt)}»`;
  } catch (err) {
    return;
  }
  m.falaAte = system.currentTick + tempo;
  for (const p of e.dimension.getPlayers({ location: e.location, maxDistance: 9 })) {
    p.onScreenDisplay.setActionBar(`§e${d.n}§7: §f${txt}`);
  }
}

function calar(e, d, m) {
  if (m.falaAte && system.currentTick >= m.falaAte) {
    m.falaAte = 0;
    try {
      e.nameTag = etiqueta(d);
    } catch (err) {
      /* nada */
    }
  }
}

function resposta(assunto, temp) {
  return assunto.r[temp] || assunto.r.padrao;
}

/** Começa uma conversa entre dois moradores próximos. */
function conversar(a, da, ma, b, db, mb) {
  let ass;
  if (Math.random() < 0.35) {
    const l = ASSUNTO_OFICIO[OFICIOS[da.o]];
    ass = { a: sorte(l), r: { padrao: sorte(["Não diga!", "É mesmo?", "Sempre a mesma coisa...", "Conte mais depois."]) } };
  } else ass = sorte(ASSUNTOS);
  const falas = [[a, da, ma, ass.a], [b, db, mb, resposta(ass, db.t)], [a, da, ma, sorte(FECHOS)]];
  const conv = { falas, i: 0, prox: system.currentTick, fim: 0, par: [a.id, b.id] };
  ma.conversa = mb.conversa = conv;
  for (const [x, outro] of [[a, b], [b, a]]) {
    x.triggerEvent("sp:parar");
    try {
      x.setRotation({ x: 0, y: yawPara(x.location, outro.location) });
    } catch (err) {
      /* nada */
    }
  }
}

function avancarConversa(e, d, m) {
  const c = m.conversa;
  if (!c || system.currentTick < c.prox) return;
  if (c.par[0] !== e.id) return; // só quem começou conduz
  if (c.i >= c.falas.length) {
    for (const [x, dx, mx] of [c.falas[0], c.falas[1]]) {
      mx.conversa = undefined;
      mx.cooldownConversa = system.currentTick + 600 + Math.floor(Math.random() * 900);
      try {
        acao(x, 0);
        x.nameTag = etiqueta(dx);
        x.triggerEvent(mx.fase === "trabalho" || mx.fase === "social" ? "sp:parar" : "sp:passear");
      } catch (err) {
        /* nada */
      }
    }
    return;
  }
  const [quem, dq, mq, linha] = c.falas[c.i];
  for (const [x, , mx] of [c.falas[0], c.falas[1]]) {
    try {
      acao(x, x.id === quem.id ? 2 : 3);
      void mx;
    } catch (err) {
      /* nada */
    }
  }
  try {
    falar(quem, dq, mq, linha, 75);
  } catch (err) {
    /* nada */
  }
  c.i++;
  c.prox = system.currentTick + 80;
}

// ---------------------------------------------------------------------------
// rotina
// ---------------------------------------------------------------------------

function faseDesejada(e, d, m) {
  const of = OFICIOS[d.o];
  const [acorda, comeca, termina, dorme] = HORARIO[of];
  const desvio = (hashTexto(e.id) - 0.5) * 1.2;
  const h = (hora() - desvio + 24) % 24;
  if (h < acorda || h >= dorme) return "dormir";
  if (h >= comeca && h < termina) {
    if (chuva(e.dimension) && (of === "campones" || of === "pescador" || of === "crianca")) return "casa";
    return of === "crianca" ? "brincar" : "trabalho";
  }
  if (chuva(e.dimension)) return "casa";
  if (h >= termina && h < dorme) return of === "crianca" ? "casa" : "social";
  return "livre";
}

function alvoDaFase(e, d, fase) {
  const casa = d.casa || {};
  const vila = d.vila;
  if (fase === "dormir") return casa.cama;
  if (fase === "trabalho") return casa.trab;
  if (fase === "casa") return casa.dentro;
  if (fase === "social" && vila) {
    if (vila.tav && Math.random() < 0.5) return vila.tav;
    return pontoNaPraca(e, vila);
  }
  if (fase === "brincar" && vila) return pontoNaPraca(e, vila);
  return undefined;
}

function pontoNaPraca(e, vila) {
  const a = Math.random() * Math.PI * 2, r = 2.5 + Math.random() * (vila.rp || 5);
  const x = Math.floor(vila.p.x + Math.cos(a) * r), z = Math.floor(vila.p.z + Math.sin(a) * r);
  const g = chao(e.dimension, x, z);
  return { x, y: g ? g.y + 1 : vila.p.y, z };
}

function aoChegar(e, d, m) {
  if (m.fase === "dormir") {
    if (!deitar(e, d)) acao(e, 0);
  } else if (m.fase === "trabalho") {
    encararPosto(e, d);
    acao(e, 1);
  } else if (m.fase === "social") {
    if (!(Math.random() < 0.6 && sentar(e))) acao(e, 0);
  } else if (m.fase === "brincar") {
    acao(e, 1);
    e.triggerEvent("sp:passear");
  } else acao(e, 0);
}

function rotina(e, d, m) {
  const fase = faseDesejada(e, d, m);
  if (fase !== m.fase) {
    if (m.fase === "dormir" || m.fase === "social") {
      // levantar da cama/cadeira
      acao(e, 0);
      e.triggerEvent("sp:parar");
    }
    m.fase = fase;
    const alvo = alvoDaFase(e, d, fase);
    if (alvo) irPara(e, d, m, alvo);
    else {
      m.alvo = undefined;
      tirarMarco(e, d);
      acao(e, 0);
      e.triggerEvent("sp:passear");
    }
    return;
  }
  if (m.alvo && !m.chegou) {
    if (acompanhar(e, d, m)) aoChegar(e, d, m);
    return;
  }
  // já no lugar: pequenas variações para não parecer boneco
  if (m.fase === "dormir") {
    const p = e.getProperty("sp:acao");
    if (p !== 6 && !deitar(e, d)) acao(e, 0);
    return;
  }
  if (m.fase === "trabalho" && system.currentTick > m.pausaAte) {
    if (Math.random() < 0.03) {
      acao(e, 0); // pausa: estica as costas, olha em volta
      m.pausaAte = system.currentTick + 100 + Math.floor(Math.random() * 120);
    } else if (e.getProperty("sp:acao") !== 1) {
      encararPosto(e, d);
      acao(e, 1);
    }
  }
  if (m.fase === "brincar" && Math.random() < 0.05) {
    acao(e, e.getProperty("sp:acao") === 1 ? 0 : 1);
    if (Math.random() < 0.3) irPara(e, d, m, pontoNaPraca(e, d.vila));
  }
  if ((m.fase === "social" || m.fase === "livre") && Math.random() < 0.02 && d.vila) irPara(e, d, m, pontoNaPraca(e, d.vila));
  // longe demais de casa: volta à praça
  if (d.vila && dist(e.location, d.vila) > 70 && m.fase !== "dormir") irPara(e, d, m, pontoNaPraca(e, d.vila));
}

// ---------------------------------------------------------------------------
// reações: monstros e jogadores
// ---------------------------------------------------------------------------

function monstroPerto(e) {
  try {
    const l = e.dimension.getEntities({ location: e.location, maxDistance: 9, families: ["monster"] });
    return l.find((x) => x.typeId !== TIPO);
  } catch (err) {
    return undefined;
  }
}

function reagir(e, d, m) {
  const mon = monstroPerto(e);
  if (mon) {
    if (e.getProperty("sp:acao") === 6) return true; // dormindo, não vê
    m.medoAte = system.currentTick + 100;
    if (m.conversa) m.conversa.i = 99;
    acao(e, 7);
    e.triggerEvent("sp:passear");
    if (system.currentTick - m.gritou > 600) {
      m.gritou = system.currentTick;
      const nome = DADOS.monstros[mon.typeId]?.nome || "monstro";
      falar(e, d, m, sorte(MEDO).replace("{m}", nome.toLowerCase()), 60);
      for (const p of e.dimension.getPlayers({ location: e.location, maxDistance: 32 })) p.sendMessage(`§c${d.n}: §f${sorte(MEDO).replace("{m}", nome.toLowerCase())}`);
    }
    return true;
  }
  if (m.medoAte) {
    if (system.currentTick < m.medoAte) return true;
    m.medoAte = 0;
    m.fase = ""; // recomeça a rotina
    acao(e, 0);
  }
  return false;
}

function saudar(e, d, m) {
  if (m.conversa || m.falaAte || m.emUI) return;
  const a = e.getProperty("sp:acao");
  if (a === 6 || a === 5 || a === 7) return;
  const ps = e.dimension.getPlayers({ location: e.location, maxDistance: 4 });
  for (const p of ps) {
    const ult = m.acenos.get(p.id) || 0;
    if (system.currentTick - ult < 2400) continue;
    m.acenos.set(p.id, system.currentTick);
    if (a === 1 && Math.random() < 0.5) continue; // ocupado demais
    const h = hora();
    let linha;
    if (h >= 20 || h < 5) linha = sorte(SAUDA_NOITE);
    else if (Math.random() < 0.25) linha = sorte(SAUDA_CACADOR);
    else linha = sorte(SAUDA[d.t] || SAUDA.alegre);
    try {
      e.setRotation({ x: 0, y: yawPara(e.location, p.location) });
    } catch (err) {
      /* nada */
    }
    acao(e, d.t === "rabugento" || d.t === "cansado" ? 0 : 4);
    falar(e, d, m, linha, 60);
    system.runTimeout(() => {
      try {
        if (e.isValid() && e.getProperty("sp:acao") === 4) acao(e, m.fase === "trabalho" && m.chegou ? 1 : 0);
      } catch (err) {
        /* nada */
      }
    }, 50);
    return;
  }
}

function procurarConversa(e, d, m, todos) {
  if (m.conversa || system.currentTick < m.cooldownConversa || m.falaAte) return;
  const a = e.getProperty("sp:acao");
  if (a !== 0 && a !== 5) return;
  if (!["social", "livre", "casa", "trabalho"].includes(m.fase)) return;
  if (m.fase === "trabalho" && Math.random() < 0.7) return;
  for (const [o, dO, mO] of todos) {
    if (o.id === e.id || mO.conversa || mO.falaAte || system.currentTick < mO.cooldownConversa) continue;
    const ao = o.getProperty("sp:acao");
    if (ao !== 0 && ao !== 5 && ao !== 1) continue;
    if (dist(o.location, e.location) > 5) continue;
    conversar(e, d, m, o, dO, mO);
    return;
  }
}

// ---------------------------------------------------------------------------
// laço principal (chamado a cada ~1 s)
// ---------------------------------------------------------------------------

export function tickPovo() {
  const vistos = new Map();
  for (const p of world.getAllPlayers()) {
    let l;
    try {
      l = p.dimension.getEntities({ location: p.location, maxDistance: 72, type: TIPO });
    } catch (err) {
      continue;
    }
    for (const e of l) vistos.set(e.id, e);
  }
  const todos = [];
  for (const e of vistos.values()) {
    let d = dados(e);
    if (!d) d = adotar(e);
    if (!d) continue;
    todos.push([e, d, memoria(e)]);
  }
  for (const [e, d, m] of todos) {
    try {
      calar(e, d, m);
      if (m.emUI) continue;
      if (reagir(e, d, m)) continue;
      if (m.conversa) {
        avancarConversa(e, d, m);
        continue;
      }
      rotina(e, d, m);
      saudar(e, d, m);
      procurarConversa(e, d, m, todos);
    } catch (err) {
      /* morador descarregou no meio do caminho */
    }
  }
  if (system.currentTick % 1200 < 20) for (const id of mem.keys()) if (!vistos.has(id)) mem.delete(id);
}

/** Morador criado por ovo ou comando: ganha identidade a partir da aparência sorteada. */
function adotar(e) {
  let o = 0, v = 0;
  try {
    o = e.getComponent("minecraft:skin_id")?.value ?? 0;
    v = e.getComponent("minecraft:variant")?.value ?? 0;
  } catch (err) {
    /* nada */
  }
  const fem = v % 2 === 1;
  const d = {
    n: sorte(fem ? NOMES_M : NOMES_H), al: Math.random() < 0.4 ? sorte(ALCUNHAS) : "", o, v, t: sorte(TEMPERAMENTOS),
    idade: o === O.crianca ? 8 : 20 + Math.floor(Math.random() * 40), k: Math.floor(Math.random() * N_CANAIS),
    casa: { dentro: inteiro(e.location), porta: inteiro(e.location), cama: inteiro(e.location), trab: inteiro(e.location) },
    vila: { x: Math.floor(e.location.x), y: Math.floor(e.location.y), z: Math.floor(e.location.z), n: "", r: "", t: "campo", p: inteiro(e.location), rp: 4 },
  };
  salvarDados(e, d);
  e.nameTag = etiqueta(d);
  return d;
}

// ---------------------------------------------------------------------------
// conversa com o jogador
// ---------------------------------------------------------------------------

function direcao(de, para) {
  const a = (Math.atan2(para.z - de.z, para.x - de.x) * 180) / Math.PI;
  const nomes = ["leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste", "norte", "nordeste"];
  return nomes[Math.round(((a + 360) % 360) / 45) % 8];
}

function boato(e, d) {
  const r = Math.random();
  if (r < 0.4) {
    try {
      const l = e.dimension.getEntities({ location: e.location, maxDistance: 120, families: ["sp_monstro"] });
      if (l.length) {
        const mon = sorte(l);
        const nome = DADOS.monstros[mon.typeId]?.nome || "uma criatura";
        return `Viram ${nome.toLowerCase().startsWith("a") ? "uma" : "um"} ${nome.toLowerCase()} rondando para o ${direcao(e.location, mon.location)}, a uns ${Math.round(dist(e.location, mon.location))} passos daqui. Cuidado por lá.`;
      }
    } catch (err) {
      /* nada */
    }
  }
  if (r < 0.7) {
    try {
      const v = world.getDynamicProperty("sp:lista_vilas");
      const l = typeof v === "string" ? JSON.parse(v).filter((x) => x.nome !== d.vila?.n && dist(x, e.location) > 50) : [];
      if (l.length) {
        l.sort((a, b) => dist(a, e.location) - dist(b, e.location));
        const x = l[0];
        return `Se seguir para o ${direcao(e.location, x)}, a uns ${Math.round(dist(x, e.location))} passos, chega em ${x.nome}, lá para os lados de ${x.regiao}.`;
      }
    } catch (err) {
      /* nada */
    }
  }
  return sorte(BOATOS);
}

export async function falarComMorador(p, e) {
  const d = dados(e) || adotar(e);
  const m = memoria(e);
  if (m.conversa) m.conversa.i = 99;
  m.emUI = true;
  try {
    e.setRotation({ x: 0, y: yawPara(e.location, p.location) });
  } catch (err) {
    /* nada */
  }
  const antes = e.getProperty("sp:acao");
  if (antes !== 6) acao(e, 2);
  const of = OFICIOS[d.o];
  const loja = LOJA[of];
  try {
    if (antes === 6) {
      p.sendMessage(`§7${d.n} resmunga dormindo: §o"Mmm... cinco minutinhos..."`);
      return;
    }
    const f = new ActionFormData()
      .title(`§l${nomeCompleto(d)}`)
      .body(`§7${oficioDe(d)} de §f${d.vila?.n || "lugar nenhum"}§7, ${d.idade} anos.\n§8${DESC_TEMP[d.t] || ""}\n\n§f"${preencher(sorte(SAUDA[d.t] || SAUDA.alegre), d)}"`);
    const opcoes = [];
    f.button("§0Alguma novidade?");
    opcoes.push("boato");
    f.button("§0Fale de você");
    opcoes.push("vida");
    if (loja) {
      f.button("§0Negociar");
      opcoes.push("loja");
    }
    if (of === "sacerdote") {
      f.button("§0Pedir uma bênção\n§25 florins");
      opcoes.push("bencao");
    }
    f.button("§0Até mais");
    opcoes.push("sair");
    const r = await f.show(p);
    if (r.canceled || r.selection === undefined) return;
    const esc = opcoes[r.selection];
    if (esc === "boato") {
      const txt = boato(e, d);
      falar(e, d, m, txt, 100);
      p.sendMessage(`§e${d.n}: §f${txt}`);
    } else if (esc === "vida") {
      const txt = vida(d);
      p.sendMessage(`§e${d.n}: §f${txt}`);
    } else if (esc === "loja") await telaLojaMorador(p, d, loja);
    else if (esc === "bencao") {
      if (!removerItem(p, "sp:florim", 5)) p.sendMessage("§cVocê precisa de 5 florins.");
      else {
        p.addEffect("regeneration", 300, { amplifier: 1 });
        p.addEffect("resistance", 1200, { amplifier: 0 });
        p.sendMessage(`§e${d.n}: §f"Que a Chama Antiga caminhe com você."`);
      }
    }
  } finally {
    m.emUI = false;
    m.fase = "";
    acao(e, 0);
  }
}

function vida(d) {
  const of = OFICIOS[d.o];
  const anos = Math.max(1, Math.floor(d.idade / 3));
  const frases = {
    campones: `Planto e colho em ${d.vila?.n || "minha terra"} há ${anos} anos. A terra é dura, mas é nossa.`,
    taverneiro: "Sirvo cerveja, sopa e conselhos. Os conselhos saem de graça; a cerveja, não.",
    ferreiro: `Aprendi o martelo com meu pai, e ele com o dele. Faz ${anos} anos que este fogo não apaga.`,
    padeiro: "Acordo quando a lua ainda está alta. Pão bom não espera ninguém.",
    herbalista: "Conheço cada erva desta região: a que cura, a que mata e a que faz as duas coisas.",
    escriba: "Escrevo cartas, contratos e testamentos. Quem sabe ler sabe demais, dizem.",
    tecela: "Meu tear conta histórias com fio. Cada manto desta vila passou por estas mãos.",
    pescador: "O mar, ou o charco, dá e toma. Hoje deu pouco.",
    sacerdote: "Cuido da capela e dos que já não têm a quem pedir.",
    crianca: "Quando eu crescer vou ser caçador de monstros! Ou padeiro. Ainda não sei.",
  };
  return frases[of] || "Vivo aqui desde sempre.";
}

async function telaLojaMorador(p, d, loja) {
  const saldo = contarItem(p, "sp:florim");
  const f = new ActionFormData().title(`§l${oficioDe(d)}`).body(`Seus florins: §e${saldo}`);
  for (const [, qtd, preco, nome] of loja) f.button(`§0${nome} x${qtd}\n§2${preco} florins`);
  f.button("§0Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined || r.selection >= loja.length) return;
  const [item, qtd, preco, nome] = loja[r.selection];
  if (!removerItem(p, "sp:florim", preco)) {
    p.sendMessage(`§cVocê precisa de ${preco} florins.`);
    return;
  }
  darItem(p, item, qtd);
  p.sendMessage(`§aComprou ${nome} x${qtd}. §7"${sorte(["Bom negócio!", "Volte sempre.", "Cuide bem disso.", "Vai precisar, acredite."])}"`);
}
