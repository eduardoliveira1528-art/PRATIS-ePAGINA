// Fortalezas das escolas: escolha inicial, viagem, construção e NPCs
import { world, system, ItemStack, EquipmentSlot } from "@minecraft/server";
import { gerarEntorno } from "./entorno.js";
import { ActionFormData, MessageFormData, FormCancelationReason } from "@minecraft/server-ui";
import { contarPrologo } from "./prologo.js";
import { DADOS } from "./dados.js";
import { st } from "./estado.js";
import { darItem, som, equip, dist, efeito, contarItem, removerItem } from "./util.js";
import { telaContratos } from "./ui.js";
import { Obra, chao, carregado, gerarFortaleza, gerarMontanha, MONTANHA, FORTALEZA_SPAWN, FORTALEZA_NPCS, rngDe, placa } from "./construcao.js";
import { posFortaleza, entradaFortaleza, mundoErmeria } from "./rede.js";
import { perm } from "./construcao.js";

const construindo = new Set();

/**
 * No mundo de Ermeria a Escola do Lobo é o Bastião da Névoa, já construído no mapa:
 * o script não ergue a montanha, só põe baús, mestre e bruxos nos lugares certos.
 */
export function ehBastiao(id) {
  return id === "lobo" && mundoErmeria();
}
const BASTIAO = {
  spawn: { x: 0, y: 0, z: 10 },
  mestre: { x: 0, y: 0, z: -24 },
  bruxos: [{ x: 14, y: 0, z: 8 }, { x: 20, y: 0, z: 14 }, { x: -8, y: 0, z: 4 }, { x: 6, y: 0, z: -6 }],
  baus: [{ x: -12, y: 0, z: -27 }, { x: 12, y: 0, z: -27 }],
};
/** Onde ficam spawn, mestre, bruxos e baús de cada fortaleza. */
function plano(id) {
  return ehBastiao(id) ? BASTIAO : { spawn: FORTALEZA_SPAWN, ...FORTALEZA_NPCS };
}
const escolhendo = new Set();

function ow() {
  return world.getDimension("overworld");
}

/** @returns {{x:number,y:number,z:number,pronta:boolean}|undefined} */
export function infoFortaleza(id) {
  const v = world.getDynamicProperty("sp:fort_" + id);
  if (typeof v !== "string") return undefined;
  try {
    return JSON.parse(v);
  } catch (e) {
    return undefined;
  }
}

function salvarFortaleza(id, info) {
  world.setDynamicProperty("sp:fort_" + id, JSON.stringify(info));
}

/** Posição planejada de cada fortaleza: um anel ao redor do ponto de nascimento do mundo. */
function posPlanejada(id) {
  return posFortaleza(id, world.getDefaultSpawnLocation());
}

export function centroFortaleza(id) {
  const f = infoFortaleza(id);
  if (f) return f;
  const p = posPlanejada(id);
  return { x: p.x, y: 0, z: p.z, pronta: false };
}

/** Verdadeiro se a posição está dentro de alguma fortaleza (para não gerar vilarejos em cima). */
export function pertoDeFortaleza(loc, margem) {
  for (const id of DADOS.ordemEscolas) {
    const c = centroFortaleza(id);
    if (Math.abs(c.x - loc.x) < margem && Math.abs(c.z - loc.z) < margem) return true;
  }
  return false;
}

// ---------------------------------------------------------------------------
// Tela de escolha (aparece ao entrar no mundo)
// ---------------------------------------------------------------------------

/** Mostra um formulário e tenta de novo enquanto o jogador estiver ocupado (chat, carregando o mundo...). */
async function mostrar(p, form, tentativas = 40) {
  for (let i = 0; i < tentativas; i++) {
    const r = await form.show(p);
    if (r.canceled && r.cancelationReason === FormCancelationReason.UserBusy) {
      await new Promise((res) => system.runTimeout(() => res(undefined), 20));
      continue;
    }
    return r;
  }
  return undefined;
}

function textoEscola(e) {
  return (
    `§l${e.titulo}§r\n§o"${e.lema}"§r\n\n${e.descricao}\n\n§ePassiva: §f${e.passiva}\n§bConjunto: §f${e.conjunto}\n\n` +
    `§7Fortaleza: §f${e.fortaleza.nome}\n§7Mestre: §f${e.mestre}`
  );
}

/**
 * Tela da Prova das Mutações. Sem escola: o jogador escolhe e é levado à fortaleza.
 * @param {import("@minecraft/server").Player} p
 */
export async function telaEscolhaInicial(p, insistir = true) {
  if (escolhendo.has(p.id)) return;
  escolhendo.add(p.id);
  try {
    const s = st(p);
    if (s.escola) return;
    // primeiro a história, depois a escolha
    if (p.getDynamicProperty("sp:prologo") !== true) {
      await contarPrologo(p);
      if (p.getDynamicProperty("sp:prologo") !== true) {
        if (insistir) {
          system.runTimeout(() => {
            escolhendo.delete(p.id);
            if (vivoJogador(p)) telaEscolhaInicial(p, true).catch(() => {});
          }, 200);
        }
        return;
      }
    }
    const f = new ActionFormData()
      .title("§l§4A Prova das Mutações")
      .body(
        "§7Sobreviveste às Ervas. Teu sangue já não é humano.\n\n§fEscolhe a escola que te treinará. " +
          "Despertarás na §lfortaleza§r§f dela, entre irmãos de armas e diante do teu mestre.",
      );
    for (const id of DADOS.ordemEscolas) {
      const e = DADOS.escolas[id];
      f.button(`§l${e.nome}§r\n§8${e.titulo}`, `textures/items/sp/colar_${id}`);
    }
    const r = await mostrar(p, f);
    if (!r || r.canceled || r.selection === undefined) {
      if (insistir) {
        p.sendMessage("§7Você ainda não escolheu uma escola. A escolha reaparecerá em instantes (ou use o §6Diário§7).");
        system.runTimeout(() => {
          escolhendo.delete(p.id);
          if (vivoJogador(p)) telaEscolhaInicial(p, true).catch(() => {});
        }, 200);
      }
      return;
    }
    const id = DADOS.ordemEscolas[r.selection];
    const e = DADOS.escolas[id];
    const conf = await mostrar(
      p,
      new MessageFormData().title(e.nome).body(textoEscola(e) + "\n\n§fJuntar-se a esta escola?").button1("§2Aceitar as mutações").button2("Voltar"),
    );
    if (!conf || conf.selection !== 0) {
      escolhendo.delete(p.id);
      return telaEscolhaInicial(p, insistir);
    }
    entrarNaEscola(p, id);
  } finally {
    escolhendo.delete(p.id);
  }
}

function vivoJogador(p) {
  try {
    return p.isValid();
  } catch (e) {
    return false;
  }
}

/** @param {import("@minecraft/server").Player} p */
export function entrarNaEscola(p, id) {
  const s = st(p);
  const e = DADOS.escolas[id];
  s.escola = id;
  s.sujo = true;
  darItem(p, "sp:colar_" + id, 1);
  p.setDynamicProperty("sp:recebeu_apito", true);
  if (!s.kit) {
    s.kit = true;
    darKit(p, id);
  }
  p.onScreenDisplay.setTitle("§f" + e.nome, { subtitle: "§7" + e.lema, fadeInDuration: 10, stayDuration: 70, fadeOutDuration: 20 });
  som(p.dimension, "random.totem", p.location, 0.8, 1);
  world.sendMessage(`§7${p.name} sobreviveu às mutações e agora pertence à §f${e.nome}§7.`);
  irParaFortaleza(p, id, true);
}

/** @param {import("@minecraft/server").Player} p */
function darKit(p, id) {
  const eq = equip(p);
  const pecas = [
    [EquipmentSlot.Head, "capacete"], [EquipmentSlot.Chest, "peitoral"], [EquipmentSlot.Legs, "calcas"], [EquipmentSlot.Feet, "botas"],
  ];
  for (const [slot, peca] of pecas) {
    const item = `sp:${peca}_${id}`;
    let vestiu = false;
    try {
      if (eq && !eq.getEquipment(/** @type {any} */ (slot))) {
        eq.setEquipment(/** @type {any} */ (slot), new ItemStack(item, 1));
        vestiu = true;
      }
    } catch (e) {
      /* sem espaço para vestir */
    }
    if (!vestiu) darItem(p, item, 1);
  }
  /** @type {[string, number][]} */
  const kit = [
    [`sp:espada_aco_${id}`, 1], [`sp:espada_prata_${id}`, 1], ["sp:gravura_runas", 1], ["sp:apito", 1], ["sp:elixir_seiva", 2],
    ["sp:oleo_necrofago", 1], ["sp:bomba_prata", 2], ["sp:florim", 15],
  ];
  for (const [it, q] of kit) darItem(p, it, q);
}

// ---------------------------------------------------------------------------
// Viagem e construção
// ---------------------------------------------------------------------------

/** Leva o jogador até a fortaleza da escola, construindo-a se ainda não existir. */
export function irParaFortaleza(p, id, definirLar) {
  const info = infoFortaleza(id);
  const e = DADOS.escolas[id];
  if (info && info.pronta) {
    const sp = plano(id).spawn;
    const destino = { x: info.x + sp.x + 0.5, y: info.y + sp.y + 0.1, z: info.z + sp.z + 0.5 };
    p.teleport(destino, { dimension: ow(), facingLocation: { x: info.x, y: info.y + 1, z: info.z + (ehBastiao(id) ? -20 : 20) } });
    if (definirLar) definirSpawn(p, destino);
    system.runTimeout(() => {
      p.onScreenDisplay.setTitle("§f" + e.fortaleza.nome, { subtitle: "§7" + e.nome, fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
      som(p.dimension, "bell.use", p.location, 0.6, 0.7);
    }, 20);
    return;
  }
  const alvo = posPlanejada(id);
  const espera = { x: alvo.x + 0.5, y: 250, z: alvo.z + 0.5 };
  p.teleport(espera, { dimension: ow() });
  p.sendMessage(`§7Você é levado através das brumas até a §f${e.fortaleza.nome}§7...`);
  p.onScreenDisplay.setTitle("§8...", { subtitle: "§7A fortaleza ergue-se das brumas", fadeInDuration: 5, stayDuration: 200, fadeOutDuration: 10 });
  esperarConstrucao(p, id, alvo, definirLar, 0);
}

function definirSpawn(p, loc) {
  try {
    p.setSpawnPoint({ x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z), dimension: ow() });
    p.sendMessage("§7Seu ponto de renascimento agora é a fortaleza da sua escola.");
  } catch (e) {
    /* nada */
  }
}

function esperarConstrucao(p, id, alvo, definirLar, tentativa) {
  system.runTimeout(() => {
    if (!vivoJogador(p)) return;
    const info = infoFortaleza(id);
    if (info && info.pronta) return irParaFortaleza(p, id, definirLar);
    // mantém o jogador pairando sobre o local enquanto os chunks carregam
    const l = p.location;
    if (Math.abs(l.x - alvo.x) > 4 || Math.abs(l.z - alvo.z) > 4 || l.y < 200) {
      try {
        p.teleport({ x: alvo.x + 0.5, y: 250, z: alvo.z + 0.5 }, { dimension: ow() });
      } catch (e) {
        /* nada */
      }
    }
    efeito(p, "slow_falling", 100, 0, false);
    efeito(p, "resistance", 100, 4, false);
    const montanha = !!DADOS.escolas[id].fortaleza.montanha;
    if (tentativa === 0) {
      // mantém carregada toda a área (montanha ou paisagem ao redor) enquanto ela é erguida
      try {
        ow().runCommand(`tickingarea add circle ${alvo.x} 100 ${alvo.z} 4 sp_fort_${id} true`);
      } catch (e) {
        /* nada */
      }
    }
    if (!construindo.has(id) && carregado(ow(), { x: alvo.x, z: alvo.z }, montanha ? 44 : 40)) {
      construindo.add(id);
      construirFortaleza(id, alvo);
    }
    if (tentativa > 600) {
      p.sendMessage("§cNão foi possível alcançar a fortaleza agora. Tente pelo Diário mais tarde.");
      construindo.delete(id);
      return;
    }
    esperarConstrucao(p, id, alvo, definirLar, tentativa + 1);
  }, 10);
}

function alturaBase(dim, alvo, agua) {
  const ys = [];
  for (const [dx, dz] of [[0, 0], [-15, -15], [15, -15], [-15, 15], [15, 15], [0, -18], [0, 18], [-18, 0], [18, 0]]) {
    const g = chao(dim, alvo.x + dx, alvo.z + dz);
    if (g) ys.push(g.id.includes("water") ? g.y : g.y + 1);
  }
  ys.sort((a, b) => a - b);
  let y = ys.length ? ys[Math.floor(ys.length / 2)] : 70;
  y = Math.max(agua ? 63 : 64, Math.min(150, y));
  return y;
}

function construirFortaleza(id, alvo) {
  const dim = ow();
  if (ehBastiao(id)) {
    // o chão do pátio (ao sul do poço) dá a altura do Bastião
    const g = chao(dim, alvo.x, alvo.z + 20);
    const centro = { x: alvo.x, y: g ? g.y + 1 : 150, z: alvo.z };
    const obra = new Obra(dim, centro);
    for (const b of BASTIAO.baus) obra.bloco(b.x, b.y, b.z, perm(["minecraft:chest"]));
    encherBaus(obra, id);
    salvarFortaleza(id, { ...centro, pronta: true });
    try {
      dim.runCommand(`tickingarea remove sp_fort_${id}`);
    } catch (e) {
      /* nada */
    }
    construindo.delete(id);
    system.runTimeout(() => povoarFortaleza(id), 10);
    return;
  }
  const esc = DADOS.escolas[id];
  const y = alturaBase(dim, alvo, esc.fortaleza.agua);
  const base = { x: alvo.x, y, z: alvo.z };
  const montanha = !!esc.fortaleza.montanha;
  // na montanha, a fortaleza (e tudo que se refere a ela) fica no cume
  const centro = montanha ? { x: alvo.x, y: y + MONTANHA.topo, z: alvo.z } : base;
  const obra = new Obra(dim, centro);
  system.runJob(
    (function* () {
      if (montanha) yield* gerarMontanha(new Obra(dim, base), obra, esc);
      else {
        yield* gerarFortaleza(obra, esc);
        yield* gerarEntorno(obra, esc);
      }
      encherBaus(obra, id);
      salvarFortaleza(id, { x: centro.x, y: centro.y, z: centro.z, pronta: true });
      {
        try {
          dim.runCommand(`tickingarea remove sp_fort_${id}`);
        } catch (e) {
          /* nada */
        }
      }
      const e = entradaFortaleza({ ...centro, id });
      placa(dim, { x: e.x + 4, z: e.z }, { x: 0, z: -1 }, `§l${esc.fortaleza.nome}§r\n${esc.nome}`);
      construindo.delete(id);
      system.runTimeout(() => povoarFortaleza(id), 10);
    })(),
  );
}

/** @param {Obra} o */
function encherBaus(o, id) {
  /** @type {[string, number][][]} */
  const conteudo = [
    [["minecraft:bread", 12], ["minecraft:cooked_beef", 8], ["sp:elixir_seiva", 2], ["minecraft:torch", 32], ["sp:florim", 10]],
    [["minecraft:iron_ingot", 8], ["sp:lingote_prata", 3], ["minecraft:glass_bottle", 6], ["minecraft:leather", 6], [DADOS.escolas[id].emblema, 8]],
  ];
  plano(id).baus.forEach((b, i) => {
    const c = o.inventario(b.x, b.y, b.z);
    if (!c) return;
    conteudo[i].forEach(([it, q], k) => {
      try {
        c.setItem(k * 2, new ItemStack(it, q));
      } catch (e) {
        /* item inexistente nesta versão */
      }
    });
  });
}

// ---------------------------------------------------------------------------
// NPCs
// ---------------------------------------------------------------------------

function criarNpc(dim, tipo, loc, nome, casa, extras = {}) {
  try {
    const e = dim.spawnEntity(tipo, loc);
    e.nameTag = nome;
    e.setDynamicProperty("sp:casa", casa);
    for (const k in extras) e.setDynamicProperty(k, extras[k]);
    return e;
  } catch (err) {
    return undefined;
  }
}

function povoarFortaleza(id) {
  const info = infoFortaleza(id);
  if (!info) return;
  const dim = ow();
  const esc = DADOS.escolas[id];
  const abs = (r) => ({ x: info.x + r.x + 0.5, y: info.y + r.y, z: info.z + r.z + 0.5 });
  const presentes = dim.getEntities({ location: info, maxDistance: 40, families: ["sp_escola_" + id] });
  const temMestre = presentes.some((e) => e.typeId === "sp:mestre_" + id);
  if (!temMestre) {
    const m = criarNpc(dim, "sp:mestre_" + id, abs(plano(id).mestre), `§6${esc.mestre}`, abs(plano(id).mestre));
    try {
      m?.setRotation({ x: 0, y: 180 });
    } catch (e) {
      /* nada */
    }
  }
  const bruxos = presentes.filter((e) => e.typeId === "sp:bruxo_" + id).length;
  const rnd = rngDe(system.currentTick + id.length);
  for (let i = bruxos; i < plano(id).bruxos.length; i++) {
    const pos = abs(plano(id).bruxos[i]);
    const nomeB = esc.nomes[Math.floor(rnd() * esc.nomes.length)];
    criarNpc(dim, "sp:bruxo_" + id, pos, `§f${nomeB}\n§7${esc.nome}`, pos);
  }
}

/** Mantém os NPCs perto de casa e repõe mestres/bruxos que sumiram. Chamado a cada ~2 s. */
let ciclo = 0;
export function tickNpcs() {
  ciclo++;
  const dim = ow();
  let npcs = [];
  try {
    npcs = dim.getEntities({ families: ["sp_npc"] });
  } catch (e) {
    return;
  }
  for (const n of npcs) {
    try {
      const casa = n.getDynamicProperty("sp:casa");
      if (!casa || typeof casa !== "object") continue;
      const t = n.typeId;
      const lim = t.startsWith("sp:mestre_") || t.startsWith("sp:rei_") || t === "sp:arquimaga" ? 2 : t.startsWith("sp:guarda_") ? 14 : 10;
      if (dist(n.location, casa) > lim) n.teleport(casa);
    } catch (e) {
      /* entidade descarregada */
    }
  }
  if (ciclo % 15 !== 0) return; // a cada ~30 s
  for (const id of DADOS.ordemEscolas) {
    const info = infoFortaleza(id);
    if (!info || !info.pronta) continue;
    const perto = world.getAllPlayers().some((p) => p.dimension.id === dim.id && dist(p.location, info) < 64);
    if (perto && carregado(dim, info, 20)) povoarFortaleza(id);
  }
}

// ---------------------------------------------------------------------------
// Conversas
// ---------------------------------------------------------------------------

/** @type {[string, number][]} */
const PRECOS_ARSENAL = [
  ["colar", 10], ["espada_aco", 25], ["espada_prata", 40], ["capacete", 20], ["peitoral", 30], ["calcas", 25], ["botas", 15],
];

function nomeItem(id) {
  return DADOS.nomes[id] || id;
}

/** @param {import("@minecraft/server").Player} p */
export async function falarComMestre(p, id) {
  const esc = DADOS.escolas[id];
  const s = st(p);
  const membro = s.escola === id;
  const f = new ActionFormData()
    .title("§l" + esc.mestre)
    .body(
      membro
        ? `§o"${esc.falas[Math.floor(Math.random() * esc.falas.length)]}"§r\n\n§7Bem-vindo de volta à §f${esc.fortaleza.nome}§7, ${p.name}.`
        : `§o"Não és um dos nossos. Mas o mundo precisa de todo caçador que consegue segurar uma lâmina."§r\n\n§7Esta é a §f${esc.fortaleza.nome}§7, lar da §f${esc.nome}§7.`,
    )
    .button("Lições da Escola")
    .button(membro ? "Arsenal da Escola" : "§8Arsenal (só para membros)")
    .button("Pedir um Contrato")
    .button(membro ? "Fazer desta fortaleza meu lar" : "§8Lar (só para membros)")
    .button("Até logo");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection === 0) {
    await new ActionFormData().title(esc.nome).body(textoEscola(esc) + `\n\n§7Emblema da escola: §f${esc.emblema_nome}`).button("Voltar").show(p);
    return falarComMestre(p, id);
  }
  if (r.selection === 1) {
    if (!membro) return falarComMestre(p, id);
    return arsenal(p, id);
  }
  if (r.selection === 2) {
    return telaContratos(p);
  }
  if (r.selection === 3 && membro) {
    definirSpawn(p, p.location);
    som(p.dimension, "bell.use", p.location, 0.6, 0.7);
  }
}

/** @param {import("@minecraft/server").Player} p */
async function arsenal(p, id) {
  const florins = contarItem(p, "sp:florim");
  const f = new ActionFormData().title("§lArsenal da Escola").body(`§7Você tem §e${florins} florins§7.`);
  for (const [peca, preco] of PRECOS_ARSENAL) {
    const item = `sp:${peca}_${id}`;
    f.button(`§0${nomeItem(item)}\n§2${preco} florins`);
  }
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= PRECOS_ARSENAL.length) return falarComMestre(p, id);
  const [peca, preco] = PRECOS_ARSENAL[r.selection];
  if (florins < preco) {
    p.sendMessage(`§cFlorins insuficientes (${florins}/${preco}).`);
  } else {
    removerItem(p, "sp:florim", preco);
    darItem(p, `sp:${peca}_${id}`, 1);
    som(p.dimension, "random.anvil_use", p.location, 0.6, 1.2);
    p.sendMessage(`§aVocê recebeu: §f${nomeItem(`sp:${peca}_${id}`)}`);
  }
  return arsenal(p, id);
}

const CONSELHOS = () => {
  const ms = Object.values(DADOS.monstros).filter((m) => !m.chefe);
  const m = ms[Math.floor(Math.random() * ms.length)];
  const cat = DADOS.categorias[m.cat];
  return `§7Sobre o §f${m.nome}§7: vive em ${m.habitat.toLowerCase()}. É um ${cat.nome.toLowerCase()} — use ${nomeItem("sp:oleo_" + m.cat)} na lâmina.`;
};

/** @param {import("@minecraft/server").Player} p @param {import("@minecraft/server").Entity} npc */
export async function falarComBruxo(p, npc, id) {
  const esc = DADOS.escolas[id];
  const nomeNpc = (npc.nameTag || "Bruxo").split("\n")[0];
  const r = await new ActionFormData()
    .title(nomeNpc)
    .body(`§o"${esc.falas[Math.floor(Math.random() * esc.falas.length)]}"`)
    .button("Pedir um conselho")
    .button("Até logo")
    .show(p);
  if (r.selection === 0) {
    await new ActionFormData().title(nomeNpc).body(CONSELHOS()).button("Obrigado").show(p);
  }
}
