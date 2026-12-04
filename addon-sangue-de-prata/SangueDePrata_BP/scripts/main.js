// Sangue de Prata — Caçadores de Monstros
// Ponto de entrada do script: eventos e laço principal.
import { world, system, Player, ItemStack } from "@minecraft/server";
import { DADOS } from "./dados.js";
import { st, salvar, esquecer, vigorMax, toxMax, setCompleto, nivel } from "./estado.js";
import {
  processando, particula, som, vivo, garantirEfeito, efeito, barra, temItemPrefixo, itemSecundario, itemNaMao, darItem, somar, dist,
} from "./util.js";
import {
  golpeJogador, golpeMonstro, lancarRuna, trocarRuna, tickArmadilhas, beberElixir, aplicarOleo, explodirBomba, imuneVeneno,
} from "./combate.js";
import { tickHabilidades, usarRitual } from "./chefes.js";
import { abrirDiario, telaEscolha, progressoContrato, abrirComTentativas } from "./ui.js";

// ---------------------------------------------------------------------------
// Uso de itens
// ---------------------------------------------------------------------------

world.afterEvents.itemUse.subscribe((ev) => {
  const p = ev.source;
  const id = ev.itemStack.typeId;
  if (!id.startsWith("sp:")) return;

  if (id === "sp:diario") return abrirComTentativas(p, abrirDiario);
  if (id === "sp:gravura_runas") return p.isSneaking ? trocarRuna(p) : lancarRuna(p);
  if (id.startsWith("sp:oleo_")) return aplicarOleo(p, id);
  if (id.startsWith("sp:ritual_")) return usarRitual(p, id);
  if (id.startsWith("sp:medalhao_")) return sentidos(p);
});

world.afterEvents.itemCompleteUse.subscribe((ev) => {
  const id = ev.itemStack.typeId;
  if (DADOS.elixires[id]) beberElixir(ev.source, id, (p) => abrirComTentativas(p, telaEscolha));
});

// ---------------------------------------------------------------------------
// Combate
// ---------------------------------------------------------------------------

world.afterEvents.entityHurt.subscribe((ev) => {
  const alvo = ev.hurtEntity;
  if (processando.has(alvo.id)) return;
  const fonte = ev.damageSource;
  const atk = fonte.damagingEntity;
  if (!atk) return;
  try {
    if (atk instanceof Player && fonte.cause === "entityAttack") {
      golpeJogador(atk, alvo, ev.damage);
    } else if (DADOS.monstros[atk.typeId] && (fonte.cause === "entityAttack" || fonte.cause === "projectile")) {
      golpeMonstro(atk, alvo, ev.damage);
    }
  } catch (e) {
    /* alvo deixou de existir */
  }
});

world.afterEvents.entityDie.subscribe((ev) => {
  const morto = ev.deadEntity;
  let tipo;
  try {
    tipo = morto.typeId;
  } catch (e) {
    return;
  }
  const info = DADOS.monstros[tipo];
  if (!info) return;
  const killer = ev.damageSource.damagingEntity;
  let loc, dim;
  try {
    loc = morto.location;
    dim = morto.dimension;
  } catch (e) {
    /* sem localização */
  }
  if (killer instanceof Player) {
    const s = st(killer);
    const novo = !s.kills[tipo];
    s.kills[tipo] = (s.kills[tipo] || 0) + 1;
    s.sujo = true;
    if (novo) killer.sendMessage(`§b[Bestiário] §fNova entrada: §l${info.nome}§r§f. Abra o Diário para ver as fraquezas.`);
    const antes = nivel({ ...s, kills: { ...s.kills, [tipo]: s.kills[tipo] - 1 } });
    if (nivel(s) > antes) {
      killer.sendMessage(`§e§lNível de caçador ${nivel(s)}! §r§7Vigor máximo aumentado.`);
      som(killer.dimension, "random.levelup", killer.location, 1, 1.2);
    }
    if (loc && dim && info.florins > 0) {
      try {
        dim.spawnItem(new ItemStack("sp:florim", info.florins), loc);
      } catch (e) {
        darItem(killer, "sp:florim", info.florins);
      }
    }
    progressoContrato(killer, tipo);
  }
  if (info.chefe) {
    world.sendMessage(`§6§l${info.nome} foi derrotado${killer instanceof Player ? " por " + killer.name : ""}!`);
    if (dim && loc) som(dim, "ui.toast.challenge_complete", loc, 1, 1);
  }
});

// ---------------------------------------------------------------------------
// Bombas
// ---------------------------------------------------------------------------

function aoAcertarProjetil(ev) {
  let tipo;
  try {
    tipo = ev.projectile.typeId;
  } catch (e) {
    return;
  }
  if (!DADOS.bombas[tipo]) return;
  explodirBomba(tipo, ev.dimension, ev.location, ev.source);
}
world.afterEvents.projectileHitBlock.subscribe(aoAcertarProjetil);
world.afterEvents.projectileHitEntity.subscribe(aoAcertarProjetil);

// ---------------------------------------------------------------------------
// Jogadores
// ---------------------------------------------------------------------------

world.afterEvents.playerSpawn.subscribe((ev) => {
  const p = ev.player;
  if (!ev.initialSpawn) return;
  if (p.getDynamicProperty("sp:recebeu") !== true) {
    p.setDynamicProperty("sp:recebeu", true);
    system.runTimeout(() => {
      darItem(p, "sp:diario", 1);
      p.sendMessage("§7§l=== Sangue de Prata ===");
      p.sendMessage("§fVocê recebeu o §6Diário do Caçador§f. Use-o para escolher sua §lescola§r§f, consultar o bestiário e aceitar contratos.");
    }, 60);
  }
});

world.afterEvents.playerLeave.subscribe((ev) => esquecer(ev.playerId));
world.beforeEvents.playerLeave.subscribe((ev) => {
  try {
    salvar(ev.player);
  } catch (e) {
    /* jogador já saiu */
  }
});

/** Sentidos do caçador: destaca monstros próximos ao usar o medalhão. */
function sentidos(p) {
  const s = st(p);
  if (system.currentTick - s.ultimoSentido < 60) return;
  s.ultimoSentido = system.currentTick;
  const raio = s.escola === "cervo" ? 48 : 32;
  const ms = p.dimension.getEntities({ location: p.location, maxDistance: raio, families: ["sp_monstro"] });
  som(p.dimension, "beacon.activate", p.location, 0.6, 1.8);
  if (ms.length === 0) {
    p.sendMessage("§7O medalhão está quieto. Nenhum monstro por perto.");
    return;
  }
  const linhas = ms
    .map((e) => ({ e, d: dist(e.location, p.location) }))
    .sort((a, b) => a.d - b.d)
    .slice(0, 8)
    .map(({ e, d }) => `§c• ${DADOS.monstros[e.typeId]?.nome ?? e.typeId} §7a ${Math.round(d)} blocos`);
  p.sendMessage("§6O medalhão vibra! Monstros sentidos:\n" + linhas.join("\n"));
  for (let k = 0; k < 6; k++) {
    system.runTimeout(() => {
      for (const e of ms) {
        if (!vivo(e)) continue;
        particula(e.dimension, "minecraft:villager_angry", somar(e.location, { x: 0, y: 2.2, z: 0 }));
        particula(e.dimension, "minecraft:endrod", somar(e.location, { x: 0, y: 1, z: 0 }));
      }
    }, k * 10);
  }
}

// ---------------------------------------------------------------------------
// Laço principal (a cada 10 ticks = 0,5 s)
// ---------------------------------------------------------------------------

const EFEITOS_ESCOLA = {
  javali: (p, c) => {
    garantirEfeito(p, "health_boost", 1, 600, 200);
    garantirEfeito(p, "resistance", c ? 1 : 0, 200);
  },
  lince: (p) => {
    garantirEfeito(p, "speed", 0, 200);
    garantirEfeito(p, "jump_boost", 0, 200);
  },
  coruja: (p) => garantirEfeito(p, "night_vision", 0, 600, 260),
};

const TROFEUS = {
  "sp:trofeu_guardiao": (p) => garantirEfeito(p, "regeneration", 0, 200),
  "sp:trofeu_vampiro": (p) => garantirEfeito(p, "night_vision", 0, 600, 260),
  "sp:trofeu_dragao": (p) => {
    garantirEfeito(p, "fire_resistance", 0, 200);
    garantirEfeito(p, "strength", 0, 200);
  },
  "sp:trofeu_rainha": (p) => {
    try {
      p.removeEffect("slowness");
    } catch (e) {
      /* nada */
    }
  },
};

let ciclo = 0;
system.runInterval(() => {
  ciclo++;
  tickArmadilhas();
  if (ciclo % 2 === 0) tickHabilidades();

  for (const p of world.getAllPlayers()) {
    try {
      tickJogador(p);
    } catch (e) {
      /* jogador em transição */
    }
  }
}, 10);

/** @param {import("@minecraft/server").Player} p */
function tickJogador(p) {
  const s = st(p);
  const completo = setCompleto(p, s);
  const vmax = vigorMax(s);
  const tmax = toxMax(s);

  // Vigor
  let regen = 2;
  if (s.escola === "corvo") regen *= completo ? 2 : 1.5;
  s.vigor = Math.min(vmax, s.vigor + regen);

  // Toxicidade
  if (s.tox > 0) s.tox = Math.max(0, s.tox - (s.escola === "coruja" && completo ? 1 : 0.5));
  if (s.tox > tmax) {
    efeito(p, "nausea", 200, 0, false);
    if (ciclo % 4 === 0) {
      efeito(p, "poison", 40, 0, false);
      if (s.avisoTox < system.currentTick) {
        p.sendMessage("§c§lOVERDOSE! §r§cSeu corpo não suporta tantas toxinas. Beba um antídoto ou espere.");
        s.avisoTox = system.currentTick + 200;
      }
    }
  }
  if (imuneVeneno(p)) {
    try {
      p.removeEffect("poison");
    } catch (e) {
      /* nada */
    }
  }

  // Passivas (a cada 2 s)
  if (ciclo % 4 === 0) {
    const fx = EFEITOS_ESCOLA[s.escola];
    if (fx) fx(p, completo);
    const off = itemSecundario(p);
    if (off && TROFEUS[off.typeId]) TROFEUS[off.typeId](p);
  }

  // Medalhão e HUD
  let alerta = "";
  if (s.escola || ciclo % 2 === 0) {
    const med = temItemPrefixo(p, "sp:medalhao_");
    if (med) {
      const raio = s.escola === "cervo" ? 32 : 16;
      const n = p.dimension.getEntities({ location: p.location, maxDistance: raio, families: ["sp_monstro"] }).length;
      if (n > 0) {
        alerta = ` §c§l(!) Medalhão vibra: ${n}`;
        if (ciclo % 6 === 0) som(p.dimension, "note.bass", p.location, 0.25, 0.5);
      }
    }
    const mao = itemNaMao(p);
    const runaVisivel = mao && mao.typeId === "sp:gravura_runas";
    if (s.escola) {
      let hud = `§bVigor ${barra(s.vigor, vmax, 12, "§b")} §aTox ${barra(s.tox, tmax, 8, s.tox > tmax ? "§c" : "§a")}`;
      if (runaVisivel) hud += ` §7| §f${DADOS.runas[s.runa].nome}`;
      if (s.oleo) hud += ` §7| §6Óleo ${s.oleoCargas}`;
      hud += alerta;
      p.onScreenDisplay.setActionBar(hud);
    } else if (alerta) {
      p.onScreenDisplay.setActionBar(alerta.trim());
    }
  }

  if (ciclo % 20 === 0) s.sujo = true;
  if (ciclo % 20 === 0) salvar(p);
}

console.warn("[Sangue de Prata] Script carregado: " + Object.keys(DADOS.monstros).length + " monstros.");
