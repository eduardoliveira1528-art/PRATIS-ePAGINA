// Combate: espadas de prata, óleos, escolas, runas, elixires e bombas
import { Player, EntityDamageCause, system } from "@minecraft/server";
import { DADOS } from "./dados.js";
import { st, toxMax, setCompleto, segurandoPrata } from "./estado.js";
import {
  particula, som, vivo, temFamilia, danoExtra, danoMagico, curar, efeito, horizontal, dist, somar,
  itemSecundario, consumirMao,
} from "./util.js";

const EXCLUIR = ["player", "villager", "wandering_trader", "inanimate", "sp_bomba"];
const NAO_VIVOS = ["minecraft:item", "minecraft:xp_orb", "minecraft:arrow", "minecraft:small_fireball", "minecraft:fireball"];

/** @param {import("@minecraft/server").Entity} e */
function infoMonstro(e) {
  return DADOS.monstros[e.typeId];
}

// ---------------------------------------------------------------------------
// Golpes corpo a corpo
// ---------------------------------------------------------------------------

/** O jogador acertou algo com um golpe corpo a corpo. */
export function golpeJogador(p, alvo, dano) {
  const s = st(p);
  const info = infoMonstro(alvo);
  const completo = setCompleto(p, s);
  const prata = segurandoPrata(p);
  let mult = 1;
  let flat = 0;
  const avisos = [];

  if (info) {
    if (prata) {
      mult += 0.6;
      flat += 2;
    } else if (info.cat === "espectro" || info.cat === "vampirico") {
      // lâminas comuns mal ferem espectros e vampiros
      mult -= 0.5;
      if (Math.random() < 0.25) avisos.push("§7A lâmina de aço atravessa a criatura... use §fprata§7!");
    }
    if (s.escola === "lince") mult += completo ? 0.5 : 0.3;
    if (s.escola === "lobo") mult += completo ? 0.25 : 0.15;
    if (s.escola === "garca" && (info.cat === "necrofago" || info.cat === "hibrido")) mult += 0.3;
    if (s.oleo && s.oleoCargas > 0 && s.oleo === info.cat) {
      mult += 0.5;
      s.oleoCargas -= 1;
      s.sujo = true;
      particula(alvo.dimension, "minecraft:critical_hit_emitter", alvo.location);
      if (s.oleoCargas === 0) {
        avisos.push("§6O óleo da lâmina se esgotou.");
        s.oleo = "";
      }
    }
  } else if (prata && temFamilia(alvo, "undead")) {
    mult += 0.3;
  }

  if (s.escola === "gato") {
    const chance = completo ? 0.35 : 0.25;
    if (Math.random() < chance) {
      mult += 1.0;
      particula(alvo.dimension, "minecraft:critical_hit_emitter", somar(alvo.location, { x: 0, y: 1, z: 0 }));
      som(alvo.dimension, "random.anvil_land", alvo.location, 0.4, 1.8);
      p.onScreenDisplay.setActionBar("§e§lGOLPE CRÍTICO!");
    }
  }
  if (s.escola === "vibora" && vivo(alvo)) {
    efeito(alvo, "poison", 80, completo ? 1 : 0);
  }

  const extra = dano * (mult - 1) + flat;
  if (extra > 0) danoExtra(alvo, extra, p);
  else if (extra < 0) curar(alvo, -extra);

  const total = Math.max(0, dano + extra);
  let roubo = 0;
  if (s.sedeAte > system.currentTick) roubo += 0.25;
  const off = itemSecundario(p);
  if (off && off.typeId === "sp:trofeu_vampiro") roubo += 0.1;
  if (roubo > 0) curar(p, total * roubo);

  for (const a of avisos) p.sendMessage(a);
}

/** Um monstro do addon acertou algo. */
export function golpeMonstro(m, alvo, dano) {
  const efs = DADOS.aoAcertar[m.typeId];
  if (efs && vivo(alvo)) {
    for (const [ef, dur, amp] of efs) {
      if (alvo instanceof Player && ef === "poison" && imuneVeneno(alvo)) continue;
      efeito(alvo, ef, dur, amp);
    }
  }
  const roubo = DADOS.rouboVida[m.typeId];
  if (roubo) {
    curar(m, dano * roubo);
    particula(m.dimension, "minecraft:heart_particle", somar(m.location, { x: 0, y: 2, z: 0 }));
  }
}

/** @param {import("@minecraft/server").Player} p */
export function imuneVeneno(p) {
  const s = st(p);
  if (s.escola === "vibora") return true;
  const off = itemSecundario(p);
  return !!off && off.typeId === "sp:trofeu_rainha";
}

// ---------------------------------------------------------------------------
// Runas
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
function alvosEmCone(p, alcance, cosMin) {
  const dir = p.getViewDirection();
  const o = p.getHeadLocation();
  const l = Math.sqrt(dir.x * dir.x + dir.z * dir.z) || 1;
  return p.dimension
    .getEntities({ location: p.location, maxDistance: alcance, excludeFamilies: EXCLUIR, excludeTypes: NAO_VIVOS })
    .filter((e) => {
      if (e.id === p.id || !vivo(e)) return false;
      const dx = e.location.x - o.x, dz = e.location.z - o.z;
      const d = Math.sqrt(dx * dx + dz * dz) || 0.01;
      return (dx * dir.x + dz * dir.z) / (d * l) >= cosMin;
    });
}

/** @param {import("@minecraft/server").Player} p @param {import("@minecraft/server").Entity} e */
/** Nível de aprimoramento das runas (0 a 5), comprado com a Arquimaga da Academia. */
export function nivelRunas(p) {
  const v = p.getDynamicProperty("sp:runa_nivel");
  return typeof v === "number" ? v : 0;
}

function danoRuna(p, s, e, base, runaId) {
  let d = base * (1 + 0.2 * nivelRunas(p));
  if (s.escola === "grifo") d *= 1.5;
  const info = infoMonstro(e);
  if (info && info.runa === runaId) d *= 1.5;
  danoMagico(e, d, p);
}

/** Armadilhas ativas da Runa do Grilhão */
export const armadilhas = [];

/** @param {import("@minecraft/server").Player} p */
export function trocarRuna(p) {
  const s = st(p);
  s.runa = (s.runa + 1) % DADOS.runas.length;
  s.sujo = true;
  const r = DADOS.runas[s.runa];
  p.onScreenDisplay.setActionBar(`§bRuna selecionada: §f${r.nome} §7(${r.custo} de Vigor)`);
  som(p.dimension, "random.click", p.location, 0.6, 1.4);
}

/** @param {import("@minecraft/server").Player} p */
export function lancarRuna(p) {
  const s = st(p);
  const t = system.currentTick;
  if (t - s.ultimoCast < 12) return;
  const r = DADOS.runas[s.runa];
  if (s.vigor < r.custo) {
    p.onScreenDisplay.setActionBar("§cVigor insuficiente para " + r.nome);
    som(p.dimension, "note.bass", p.location, 0.8, 0.6);
    return;
  }
  s.vigor -= r.custo;
  s.ultimoCast = t;
  s.sujo = true;
  const dim = p.dimension;
  const dir = p.getViewDirection();
  const cab = p.getHeadLocation();

  switch (r.id) {
    case "vento": {
      for (let i = 1; i <= 7; i++) particula(dim, "minecraft:knockback_roar_particle", somar(cab, dir, i));
      som(dim, "mob.enderdragon.flap", p.location, 1, 1.3);
      for (const e of alvosEmCone(p, 7, 0.55)) {
        const h = horizontal(p.location, e.location);
        try {
          e.applyKnockback(h.x, h.z, 2.6, 0.55);
        } catch (err) {
          /* sem física */
        }
        danoRuna(p, s, e, 3, "vento");
      }
      break;
    }
    case "brasa": {
      for (let i = 1; i <= 6; i++) {
        particula(dim, "minecraft:basic_flame_particle", somar(cab, dir, i));
        particula(dim, "minecraft:mobflame_single", somar(cab, dir, i + 0.5));
      }
      som(dim, "mob.blaze.shoot", p.location, 1, 0.9);
      for (const e of alvosEmCone(p, 6, 0.65)) {
        try {
          e.setOnFire(s.escola === "grifo" ? 8 : 5, true);
        } catch (err) {
          /* imune a fogo */
        }
        danoRuna(p, s, e, 4, "brasa");
      }
      break;
    }
    case "egide": {
      const dur = s.escola === "grifo" ? 300 : 200;
      efeito(p, "absorption", dur, 1);
      efeito(p, "resistance", 100, 0);
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2;
        particula(dim, "minecraft:totem_particle", { x: p.location.x + Math.cos(a), y: p.location.y + 1, z: p.location.z + Math.sin(a) });
      }
      som(dim, "random.orb", p.location, 1, 0.7);
      break;
    }
    case "grilhao": {
      let loc = p.location;
      try {
        const hit = p.getBlockFromViewDirection({ maxDistance: 10 });
        if (hit) loc = { x: hit.block.location.x + 0.5, y: hit.block.location.y + 1, z: hit.block.location.z + 0.5 };
      } catch (err) {
        /* usa a posição do jogador */
      }
      armadilhas.push({ dim, loc, ate: t + (s.escola === "grifo" ? 300 : 200), dono: p });
      som(dim, "random.anvil_use", loc, 0.6, 1.6);
      break;
    }
    case "encanto": {
      const hits = p.getEntitiesFromViewDirection({ maxDistance: 18, excludeFamilies: EXCLUIR, excludeTypes: NAO_VIVOS });
      const alvo = hits.map((h) => h.entity).find((e) => vivo(e));
      if (!alvo) {
        p.onScreenDisplay.setActionBar("§7A Runa do Encanto não encontrou um alvo.");
        s.vigor += r.custo * 0.5;
        break;
      }
      const info = infoMonstro(alvo);
      const fraco = info && info.runa === "encanto";
      const dur = (fraco ? 240 : 160) * (s.escola === "grifo" ? 1.5 : 1);
      efeito(alvo, "slowness", dur, fraco ? 3 : 2);
      efeito(alvo, "weakness", dur, 1);
      efeito(alvo, "blindness", dur, 0);
      for (let i = 0; i < 5; i++) particula(dim, "minecraft:villager_angry", somar(alvo.location, { x: 0, y: 2 + i * 0.2, z: 0 }));
      som(dim, "mob.evocation_illager.cast_spell", alvo.location, 1, 1.2);
      p.onScreenDisplay.setActionBar("§d" + (info ? info.nome : "O alvo") + " foi encantado!");
      break;
    }
  }
}

/** Processa armadilhas do Grilhão (chamado a cada 10 ticks). */
export function tickArmadilhas() {
  const t = system.currentTick;
  for (let i = armadilhas.length - 1; i >= 0; i--) {
    const a = armadilhas[i];
    if (t > a.ate) {
      armadilhas.splice(i, 1);
      continue;
    }
    try {
      for (let k = 0; k < 10; k++) {
        const ang = (k / 10) * Math.PI * 2 + t * 0.05;
        particula(a.dim, "minecraft:endrod", { x: a.loc.x + Math.cos(ang) * 3.5, y: a.loc.y + 0.2, z: a.loc.z + Math.sin(ang) * 3.5 });
      }
      for (const e of a.dim.getEntities({ location: a.loc, maxDistance: 3.8, families: ["sp_monstro"] })) {
        efeito(e, "slowness", 30, 4, false);
        efeito(e, "weakness", 30, 1, false);
        const info = infoMonstro(e);
        if (info && info.runa === "grilhao" && t % 20 === 0) danoMagico(e, 2, vivo(a.dono) ? a.dono : undefined);
      }
    } catch (err) {
      armadilhas.splice(i, 1);
    }
  }
}

// ---------------------------------------------------------------------------
// Alquimia
// ---------------------------------------------------------------------------

const NEGATIVOS = ["poison", "wither", "weakness", "slowness", "nausea", "blindness", "hunger", "mining_fatigue", "darkness"];

/** @param {import("@minecraft/server").Player} p */
export function beberElixir(p, id, abrirEscolha) {
  const e = DADOS.elixires[id];
  if (!e) return;
  const s = st(p);
  const mult = s.escola === "manticora" ? 2 : s.escola === "lobo" ? 1.25 : 1;
  for (const [ef, dur, amp] of e.efeitos) {
    efeito(p, ef, ef === "instant_health" ? 1 : dur * mult, amp);
  }
  if (e.especial === "sede") {
    s.sedeAte = system.currentTick + 900 * mult;
    p.sendMessage("§4Sede de Sangue: §7seus golpes recuperam vida.");
  } else if (e.especial === "antidoto") {
    for (const n of NEGATIVOS) {
      try {
        p.removeEffect(n);
      } catch (err) {
        /* sem efeito */
      }
    }
    s.tox = Math.max(0, s.tox - 50);
    p.sendMessage("§aO antídoto limpa seu sangue.");
  } else if (e.especial === "mutacao") {
    s.escola = "";
    s.tox = 0;
    s.sujo = true;
    p.sendMessage("§5As mutações se desfazem... escolha uma nova escola.");
    system.runTimeout(() => abrirEscolha(p), 20);
    return;
  }
  s.tox += e.tox;
  s.sujo = true;
  const max = toxMax(s);
  if (s.tox > max * 0.8) p.sendMessage(`§c§lToxicidade alta! §r§c(${Math.round(s.tox)}/${max}) Cuidado com a overdose.`);
  som(p.dimension, "random.drink", p.location, 0.8, 1);
}

/** @param {import("@minecraft/server").Player} p */
export function aplicarOleo(p, id) {
  const cat = id.replace("sp:oleo_", "");
  const c = DADOS.categorias[cat];
  if (!c) return;
  const s = st(p);
  s.oleo = cat;
  s.oleoCargas = 40;
  s.sujo = true;
  consumirMao(p);
  p.sendMessage(`§6Você aplicou §fÓleo contra ${c.nome}§6: +50% de dano contra ${c.nome.toLowerCase()} por 40 golpes.`);
  som(p.dimension, "bucket.fill_lava", p.location, 0.6, 1.5);
}

// ---------------------------------------------------------------------------
// Bombas
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Dimension} dim */
export function explodirBomba(tipo, dim, loc, fonte) {
  const b = DADOS.bombas[tipo];
  if (!b) return;
  let mult = 1;
  if (fonte instanceof Player && st(fonte).escola === "vibora") mult = 1.5;
  const fraco = (e) => {
    const i = infoMonstro(e);
    return i && i.bomba === b.id;
  };
  const alvos = (raio) =>
    dim.getEntities({ location: loc, maxDistance: raio, excludeFamilies: EXCLUIR, excludeTypes: NAO_VIVOS }).filter((e) => vivo(e));

  switch (b.id) {
    case "bomba_prata": {
      for (let i = 0; i < 16; i++) particula(dim, "minecraft:endrod", somar(loc, { x: Math.random() * 4 - 2, y: Math.random() * 2, z: Math.random() * 4 - 2 }));
      som(dim, "random.glass", loc, 1, 0.8);
      for (const e of alvos(4.5)) {
        if (!temFamilia(e, "sp_monstro") && !temFamilia(e, "undead")) continue;
        danoMagico(e, (fraco(e) ? 14 : 6) * mult, fonte);
        if (fraco(e)) efeito(e, "slowness", 100, 2);
        try {
          e.removeEffect("invisibility");
        } catch (err) {
          /* nada */
        }
      }
      break;
    }
    case "bomba_fogo": {
      particula(dim, "minecraft:large_explosion", loc);
      for (let i = 0; i < 20; i++) particula(dim, "minecraft:basic_flame_particle", somar(loc, { x: Math.random() * 5 - 2.5, y: Math.random() * 1.5, z: Math.random() * 5 - 2.5 }));
      som(dim, "mob.ghast.fireball", loc, 1, 1);
      for (const e of alvos(4)) {
        try {
          e.setOnFire(6, true);
        } catch (err) {
          /* imune */
        }
        danoMagico(e, (fraco(e) ? 9 : 4) * mult, fonte);
      }
      break;
    }
    case "bomba_gelo": {
      for (let i = 0; i < 20; i++) particula(dim, "minecraft:snowflake_particle", somar(loc, { x: Math.random() * 6 - 3, y: Math.random() * 2, z: Math.random() * 6 - 3 }));
      som(dim, "random.glass", loc, 1, 1.4);
      for (const e of alvos(4.5)) {
        efeito(e, "slowness", 120, 3);
        efeito(e, "mining_fatigue", 120, 1);
        try {
          e.extinguishFire(true);
        } catch (err) {
          /* nada */
        }
        danoMagico(e, (fraco(e) ? 12 : 3) * mult, fonte, EntityDamageCause.freezing);
      }
      break;
    }
    case "bomba_estilhaco": {
      try {
        dim.createExplosion(loc, 2.5, { breaksBlocks: false, causesFire: false, source: fonte });
      } catch (err) {
        particula(dim, "minecraft:huge_explosion_emitter", loc);
      }
      for (const e of alvos(4)) {
        if (fraco(e)) danoMagico(e, 6 * mult, fonte);
        else if (mult > 1) danoMagico(e, 3, fonte);
      }
      break;
    }
  }
}

export { dist };
