// Habilidades especiais de monstros e chefes + rituais de invocação
import { world, system, GameMode, EntityDamageCause } from "@minecraft/server";
import { DADOS } from "./dados.js";
import {
  particula, som, vivo, vida, curar, efeito, danoMagico, horizontal, dist, somar, todasDimensoes, consumirMao,
} from "./util.js";

const recargas = new Map(); // id da entidade -> { chave: tick }

/** @param {import("@minecraft/server").Entity} e */
function pronto(e, chave, intervalo) {
  let r = recargas.get(e.id);
  if (!r) {
    r = {};
    recargas.set(e.id, r);
  }
  const t = system.currentTick;
  if (r[chave] === undefined) {
    // primeira vez: espera um pouco para não disparar tudo junto
    r[chave] = t + Math.floor(Math.random() * intervalo * 0.5);
    return false;
  }
  if (t < r[chave]) return false;
  r[chave] = t + intervalo;
  return true;
}

/** @param {import("@minecraft/server").Entity} e */
function jogadoresPerto(e, raio) {
  return e.dimension.getPlayers({
    location: e.location,
    maxDistance: raio,
    excludeGameModes: [GameMode.creative, GameMode.spectator],
  });
}

/** @param {import("@minecraft/server").Entity} e */
function maisProximo(e, raio) {
  const ps = jogadoresPerto(e, raio);
  let melhor, md = 1e9;
  for (const p of ps) {
    const d = dist(p.location, e.location);
    if (d < md) {
      md = d;
      melhor = p;
    }
  }
  return melhor;
}

/** @param {import("@minecraft/server").Entity} e */
function contar(e, tipo, raio) {
  return e.dimension.getEntities({ location: e.location, maxDistance: raio, type: tipo }).length;
}

/** @param {import("@minecraft/server").Entity} e */
function invocar(e, tipo, qtd, raio = 3) {
  for (let i = 0; i < qtd; i++) {
    const a = Math.random() * Math.PI * 2;
    const loc = { x: e.location.x + Math.cos(a) * raio, y: e.location.y + 0.5, z: e.location.z + Math.sin(a) * raio };
    try {
      e.dimension.spawnEntity(tipo, loc);
      particula(e.dimension, "minecraft:huge_explosion_emitter", loc);
    } catch (err) {
      /* local inválido */
    }
  }
}

/** @param {import("@minecraft/server").Entity} e */
function pancada(e, raio, dano, empurrao, altura, particulaNome) {
  for (const p of jogadoresPerto(e, raio)) {
    const h = horizontal(e.location, p.location);
    danoMagico(p, dano, e, EntityDamageCause.entityAttack);
    try {
      p.applyKnockback(h.x, h.z, empurrao, altura);
    } catch (err) {
      /* nada */
    }
  }
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2;
    particula(e.dimension, particulaNome, { x: e.location.x + Math.cos(a) * raio * 0.7, y: e.location.y + 0.2, z: e.location.z + Math.sin(a) * raio * 0.7 });
  }
  som(e.dimension, "random.explode", e.location, 0.7, 0.6);
}

/** @param {import("@minecraft/server").Entity} e @param {import("@minecraft/server").Entity} alvo */
function teleportarAtras(e, alvo) {
  const d = alvo.getViewDirection();
  const l = Math.sqrt(d.x * d.x + d.z * d.z) || 1;
  const destino = { x: alvo.location.x - (d.x / l) * 2, y: alvo.location.y, z: alvo.location.z - (d.z / l) * 2 };
  particula(e.dimension, "minecraft:large_explosion", e.location);
  try {
    e.teleport(destino, { facingLocation: alvo.location });
  } catch (err) {
    return;
  }
  particula(e.dimension, "minecraft:large_explosion", destino);
  som(e.dimension, "mob.endermen.portal", destino, 1, 0.6);
}

/** @param {import("@minecraft/server").Entity} e @param {import("@minecraft/server").Entity} alvo */
function sopro(e, alvo, alcance, dano) {
  const o = somar(e.location, { x: 0, y: 2, z: 0 });
  const dx = alvo.location.x - o.x, dy = alvo.location.y + 1 - o.y, dz = alvo.location.z - o.z;
  const l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1;
  const dir = { x: dx / l, y: dy / l, z: dz / l };
  for (let i = 1; i <= alcance; i++) {
    const pt = somar(o, dir, i);
    particula(e.dimension, "minecraft:basic_flame_particle", pt);
    particula(e.dimension, "minecraft:mobflame_single", pt);
  }
  som(e.dimension, "mob.enderdragon.growl", e.location, 1, 1.2);
  for (const p of jogadoresPerto(e, alcance + 2)) {
    // distância do jogador à linha do sopro
    const vx = p.location.x - o.x, vy = p.location.y + 1 - o.y, vz = p.location.z - o.z;
    const proj = vx * dir.x + vy * dir.y + vz * dir.z;
    if (proj < 0 || proj > alcance + 1) continue;
    const px = vx - dir.x * proj, py = vy - dir.y * proj, pz = vz - dir.z * proj;
    if (Math.sqrt(px * px + py * py + pz * pz) <= 3) {
      try {
        p.setOnFire(5, true);
      } catch (err) {
        /* resistente */
      }
      danoMagico(p, dano, e, EntityDamageCause.fire);
    }
  }
}

/** @param {import("@minecraft/server").Entity} e @param {import("@minecraft/server").Entity} alvo */
function bolaDeFogo(e, alvo) {
  const o = somar(e.location, { x: 0, y: 2.5, z: 0 });
  const dx = alvo.location.x - o.x, dy = alvo.location.y + 1 - o.y, dz = alvo.location.z - o.z;
  const l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1;
  try {
    const fb = e.dimension.spawnEntity("minecraft:small_fireball", somar(o, { x: dx / l, y: dy / l, z: dz / l }, 2));
    /** @type {import("@minecraft/server").EntityProjectileComponent} */
    const proj = /** @type {any} */ (fb.getComponent("minecraft:projectile"));
    if (proj) {
      proj.owner = e;
      proj.shoot({ x: (dx / l) * 1.4, y: (dy / l) * 1.4, z: (dz / l) * 1.4 });
    }
  } catch (err) {
    /* nada */
  }
}

/** @param {import("@minecraft/server").Entity} alvo */
function teia(alvo) {
  const loc = { x: Math.floor(alvo.location.x), y: Math.floor(alvo.location.y), z: Math.floor(alvo.location.z) };
  efeito(alvo, "slowness", 80, 4);
  for (let i = 0; i < 8; i++) particula(alvo.dimension, "minecraft:white_smoke_particle", somar(alvo.location, { x: 0, y: i * 0.25, z: 0 }));
  try {
    const bl = alvo.dimension.getBlock(loc);
    if (bl && bl.isAir) {
      bl.setType("minecraft:web");
      system.runTimeout(() => {
        try {
          const b2 = alvo.dimension.getBlock(loc);
          if (b2 && b2.typeId === "minecraft:web") b2.setType("minecraft:air");
        } catch (err) {
          /* chunk descarregado */
        }
      }, 100);
    }
  } catch (err) {
    /* fora do mundo */
  }
}

/** Executa as habilidades de uma entidade com a família sp_hab. */
function habilidade(e) {
  const t = e.typeId;
  const h = vida(e);
  const metade = h ? h.currentValue < h.effectiveMax * 0.5 : false;

  switch (t) {
    case "sp:banshee": {
      const alvo = maisProximo(e, 10);
      if (alvo && pronto(e, "grito", 160)) {
        som(e.dimension, "mob.ghast.scream", e.location, 1.5, 0.6);
        for (let i = 0; i < 10; i++) particula(e.dimension, "minecraft:soul_particle", somar(e.location, { x: Math.random() * 4 - 2, y: 1 + Math.random() * 2, z: Math.random() * 4 - 2 }));
        for (const p of jogadoresPerto(e, 10)) {
          efeito(p, "weakness", 160, 1);
          efeito(p, "nausea", 120, 0);
          danoMagico(p, 3, e);
        }
      }
      break;
    }
    case "sp:lobisomem": {
      const fogo = e.getComponent("minecraft:onfire");
      if (h && !fogo && h.currentValue < h.effectiveMax) curar(e, 1);
      if (maisProximo(e, 16) && pronto(e, "uivo", 400)) {
        som(e.dimension, "mob.wolf.howl", e.location, 2, 0.6);
        efeito(e, "speed", 200, 1);
        efeito(e, "strength", 200, 0);
      }
      break;
    }
    case "sp:troll_pedra": {
      if (maisProximo(e, 4.5) && pronto(e, "pancada", 140)) pancada(e, 4.5, 6, 1.2, 0.6, "minecraft:large_explosion");
      break;
    }
    case "sp:ciclope": {
      if (maisProximo(e, 6) && pronto(e, "pisao", 160)) {
        pancada(e, 6, 8, 1.0, 1.0, "minecraft:huge_explosion_emitter");
        for (const p of jogadoresPerto(e, 6)) efeito(p, "slowness", 80, 2);
      }
      break;
    }
    case "sp:golem_runas": {
      if (maisProximo(e, 5) && pronto(e, "sismo", 140)) pancada(e, 5, 6, 1.6, 0.5, "minecraft:endrod");
      break;
    }
    case "sp:vampiro": {
      const alvo = maisProximo(e, 16);
      if (alvo && dist(alvo.location, e.location) > 4 && pronto(e, "nevoa", 160)) {
        teleportarAtras(e, alvo);
        efeito(alvo, "darkness", 60, 0);
      }
      break;
    }
    case "sp:guardiao_bosque": {
      const alvo = maisProximo(e, 24);
      if (!alvo) break;
      if (pronto(e, "lobos", 240) && contar(e, "sp:lobo_sombrio", 24) < 6) {
        som(e.dimension, "mob.wolf.howl", e.location, 2, 0.5);
        invocar(e, "sp:lobo_sombrio", 2);
      }
      if (pronto(e, "raizes", 140)) {
        som(e.dimension, "dig.grass", e.location, 2, 0.5);
        for (const p of jogadoresPerto(e, 12)) {
          efeito(p, "slowness", 60, 3);
          danoMagico(p, 3, e);
          for (let i = 0; i < 6; i++) particula(e.dimension, "minecraft:villager_happy", somar(p.location, { x: Math.random() - 0.5, y: i * 0.3, z: Math.random() - 0.5 }));
        }
      }
      if (metade && pronto(e, "cura", 200)) {
        curar(e, 20);
        particula(e.dimension, "minecraft:totem_particle", somar(e.location, { x: 0, y: 2, z: 0 }));
      }
      break;
    }
    case "sp:vampiro_ancestral": {
      const alvo = maisProximo(e, 24);
      if (!alvo) break;
      if (pronto(e, "teleporte", 180)) teleportarAtras(e, alvo);
      if (pronto(e, "morcegos", 280) && contar(e, "sp:morcego_vampiro", 24) < 8) invocar(e, "sp:morcego_vampiro", 3);
      if (metade && pronto(e, "dreno", 120)) {
        som(e.dimension, "mob.evocation_illager.prepare_attack", e.location, 1.5, 0.6);
        let drenado = 0;
        for (const p of jogadoresPerto(e, 8)) {
          danoMagico(p, 4, e);
          drenado += 4;
          for (let i = 0; i < 6; i++) particula(e.dimension, "minecraft:heart_particle", somar(p.location, { x: 0, y: 1 + i * 0.2, z: 0 }));
        }
        curar(e, drenado * 2);
      }
      break;
    }
    case "sp:dragao_anciao": {
      const alvo = maisProximo(e, 28);
      if (!alvo) break;
      const d = dist(alvo.location, e.location);
      if (d < 16 && pronto(e, "sopro", 100)) sopro(e, alvo, Math.min(14, Math.ceil(d) + 2), 6);
      if (d > 6 && pronto(e, "bolas", 180)) {
        bolaDeFogo(e, alvo);
        system.runTimeout(() => vivo(e) && vivo(alvo) && bolaDeFogo(e, alvo), 8);
        system.runTimeout(() => vivo(e) && vivo(alvo) && bolaDeFogo(e, alvo), 16);
      }
      if (pronto(e, "asas", 260)) {
        som(e.dimension, "mob.enderdragon.flap", e.location, 2, 0.6);
        for (const p of jogadoresPerto(e, 10)) {
          const hz = horizontal(e.location, p.location);
          try {
            p.applyKnockback(hz.x, hz.z, 2.5, 0.7);
          } catch (err) {
            /* nada */
          }
        }
      }
      break;
    }
    case "sp:rainha_cripta": {
      const alvo = maisProximo(e, 20);
      if (!alvo) break;
      if (pronto(e, "crias", 200) && contar(e, "sp:aranha_cripta", 24) < 6) {
        som(e.dimension, "mob.spider.say", e.location, 2, 0.5);
        invocar(e, "sp:aranha_cripta", 2);
      }
      if (pronto(e, "teia", 120)) teia(alvo);
      break;
    }
  }
}

export function tickHabilidades() {
  for (const dim of todasDimensoes()) {
    let ents;
    try {
      ents = dim.getEntities({ families: ["sp_hab"] });
    } catch (err) {
      continue;
    }
    for (const e of ents) {
      try {
        habilidade(e);
      } catch (err) {
        /* entidade sumiu no meio do tick */
      }
    }
  }
  // limpeza das recargas de entidades que não existem mais
  if (system.currentTick % 1200 === 0) {
    for (const id of recargas.keys()) {
      if (!world.getEntity(id)) recargas.delete(id);
    }
  }
}

/** Usa um item de ritual para invocar um chefe. */
export function usarRitual(p, id) {
  const r = DADOS.rituais[id];
  if (!r) return;
  const info = DADOS.monstros[r.chefe];
  const dir = p.getViewDirection();
  const l = Math.sqrt(dir.x * dir.x + dir.z * dir.z) || 1;
  const loc = { x: p.location.x + (dir.x / l) * 6, y: p.location.y + 0.5, z: p.location.z + (dir.z / l) * 6 };
  consumirMao(p);
  world.sendMessage(`§4§l${p.name} iniciou um ritual... §r§c${info.nome} está despertando!`);
  for (let k = 0; k < 3; k++) {
    system.runTimeout(() => {
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2;
        particula(p.dimension, "minecraft:soul_particle", { x: loc.x + Math.cos(a) * 2, y: loc.y + k * 0.5, z: loc.z + Math.sin(a) * 2 });
      }
      som(p.dimension, "ambient.weather.thunder", loc, 0.6, 0.5 + k * 0.2);
    }, k * 20);
  }
  system.runTimeout(() => {
    try {
      const chefe = p.dimension.spawnEntity(r.chefe, loc);
      chefe.nameTag = "§c" + info.nome;
      particula(p.dimension, "minecraft:huge_explosion_emitter", loc);
      som(p.dimension, "mob.wither.spawn", loc, 1, 0.8);
    } catch (err) {
      p.sendMessage("§cO ritual falhou: não há espaço para o chefe surgir aqui.");
    }
  }, 70);
}
