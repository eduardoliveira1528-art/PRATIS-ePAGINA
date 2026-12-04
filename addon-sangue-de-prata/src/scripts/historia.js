// Modo história: A Saga do Sangue de Prata (campanha em capítulos com missões)
import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DADOS } from "./dados.js";
import { st } from "./estado.js";
import { darItem, som, dist, contarItem, removerItem, particula } from "./util.js";
import { posAcademia, posCapital, posFortaleza, reinoEm, posReino, celulaDe, vilaValida } from "./rede.js";
import { REINO_ELOWEN } from "./construcao.js";

const CAPS = DADOS.historia.capitulos;
const FINAIS = DADOS.historia.finais;

/** Falas intermediárias (quando o objetivo não é o último do capítulo). */
const FALAS = {
  "coroas:rei:tharnvale": [
    "Rainha Maelis de Tharn",
    "Maelis carimba o selo de cera verde e o entrega com um sorriso.\n\n§o\"Tharnvale empresta o selo, caçador. Não o dá. Lembre-se disso quando a menina estiver a salvo.\"",
    "sp:selo_tharnvale",
  ],
  "coroas:rei:brumaria": [
    "Príncipe Orsolo Vane",
    "Orsolo segura o selo por um instante a mais antes de soltá-lo.\n\n§o\"Elowen é filha da minha irmã. Eu a deixei partir naquele navio. Traga-a viva, caçador. Só isso importa.\"",
    "sp:selo_brumaria",
  ],
  "coroas:rei:solcardia": [
    "Imperatriz Seraphine Auren",
    "A Imperatriz nem olha para o selo dourado.\n\n§o\"Leve. O império sabe esperar. E sabe cobrar. Quando a menina despertar o poder dela, o sol estará olhando.\"",
    "sp:selo_solcardia",
  ],
  "brumas:arquimaga": [
    "Arquimaga Isolde Vaelmar",
    "Isolde funde os quatro selos sobre o círculo de ametista. O jardim inteiro vibra.\n\n§o\"Está aberto. Pise no Portal Violeta, no jardim, e escolha a Ilha das Brumas. E, caçador... não confie na névoa.\"",
  ],
};

// ---------------------------------------------------------------------------
// Estado do jogador
// ---------------------------------------------------------------------------

/** @returns {{c:number, o:number[], fim:string, rastrear:boolean, aviso:number, visto?:boolean}} */
export function estadoHistoria(p) {
  const v = p.getDynamicProperty("sp:hist");
  let e;
  try {
    e = typeof v === "string" ? JSON.parse(v) : undefined;
  } catch (err) {
    e = undefined;
  }
  if (!e) e = { c: 0, o: [], fim: "", rastrear: true, aviso: 0 };
  if (!Array.isArray(e.o)) e.o = [];
  return e;
}

function salvarHistoria(p, e) {
  p.setDynamicProperty("sp:hist", JSON.stringify(e));
}

export function capituloAtual(p) {
  const e = estadoHistoria(p);
  return e.c < CAPS.length ? CAPS[e.c] : undefined;
}

export function historiaConcluida(p) {
  return estadoHistoria(p).c >= CAPS.length;
}

function ativo(p) {
  return !!st(p).escola && p.getDynamicProperty("sp:hist_off") !== true;
}

function todosFalar(cap) {
  return cap.objetivos.every((o) => o.tipo === "falar");
}

/** Índices dos objetivos que podem avançar agora. */
function abertos(cap, e) {
  const res = [];
  for (let i = 0; i < cap.objetivos.length; i++) {
    const feito = (e.o[i] || 0) >= (cap.objetivos[i].qtd || 1);
    if (feito) continue;
    res.push(i);
    if (!todosFalar(cap)) break; // em ordem, exceto quando são só conversas
  }
  return res;
}

// ---------------------------------------------------------------------------
// Avanço
// ---------------------------------------------------------------------------

function avancar(p, e, i, n = 1) {
  const cap = CAPS[e.c];
  const obj = cap.objetivos[i];
  e.o[i] = Math.min(obj.qtd || 1, (e.o[i] || 0) + n);
  const total = obj.qtd || 1;
  if (e.o[i] < total) {
    p.onScreenDisplay.setActionBar(`§e◆ ${obj.desc}: §f${e.o[i]}/${total}`);
    salvarHistoria(p, e);
    return;
  }
  som(p.dimension, "random.orb", p.location, 0.8, 1.4);
  p.sendMessage(`§e◆ Objetivo concluído: §f${obj.desc}`);
  const fim = cap.objetivos.every((o, k) => (e.o[k] || 0) >= (o.qtd || 1));
  salvarHistoria(p, e);
  if (fim) concluirCapitulo(p, e);
}

function concluirCapitulo(p, e) {
  const cap = CAPS[e.c];
  /** @type {any} */
  const r = cap.recompensa || {};
  if (r.florins) darItem(p, "sp:florim", r.florins);
  if (r.xp) {
    try {
      p.addExperience(r.xp);
    } catch (err) {
      /* nada */
    }
  }
  for (const [it, q] of r.itens || []) darItem(p, it, q);
  e.c += 1;
  e.o = [];
  salvarHistoria(p, e);
  som(p.dimension, "random.levelup", p.location, 1, 0.8);
  particula(p.dimension, "minecraft:totem_particle", { x: p.location.x, y: p.location.y + 1, z: p.location.z });
  p.onScreenDisplay.setTitle("§6" + cap.nome, { subtitle: "§7capítulo concluído", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
  const premio = [r.florins ? `${r.florins} florins` : "", r.xp ? `${r.xp} de experiência` : "", ...(r.itens || []).map(([it, q]) => `${q}x ${DADOS.nomes[it] || it}`)]
    .filter(Boolean)
    .join(", ");
  system.runTimeout(() => {
    mostrar(p, `§l${cap.nome}`, `${cap.fim}\n\n§7Recompensa: §e${premio}`, "Continuar").then(() => apresentarCapitulo(p));
  }, 30);
}

async function mostrar(p, titulo, corpo, botao = "Continuar") {
  for (let k = 0; k < 30; k++) {
    try {
      const r = await new ActionFormData().title(titulo).body(corpo).button(botao).show(p);
      if (r.canceled && r.cancelationReason === "UserBusy") {
        await new Promise((res) => system.runTimeout(() => res(undefined), 20));
        continue;
      }
      return r;
    } catch (err) {
      return undefined;
    }
  }
  return undefined;
}

/** Mostra a abertura do capítulo atual. */
export async function apresentarCapitulo(p) {
  const e = estadoHistoria(p);
  if (e.c >= CAPS.length) return;
  const cap = CAPS[e.c];
  const objs = cap.objetivos.map((o) => `§f◇ ${o.desc}${o.qtd ? ` (${o.qtd})` : ""}`).join("\n");
  await mostrar(p, `§l${cap.ato}`, `§6§l${cap.nome}§r\n\n${cap.texto}\n\n${objs}`, "A caminho");
}

// ---------------------------------------------------------------------------
// Ganchos chamados pelo resto do add-on
// ---------------------------------------------------------------------------

/**
 * Conversa com um NPC importante para a história. Devolve true se a história cuidou da conversa.
 * @param {import("@minecraft/server").Player} p
 */
export async function eventoHistoria(p, tipo, alvo) {
  if (!ativo(p)) return false;
  const e = estadoHistoria(p);
  if (e.c >= CAPS.length) return false;
  const cap = CAPS[e.c];
  for (const i of abertos(cap, e)) {
    const obj = cap.objetivos[i];
    if (obj.tipo !== tipo || obj.alvo !== alvo) continue;
    const ultimo = cap.objetivos.every((o, k) => k === i || (e.o[k] || 0) >= (o.qtd || 1));
    const fala = FALAS[`${cap.id}:${alvo}`];
    // a Arquimaga só abre o portal com os quatro selos
    if (cap.id === "brumas" && alvo === "arquimaga") {
      const faltam = DADOS.ordemNacoes.filter((n) => contarItem(p, "sp:selo_" + n) < 1);
      if (faltam.length) {
        await mostrar(p, "Arquimaga Isolde Vaelmar", `§o"Faltam selos, caçador."§r\n\n§7Faltam: §f${faltam.map((n) => DADOS.nacoes[n].nome).join(", ")}`, "Entendi");
        return true;
      }
      for (const n of DADOS.ordemNacoes) removerItem(p, "sp:selo_" + n, 1);
    }
    if (cap.id === "epilogo" && alvo === "elowen") {
      await mostrar(p, "Elowen de Brumária", "§o\"Acabou, não acabou? O frio foi embora. Agora todo mundo vai querer alguma coisa de mim: a Imperatriz, o meu tio, a Arquimaga... O que você acha que eu devo fazer?\"", "Pensar com cuidado");
      avancar(p, e, i);
      return escolherFinal(p);
    }
    if (fala) {
      await mostrar(p, fala[0], fala[1]);
      if (fala[2]) darItem(p, fala[2], 1);
    } else if (!ultimo) {
      await mostrar(p, cap.nome, "§7(A conversa segue em frente.)");
    }
    avancar(p, e, i);
    return true;
  }
  return false;
}

/** O jogador abateu um monstro. */
export function aoAbaterHistoria(p, tipo) {
  if (!ativo(p)) return;
  const e = estadoHistoria(p);
  if (e.c >= CAPS.length) return;
  const cap = CAPS[e.c];
  const info = DADOS.monstros[tipo];
  for (const i of abertos(cap, e)) {
    const o = cap.objetivos[i];
    if (o.tipo === "matar") {
      const ok = o.alvo === "*" ? !!info : o.alvo.startsWith("cat:") ? info && info.cat === o.alvo.slice(4) : o.alvo === tipo;
      if (ok) avancar(p, e, i);
    } else if (o.tipo === "chefe" && o.alvo === tipo) avancar(p, e, i);
  }
}

/** Abate de um chefe da história: conta para todos os jogadores por perto. */
export function chefeDerrotado(tipo, loc, dimId) {
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== dimId || dist(p.location, loc) > 96) continue;
    const e = estadoHistoria(p);
    const cap = CAPS[e.c];
    if (!cap) continue;
    for (const i of abertos(cap, e)) if (cap.objetivos[i].tipo === "chefe" && cap.objetivos[i].alvo === tipo) avancar(p, e, i);
  }
}

/** Entrou num reino além do véu. */
export function entrouNoReino(p, id) {
  if (!ativo(p)) return;
  const e = estadoHistoria(p);
  const cap = CAPS[e.c];
  if (!cap) return;
  for (const i of abertos(cap, e)) if (cap.objetivos[i].tipo === "reino" && cap.objetivos[i].alvo === id) avancar(p, e, i);
}

/** Reinos que o Portal Violeta já pode abrir para o jogador. */
export function reinosLiberados(p) {
  const e = estadoHistoria(p);
  const idx = (id) => CAPS.findIndex((c) => c.id === id);
  const lib = [];
  const brumas = idx("brumas");
  if (e.c > brumas || (e.c === brumas && (e.o[0] || 0) >= 1)) lib.push("brumas");
  if (e.c >= idx("cinzas")) lib.push("cinzas");
  if (e.c >= idx("geada")) lib.push("gelo");
  return lib;
}

// ---------------------------------------------------------------------------
// Rastreador (linha extra no HUD) e locais
// ---------------------------------------------------------------------------

function vilaPerto(loc) {
  const spawn = world.getDefaultSpawnLocation();
  const { cx, cz } = celulaDe(loc.x, loc.z);
  let melhor, md = Infinity;
  for (let i = cx - 2; i <= cx + 2; i++) for (let j = cz - 2; j <= cz + 2; j++) {
    const v = vilaValida(i, j, spawn);
    if (!v) continue;
    const d = Math.hypot(v.x - loc.x, v.z - loc.z);
    if (d < md) {
      md = d;
      melhor = v;
    }
  }
  return melhor;
}

/** Onde fica o alvo de um objetivo (para o rastreador). */
function localDoObjetivo(p, obj) {
  const spawn = world.getDefaultSpawnLocation();
  const s = st(p);
  const a = obj.alvo;
  if (a === "encruzilhada") return spawn;
  if (a === "academia" || a === "arquimaga") return posAcademia(spawn);
  if (a === "mestre" || a === "fortaleza") return s.escola ? posFortaleza(s.escola, spawn) : undefined;
  if (a === "mercador" || a === "vila") return vilaPerto(p.location);
  if (a.startsWith("capital:") || a.startsWith("rei:")) return posCapital(a.split(":")[1], spawn);
  if (a === "elowen") {
    const e = estadoHistoria(p);
    return CAPS[e.c] && CAPS[e.c].id === "brumas" ? undefined : posAcademia(spawn);
  }
  if (obj.tipo === "reino") return posAcademia(spawn);
  if (a === "sp:renegado") return posCapital("valmora", spawn);
  if (a === "sp:cavaleiro_gelido") return posAcademia(spawn);
  return undefined;
}

const SETAS = ["⬆", "⬈", "➡", "⬊", "⬇", "⬋", "⬅", "⬉"];
function direcao(p, alvo) {
  const dx = alvo.x - p.location.x, dz = alvo.z - p.location.z;
  const ang = (Math.atan2(-dx, dz) * 180) / Math.PI; // ângulo do mundo (mesma convenção do yaw)
  let rel = ang - p.getRotation().y;
  rel = ((rel % 360) + 540) % 360 - 180;
  return SETAS[((Math.round(rel / 45) % 8) + 8) % 8];
}

/** Linha do rastreador para o HUD (ou ""). */
export function linhaRastreador(p) {
  if (!ativo(p)) return "";
  const e = estadoHistoria(p);
  if (!e.rastrear || e.c >= CAPS.length) return "";
  const cap = CAPS[e.c];
  const i = abertos(cap, e)[0];
  if (i === undefined) return "";
  const obj = cap.objetivos[i];
  let txt = `§e◆ §f${obj.desc}`;
  if (obj.qtd) txt += ` §7${e.o[i] || 0}/${obj.qtd}`;
  const reino = reinoEm(p.location.x, p.location.z, world.getDefaultSpawnLocation());
  const alvo = reino ? undefined : localDoObjetivo(p, obj);
  if (alvo) {
    const d = Math.round(Math.hypot(alvo.x - p.location.x, alvo.z - p.location.z));
    if (d > 8) txt += ` §6${direcao(p, alvo)} §7${d}m`;
  }
  return txt;
}

/** Objetivos de "ir até" e eventos de lugar. Chamado a cada ~1 s. */
export function tickHistoria() {
  const spawn = world.getDefaultSpawnLocation();
  for (const p of world.getAllPlayers()) {
    if (!ativo(p) || p.dimension.id !== "minecraft:overworld") continue;
    const e = estadoHistoria(p);
    // primeira vez: apresenta a saga
    if (!e.visto) {
      e.visto = true;
      salvarHistoria(p, e);
      system.runTimeout(() => {
        mostrar(p, "§l" + DADOS.historia.mundo.titulo, `${DADOS.historia.mundo.resumo}\n\n§7O modo história pode ser acompanhado pelo Diário (botão História). Siga o §e◆§7 no canto da tela.`, "Começar")
          .then(() => apresentarCapitulo(p));
      }, 80);
      continue;
    }
    if (e.c >= CAPS.length) continue;
    const cap = CAPS[e.c];
    for (const i of abertos(cap, e)) {
      const o = cap.objetivos[i];
      if (o.tipo !== "ir") continue;
      const alvo = localDoObjetivo(p, o);
      if (!alvo) continue;
      const raio = o.alvo === "encruzilhada" ? 12 : o.alvo.startsWith("capital:") ? 55 : o.alvo === "academia" ? 35 : 40;
      if (Math.hypot(alvo.x - p.location.x, alvo.z - p.location.z) <= raio) avancar(p, e, i);
    }
    eventosDeLugar(p, cap, e, spawn);
  }
}

/** Faz surgir inimigos e personagens nos momentos certos. */
function eventosDeLugar(p, cap, e, spawn) {
  const dim = p.dimension;
  const obj = cap.objetivos[abertos(cap, e)[0]];
  if (!obj) return;
  // Draven, o Regicida, em Castelgrís
  if (obj.tipo === "chefe" && obj.alvo === "sp:renegado") {
    const c = posCapital("valmora", spawn);
    if (Math.hypot(c.x - p.location.x, c.z - p.location.z) < 70 && !temPorPerto(dim, p.location, "sp:renegado", 90)) {
      surgir(dim, "sp:renegado", p, 12, "§4Draven, o Regicida");
      p.onScreenDisplay.setTitle("§4Draven, o Regicida", { subtitle: "§7\"Nada pessoal, caçador.\"", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 20 });
    }
  }
  // a Hoste Gélida ataca a Academia
  if (obj.tipo === "matar" && obj.alvo === "sp:cavaleiro_gelido") {
    const a = posAcademia(spawn);
    if (Math.hypot(a.x - p.location.x, a.z - p.location.z) < 70 && contarPerto(dim, p.location, "sp:cavaleiro_gelido", 40) < 3 && system.currentTick % 3 === 0) {
      surgir(dim, "sp:cavaleiro_gelido", p, 10);
      particula(dim, "minecraft:snowflake_particle", p.location);
    }
  }
}

function temPorPerto(dim, loc, tipo, raio) {
  return contarPerto(dim, loc, tipo, raio) > 0;
}

function contarPerto(dim, loc, tipo, raio) {
  try {
    return dim.getEntities({ type: tipo, location: loc, maxDistance: raio }).length;
  } catch (e) {
    return 0;
  }
}

/** @param {import("@minecraft/server").Player} p */
export function surgir(dim, tipo, p, distancia, nome) {
  const a = Math.random() * Math.PI * 2;
  const loc = { x: p.location.x + Math.cos(a) * distancia, y: p.location.y + 1, z: p.location.z + Math.sin(a) * distancia };
  try {
    const top = dim.getTopmostBlock({ x: Math.floor(loc.x), z: Math.floor(loc.z) });
    if (top && Math.abs(top.location.y - p.location.y) < 12) loc.y = top.location.y + 1;
  } catch (e) {
    /* nada */
  }
  try {
    const ent = dim.spawnEntity(tipo, loc);
    if (nome) ent.nameTag = nome;
    particula(dim, "minecraft:large_explosion", loc);
    return ent;
  } catch (e) {
    return undefined;
  }
}

// ---------------------------------------------------------------------------
// Final
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
async function escolherFinal(p) {
  const f = new ActionFormData().title("§lO Destino de Elowen").body("§7O que você diz a Elowen?");
  for (const fin of FINAIS) f.button(fin.botao);
  let r;
  for (let k = 0; k < 20; k++) {
    r = await f.show(p);
    if (!r.canceled) break;
    await new Promise((res) => system.runTimeout(() => res(undefined), 20));
  }
  const fin = FINAIS[r && r.selection !== undefined ? r.selection : 0];
  const e = estadoHistoria(p);
  e.fim = fin.id;
  salvarHistoria(p, e);
  await mostrar(p, `§6§lFinal: ${fin.nome}`, fin.texto, "Fim");
  // conclui a escolha (último objetivo do epílogo)
  const e2 = estadoHistoria(p);
  const cap = CAPS[e2.c];
  if (cap && cap.id === "epilogo") {
    const i = cap.objetivos.findIndex((o) => o.tipo === "escolha");
    if (i >= 0) avancar(p, e2, i);
  }
  world.sendMessage(`§6${p.name} concluiu A Saga do Sangue de Prata. §7(Final: ${fin.nome})`);
  return true;
}

// ---------------------------------------------------------------------------
// Telas
// ---------------------------------------------------------------------------

/** Tela "História" do Diário. */
export async function telaHistoria(p, origem) {
  const e = estadoHistoria(p);
  const linhas = [];
  for (let k = 0; k < CAPS.length; k++) {
    const c = CAPS[k];
    if (k < e.c) linhas.push(`§a✔ §7${c.nome}`);
    else if (k === e.c) {
      linhas.push(`§e➤ §f§l${c.nome}§r §8(${c.ato})`);
      c.objetivos.forEach((o, i) => {
        const feito = (e.o[i] || 0) >= (o.qtd || 1);
        linhas.push(`   ${feito ? "§a✔" : "§7◇"} §f${o.desc}${o.qtd ? ` §7${e.o[i] || 0}/${o.qtd}` : ""}`);
      });
    } else linhas.push(`§8◇ ???`);
  }
  let corpo = `§6§l${DADOS.historia.mundo.titulo}§r\n\n` + linhas.join("\n");
  if (e.c >= CAPS.length) {
    const fin = FINAIS.find((f) => f.id === e.fim);
    corpo += `\n\n§6Saga concluída${fin ? ` — final: ${fin.nome}` : ""}. §7Os portais seguem abertos.`;
  }
  if (p.getDynamicProperty("sp:hist_off") === true) corpo += "\n\n§cO modo história está desligado.";
  const r = await new ActionFormData()
    .title("§lHistória")
    .body(corpo)
    .button("Reler o capítulo atual")
    .button(e.rastrear ? "Esconder o rastreador ◆" : "Mostrar o rastreador ◆")
    .button(p.getDynamicProperty("sp:hist_off") === true ? "Ligar o modo história" : "Desligar o modo história")
    .button("O mundo de Ermeria")
    .button("Fechar")
    .show(p);
  if (r.selection === 0) {
    await apresentarCapitulo(p);
    return telaHistoria(p, origem);
  }
  if (r.selection === 1) {
    e.rastrear = !e.rastrear;
    salvarHistoria(p, e);
    return telaHistoria(p, origem);
  }
  if (r.selection === 2) {
    p.setDynamicProperty("sp:hist_off", p.getDynamicProperty("sp:hist_off") !== true);
    return telaHistoria(p, origem);
  }
  if (r.selection === 3) {
    const m = DADOS.historia.mundo;
    const eras = m.eras.map(([n, t]) => `§6${n}: §f${t}`).join("\n");
    const conc = m.conceitos.map(([n, t]) => `§d${n}: §f${t}`).join("\n\n");
    await mostrar(p, "Ermeria", `${m.resumo}\n\n§l§6Eras§r\n${eras}\n\n§l§6Conceitos§r\n${conc}`, "Voltar");
    return telaHistoria(p, origem);
  }
}

/** Falas extras dos governantes conforme o andamento da saga. */
export function falasHistoria(p, nacao) {
  const e = estadoHistoria(p);
  const idx = (id) => CAPS.findIndex((c) => c.id === id);
  if (e.c > idx("regicida") && nacao === "valmora") return "§7Aldric ainda usa a faixa no ombro: §o\"Devo-lhe a vida, caçador.\"";
  if (e.c > idx("geada")) return "§7O governante o recebe com respeito: o frio deixou o céu, e todos sabem quem o espantou.";
  if (e.c > idx("coroas")) return "§7Os selos já estão com a Arquimaga. A corte comenta sua viagem.";
  return "";
}

/** Elowen: conversa fora das missões. */
export async function falarComElowen(p) {
  if (await eventoHistoria(p, "falar", "elowen")) return;
  const falas = [
    "Na ilha eu ouvia vozes na névoa. Algumas sabiam o meu nome.",
    "A Arquimaga me olha como quem olha um mapa do tesouro.",
    "Quando eu fico com raiva, o ar estala. Desculpe.",
    "Você acha que eu poderia aprender a lutar? De verdade?",
  ];
  await mostrar(p, "Elowen de Brumária", `§o"${falas[Math.floor(Math.random() * falas.length)]}"`, "Até logo");
}

/** Mantém Elowen no lugar certo para quem está na história. Chamado a cada ~5 s. */
export function tickElowen() {
  const spawn = world.getDefaultSpawnLocation();
  const dim = world.getDimension("overworld");
  const idxBrumas = CAPS.findIndex((c) => c.id === "brumas");
  for (const p of world.getAllPlayers()) {
    const e = estadoHistoria(p);
    const naIlha = reinoEm(p.location.x, p.location.z, spawn) === "brumas";
    let casa;
    if (naIlha && e.c === idxBrumas) {
      const r = posReino("brumas", spawn);
      casa = { x: r.x + REINO_ELOWEN.x + 0.5, y: 100 + REINO_ELOWEN.y, z: r.z + REINO_ELOWEN.z + 0.5 };
    } else if (e.c > idxBrumas) {
      const a = infoAcademiaLocal();
      if (a && dist(p.location, a) < 60) casa = { x: a.x + 6.5, y: a.y, z: a.z - 11.5 };
    }
    if (!casa) continue;
    let existe = false;
    try {
      existe = dim.getEntities({ type: "sp:elowen", location: casa, maxDistance: 48 }).length > 0;
    } catch (err) {
      continue;
    }
    if (existe) continue;
    try {
      const el = dim.spawnEntity("sp:elowen", casa);
      el.nameTag = "§aElowen de Brumária";
      el.setDynamicProperty("sp:casa", casa);
    } catch (err) {
      /* chunk não carregado */
    }
  }
}

function infoAcademiaLocal() {
  const v = world.getDynamicProperty("sp:academia");
  if (typeof v !== "string") return undefined;
  try {
    const a = JSON.parse(v);
    return a.pronta ? a : undefined;
  } catch (e) {
    return undefined;
  }
}

