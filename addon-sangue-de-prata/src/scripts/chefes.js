// Habilidades especiais de monstros e chefes + rituais de invocação
import { world, system, GameMode, EntityDamageCause } from "@minecraft/server";
import { DADOS } from "./dados.js";
import { lutaChefe, esquecerLutas } from "./lutas.js";
import { pisao } from "./impacto.js";
import {
  particula, som, vivo, vida, curar, efeito, danoMagico, dist, somar, todasDimensoes, consumirMao,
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

/** Executa as habilidades de uma entidade com a família sp_hab. */
function habilidade(e) {
  if (lutaChefe(e)) return; // chefes: lutas em fases (lutas.js)
  const t = e.typeId;
  const h = vida(e);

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
      if (maisProximo(e, 4.5) && pronto(e, "pancada", 140)) pisao(e, 4.5, 6, 1.2, 0.6);
      break;
    }
    case "sp:ciclope": {
      if (maisProximo(e, 6) && pronto(e, "pisao", 160)) {
        pisao(e, 6, 8, 1.0, 1.0);
        for (const p of jogadoresPerto(e, 6)) efeito(p, "slowness", 80, 2);
      }
      break;
    }
    case "sp:golem_runas": {
      if (maisProximo(e, 5) && pronto(e, "sismo", 140)) pisao(e, 5, 6, 1.6, 0.5);
      break;
    }
    case "sp:elemental_fogo": {
      if (maisProximo(e, 4.5) && pronto(e, "erupcao", 180)) {
        pisao(e, 4.5, 5, 1.0, 0.5);
        system.runTimeout(() => {
          for (const p of jogadoresPerto(e, 4.5)) {
            try {
              p.setOnFire(3, true);
            } catch (err) {
              /* nada */
            }
          }
        }, 13);
      }
      break;
    }
    case "sp:elemental_gelo": {
      if (maisProximo(e, 5) && pronto(e, "geada", 180)) {
        pisao(e, 5, 5, 0.8, 0.4);
        system.runTimeout(() => {
          for (const p of jogadoresPerto(e, 5)) efeito(p, "slowness", 100, 2);
        }, 13);
      }
      break;
    }
    case "sp:cavaleiro_gelido": {
      if (maisProximo(e, 4) && pronto(e, "golpe_gelo", 200)) {
        pisao(e, 4, 6, 1.4, 0.5);
        system.runTimeout(() => {
          for (const p of jogadoresPerto(e, 4)) efeito(p, "slowness", 60, 1);
        }, 13);
      }
      break;
    }
    case "sp:escorpiao_gigante": {
      const alvo = maisProximo(e, 3.5);
      if (alvo && pronto(e, "ferrao", 160)) {
        som(e.dimension, "mob.spider.say", e.location, 1, 0.6);
        system.runTimeout(() => {
          try {
            if (!e.isValid() || !alvo.isValid() || dist(alvo.location, e.location) > 4) return;
            danoMagico(alvo, 3, e, EntityDamageCause.entityAttack);
            efeito(alvo, "poison", 120, 1);
            particula(e.dimension, "sp:fx_respingo_veneno", { x: alvo.location.x, y: alvo.location.y + 1, z: alvo.location.z });
          } catch (err) {
            /* sumiu */
          }
        }, 10);
      }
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
    esquecerLutas((id) => !!world.getEntity(id));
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
