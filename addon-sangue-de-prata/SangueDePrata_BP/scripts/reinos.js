// Reinos além do véu: viagens pelo Portal Violeta, construção dos reinos, névoa e chefes.
// O Bedrock não permite dimensões novas em add-ons: cada reino é uma arena muito distante,
// cercada por barreiras invisíveis e coberta por uma névoa própria (comando /fog).
import { world, system, GameMode } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DADOS } from "./dados.js";
import { Obra, carregado, gerarReino, REINO_CHEGADA, REINO_RETORNO, ACADEMIA_PORTAL } from "./construcao.js";
import { posReino, reinoEm, MEIO_REINO } from "./rede.js";
import { som, particula, dist, efeito } from "./util.js";
import { reinosLiberados, entrouNoReino, historiaConcluida, capituloAtual } from "./historia.js";

const Y_REINO = 100;
const construindo = new Set();
const noReino = new Map(); // jogador -> id do reino onde a névoa foi aplicada
const esperaPortal = new Map();

function ow() {
  return world.getDimension("overworld");
}

function infoReino(id) {
  const v = world.getDynamicProperty("sp:reino_" + id);
  if (typeof v !== "string") return undefined;
  try {
    return JSON.parse(v);
  } catch (e) {
    return undefined;
  }
}

function infoAcademia() {
  const v = world.getDynamicProperty("sp:academia");
  if (typeof v !== "string") return undefined;
  try {
    const a = JSON.parse(v);
    return a.pronta ? a : undefined;
  } catch (e) {
    return undefined;
  }
}

function nevoa(p, id) {
  try {
    p.runCommand("fog @s remove sp_reino");
  } catch (e) {
    /* nada */
  }
  if (!id) return;
  try {
    p.runCommand(`fog @s push sp:reino_${id} sp_reino`);
  } catch (e) {
    /* nada */
  }
}

// ---------------------------------------------------------------------------
// Portal Violeta (jardim da Academia)
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function telaPortal(p) {
  const lib = historiaConcluida(p) ? Object.keys(DADOS.reinos) : reinosLiberados(p);
  const f = new ActionFormData().title("§l§5Portal Violeta");
  if (!lib.length) {
    f.body("§7O círculo de ametista está frio. §o\"Ele só desperta com os selos das quatro nações\"§r§7, diz uma maga.\n\n§8Avance no modo história para abrir os reinos além do véu.");
    f.button("Sair");
    await f.show(p);
    return;
  }
  f.body("§7O ar treme sobre o círculo. Para onde você quer ir?\n\n§8Cada reino é um lugar fechado por névoa. Para voltar, pise na Pedra do Retorno (o círculo de ametista onde você chegar).");
  for (const id of lib) f.button(`§5${DADOS.reinos[id].nome}\n§8${DADOS.reinos[id].desc.slice(0, 42)}...`);
  f.button("Ficar aqui");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined || r.selection >= lib.length) return;
  irParaReino(p, lib[r.selection]);
}

/** @param {import("@minecraft/server").Player} p */
export function irParaReino(p, id) {
  const spawn = world.getDefaultSpawnLocation();
  const c = posReino(id, spawn);
  p.setDynamicProperty("sp:retorno", JSON.stringify({ x: p.location.x, y: p.location.y, z: p.location.z }));
  som(p.dimension, "portal.travel", p.location, 0.5, 1.2);
  particula(p.dimension, "minecraft:portal_reverse_particle", p.location);
  const info = infoReino(id);
  if (info && info.pronta) return chegar(p, id, info);
  p.teleport({ x: c.x + 0.5, y: 250, z: c.z + 0.5 }, { dimension: ow() });
  p.onScreenDisplay.setTitle("§5" + DADOS.reinos[id].nome, { subtitle: "§7o véu se abre...", fadeInDuration: 5, stayDuration: 200, fadeOutDuration: 10 });
  nevoa(p, id);
  esperar(p, id, c, 0);
}

function esperar(p, id, c, tentativa) {
  system.runTimeout(() => {
    try {
      if (!p.isValid()) return;
    } catch (e) {
      return;
    }
    const info = infoReino(id);
    if (info && info.pronta) return chegar(p, id, info);
    const l = p.location;
    if (Math.abs(l.x - c.x) > 4 || Math.abs(l.z - c.z) > 4 || l.y < 200) p.teleport({ x: c.x + 0.5, y: 250, z: c.z + 0.5 }, { dimension: ow() });
    efeito(p, "slow_falling", 100, 0, false);
    efeito(p, "resistance", 100, 4, false);
    if (tentativa === 0) {
      try {
        ow().runCommand(`tickingarea add circle ${c.x} ${Y_REINO} ${c.z} 3 sp_reino_${id} true`);
      } catch (e) {
        /* já existe */
      }
    }
    if (!construindo.has(id) && carregado(ow(), { x: c.x, z: c.z }, MEIO_REINO)) {
      construindo.add(id);
      const centro = { x: c.x, y: Y_REINO, z: c.z };
      system.runJob(
        (function* () {
          try {
            yield* gerarReino(new Obra(ow(), centro), DADOS.reinos[id]);
            world.setDynamicProperty("sp:reino_" + id, JSON.stringify({ ...centro, pronta: true }));
          } finally {
            construindo.delete(id);
          }
        })(),
      );
    }
    if (tentativa > 600) {
      p.sendMessage("§cO véu não se abriu. Tente de novo pelo Portal Violeta.");
      voltar(p);
      return;
    }
    esperar(p, id, c, tentativa + 1);
  }, 10);
}

function chegar(p, id, info) {
  const destino = { x: info.x + REINO_CHEGADA.x + 0.5, y: info.y + REINO_CHEGADA.y, z: info.z + REINO_CHEGADA.z + 0.5 };
  p.teleport(destino, { dimension: ow(), facingLocation: { x: info.x, y: info.y + 1, z: info.z } });
  nevoa(p, id);
  noReino.set(p.id, id);
  const r = DADOS.reinos[id];
  system.runTimeout(() => {
    p.onScreenDisplay.setTitle("§5" + r.nome, { subtitle: "§7" + r.desc.split(".")[0], fadeInDuration: 10, stayDuration: 70, fadeOutDuration: 20 });
    som(p.dimension, id === "cinzas" ? "mob.blaze.breathe" : id === "gelo" ? "mob.stray.ambient" : "ambient.cave", p.location, 1, 0.7);
  }, 10);
  entrouNoReino(p, id);
}

/** @param {import("@minecraft/server").Player} p */
export function voltar(p) {
  let ret;
  try {
    const v = p.getDynamicProperty("sp:retorno");
    ret = typeof v === "string" ? JSON.parse(v) : undefined;
  } catch (e) {
    ret = undefined;
  }
  const a = infoAcademia();
  const destino = a ? { x: a.x + ACADEMIA_PORTAL.x + 2.5, y: a.y + 0.1, z: a.z + ACADEMIA_PORTAL.z + 0.5 } : ret || world.getDefaultSpawnLocation();
  nevoa(p, undefined);
  noReino.delete(p.id);
  esperaPortal.set(p.id, system.currentTick + 100);
  p.teleport(destino, { dimension: ow() });
  som(p.dimension, "portal.travel", destino, 0.4, 1.5);
}

// ---------------------------------------------------------------------------
// Laço: portal, Pedra do Retorno, névoa, monstros e chefes
// ---------------------------------------------------------------------------

/** Chamado a cada ~1 s. */
export function tickReinos() {
  const spawn = world.getDefaultSpawnLocation();
  const a = infoAcademia();
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== "minecraft:overworld") continue;
    const l = p.location;
    const id = reinoEm(l.x, l.z, spawn);
    // névoa: entra e sai junto com o jogador
    if (id && noReino.get(p.id) !== id) {
      noReino.set(p.id, id);
      nevoa(p, id);
    } else if (!id && noReino.has(p.id)) {
      noReino.delete(p.id);
      nevoa(p, undefined);
    }
    const espera = esperaPortal.get(p.id) || 0;
    if (system.currentTick < espera) continue;
    // Portal Violeta
    if (a && !id) {
      const px = a.x + ACADEMIA_PORTAL.x + 0.5, pz = a.z + ACADEMIA_PORTAL.z + 0.5;
      if (Math.abs(l.x - px) < 1.2 && Math.abs(l.z - pz) < 1.2 && Math.abs(l.y - a.y) < 2) {
        esperaPortal.set(p.id, system.currentTick + 120);
        particula(p.dimension, "minecraft:portal_reverse_particle", l);
        system.run(() => telaPortal(p).catch(() => {}));
      }
    }
    if (!id) continue;
    const info = infoReino(id);
    if (!info) continue;
    // Pedra do Retorno
    const rx = info.x + REINO_RETORNO.x + 0.5, rz = info.z + REINO_RETORNO.z + 0.5;
    if (Math.abs(l.x - rx) < 1.2 && Math.abs(l.z - rz) < 1.2 && Math.abs(l.y - info.y) < 2) {
      esperaPortal.set(p.id, system.currentTick + 100);
      voltar(p);
      continue;
    }
    if (dist(l, { x: rx, y: info.y, z: rz }) < 6 && system.currentTick % 40 < 20) {
      p.onScreenDisplay.setActionBar("§5Pise na pedra roxa para voltar à Academia");
    }
    povoarReino(p, id, info);
  }
}

function povoarReino(p, id, info) {
  const dim = p.dimension;
  const r = DADOS.reinos[id];
  if (p.getGameMode() === GameMode.creative) return;
  // monstros do reino
  if (system.currentTick % 200 < 20) {
    let n = 0;
    try {
      n = dim.getEntities({ families: ["sp_monstro"], location: info, maxDistance: MEIO_REINO + 4 }).length;
    } catch (e) {
      return;
    }
    if (n < 5) {
      const tipo = r.monstros[Math.floor(Math.random() * r.monstros.length)];
      const x = info.x + Math.floor(Math.random() * 56) - 28, z = info.z + Math.floor(Math.random() * 56) - 28;
      if (Math.hypot(x - p.location.x, z - p.location.z) > 10) {
        try {
          dim.spawnEntity(tipo, { x: x + 0.5, y: info.y + 6, z: z + 0.5 });
        } catch (e) {
          /* nada */
        }
      }
    }
  }
  // chefe do reino: surge na arena central quando a história pede (ou se ainda não foi vencido)
  if (r.chefe) {
    const cap = capituloAtual(p);
    const precisa = cap && cap.objetivos.some((o) => o.tipo === "chefe" && o.alvo === r.chefe);
    if (!precisa) return;
    let existe = 0;
    try {
      existe = dim.getEntities({ type: r.chefe, location: info, maxDistance: MEIO_REINO + 10 }).length;
    } catch (e) {
      return;
    }
    if (existe) return;
    if (dist(p.location, info) > 26) return;
    try {
      const b = dim.spawnEntity(r.chefe, { x: info.x + 0.5, y: info.y + 2, z: info.z + 0.5 });
      if (r.chefe === "sp:rei_espectro") b.nameTag = "§bKaldrith, o Rei-Espectro";
      particula(dim, "minecraft:huge_explosion_emitter", { x: info.x, y: info.y + 2, z: info.z });
      som(dim, r.chefe === "sp:dragao_anciao" ? "mob.enderdragon.growl" : "mob.wither.spawn", info, 1, 0.7);
      for (const q of dim.getPlayers({ location: info, maxDistance: 60 })) {
        q.onScreenDisplay.setTitle("§4" + (DADOS.monstros[r.chefe] ? DADOS.monstros[r.chefe].nome : "Chefe"), { subtitle: "§7desperta no coração do reino", fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 20 });
      }
    } catch (e) {
      /* nada */
    }
  }
}

/** Ao renascer fora de um reino, remove a névoa. */
export function aoRenascerReinos(p) {
  const id = reinoEm(p.location.x, p.location.z, world.getDefaultSpawnLocation());
  if (!id) {
    noReino.delete(p.id);
    nevoa(p, undefined);
  }
}

/** Texto do mapa do Diário. */
export function linhasReinos(p) {
  const lib = historiaConcluida(p) ? Object.keys(DADOS.reinos) : reinosLiberados(p);
  return Object.keys(DADOS.reinos).map((id) => (lib.includes(id) ? `§5${DADOS.reinos[id].nome} §7— pelo Portal Violeta` : "§8??? — reino ainda selado"));
}
