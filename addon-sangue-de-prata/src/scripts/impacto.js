// Impacto: golpes pesados que tremem a câmera, pisões com onda de choque e
// a explosão venenosa do carniçal ao morrer.
import { system, GameMode, EntityDamageCause } from "@minecraft/server";
import { particula, som, efeito, danoMagico, horizontal } from "./util.js";

const SEM_CRIATIVO = [GameMode.creative, GameMode.spectator];

// força do impacto de cada criatura pesada (0..1): tremor, poeira e empurrão
export const PESADOS = {
  "sp:dragao_anciao": 1.0,
  "sp:ciclope": 0.75,
  "sp:guardiao_bosque": 0.7,
  "sp:troll_pedra": 0.6,
  "sp:golem_runas": 0.6,
  "sp:rainha_cripta": 0.55,
  "sp:rei_espectro": 0.5,
  "sp:elemental_gelo": 0.45,
  "sp:elemental_fogo": 0.45,
  "sp:vampiro_ancestral": 0.4,
  "sp:cavaleiro_gelido": 0.4,
  "sp:escorpiao_gigante": 0.35,
  "sp:basilisco": 0.35,
  "sp:grifo": 0.35,
  "sp:lobisomem": 0.3,
  "sp:renegado": 0.3,
  "sp:serpe": 0.3,
};

// cor da poeira levantada no impacto
const POEIRA = {
  "sp:elemental_fogo": "sp:fx_onda_fogo",
  "sp:dragao_anciao": "sp:fx_onda_fogo",
  "sp:elemental_gelo": "sp:fx_onda_gelo",
  "sp:cavaleiro_gelido": "sp:fx_onda_gelo",
  "sp:rei_espectro": "sp:fx_onda_gelo",
  "sp:guardiao_bosque": "sp:fx_onda_folha",
  "sp:golem_runas": "sp:fx_onda_runa",
};

/**
 * Treme a câmera dos jogadores perto de `centro`; mais forte quanto mais perto.
 * @param {import("@minecraft/server").Dimension} dim
 */
export function tremer(dim, centro, raio, forca, segundos = 0.4) {
  let jogadores;
  try {
    jogadores = dim.getPlayers({ location: centro, maxDistance: raio, excludeGameModes: [GameMode.spectator] });
  } catch (e) {
    return;
  }
  for (const p of jogadores) {
    const d = Math.hypot(p.location.x - centro.x, p.location.y - centro.y, p.location.z - centro.z);
    const i = Math.min(4, Math.max(0.05, forca * (1 - d / (raio + 1))));
    try {
      p.runCommand(`camerashake add @s ${i.toFixed(2)} ${segundos.toFixed(2)} positional`);
      if (i > 0.5) p.runCommand(`camerashake add @s ${(i * 0.4).toFixed(2)} ${(segundos * 0.6).toFixed(2)} rotational`);
    } catch (e) {
      /* comando indisponível */
    }
  }
}

/** Onda de choque visual no chão. */
export function ondaChao(dim, centro, tipo, raio = 3) {
  const nome = POEIRA[tipo] || "sp:fx_onda_pedra";
  particula(dim, nome, { x: centro.x, y: centro.y + 0.1, z: centro.z });
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2;
    particula(dim, "minecraft:falling_dust_red_sand_particle", { x: centro.x + Math.cos(a) * raio * 0.6, y: centro.y + 0.2, z: centro.z + Math.sin(a) * raio * 0.6 });
  }
}

/**
 * Golpe de uma criatura pesada acertou alguém: tremor na vítima e em volta.
 * @param {import("@minecraft/server").Entity} atk
 * @param {import("@minecraft/server").Entity} alvo
 */
export function golpePesado(atk, alvo) {
  const forca = PESADOS[atk.typeId];
  if (!forca) return;
  let loc;
  try {
    loc = alvo.location;
  } catch (e) {
    return;
  }
  tremer(alvo.dimension, loc, 6 + forca * 10, 0.25 + forca * 1.1, 0.25 + forca * 0.35);
  particula(alvo.dimension, "minecraft:critical_hit_emitter", { x: loc.x, y: loc.y + 1, z: loc.z });
  if (forca >= 0.5) {
    ondaChao(alvo.dimension, loc, atk.typeId, 2);
    som(alvo.dimension, "random.explode", loc, 0.35 + forca * 0.3, 1.4 - forca * 0.6);
  }
}

/**
 * Pisão / pancada no chão: aviso curto, depois onda que fere, empurra e treme.
 * @param {import("@minecraft/server").Entity} e
 */
export function pisao(e, raio, dano, empurrao, altura) {
  const forca = PESADOS[e.typeId] || 0.5;
  let c;
  try {
    c = { ...e.location };
  } catch (err) {
    return;
  }
  const dim = e.dimension;
  // aviso: poeira subindo nos pés
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    particula(dim, "minecraft:falling_dust_red_sand_particle", { x: c.x + Math.cos(a) * raio * 0.5, y: c.y + 0.1, z: c.z + Math.sin(a) * raio * 0.5 });
  }
  system.runTimeout(() => {
    try {
      if (!e.isValid()) return;
      c = { ...e.location };
    } catch (err) {
      return;
    }
    for (const p of dim.getPlayers({ location: c, maxDistance: raio, excludeGameModes: SEM_CRIATIVO })) {
      if (Math.abs(p.location.y - c.y) > 2.5) continue; // pule para escapar
      danoMagico(p, dano, e, EntityDamageCause.entityAttack);
      const h = horizontal(c, p.location);
      try {
        p.applyKnockback(h.x, h.z, empurrao, altura);
      } catch (err) {
        /* nada */
      }
    }
    ondaChao(dim, c, e.typeId, raio);
    som(dim, "random.explode", c, 0.8 + forca * 0.6, 0.5);
    tremer(dim, c, raio * 3, 0.5 + forca * 1.6, 0.5 + forca * 0.4);
  }, 12);
}

/** Tremor forte de troca de fase / rugido de chefe. */
export function rugidoChefe(e) {
  try {
    tremer(e.dimension, e.location, 32, 1.2 + (PESADOS[e.typeId] || 0.5), 1.2);
  } catch (err) {
    /* nada */
  }
}

/**
 * O carniçal estoura ao morrer e deixa uma nuvem de veneno por 5 segundos.
 * @param {import("@minecraft/server").Dimension} dim
 */
export function estourarCarnical(dim, loc) {
  const c = { x: loc.x, y: loc.y + 0.4, z: loc.z };
  som(dim, "mob.slime.big", c, 1.2, 0.6);
  som(dim, "random.explode", c, 0.4, 1.6);
  particula(dim, "sp:fx_respingo_veneno", c);
  particula(dim, "sp:fx_respingo_sangue", c);
  tremer(dim, c, 6, 0.25, 0.25);
  // o estouro em si
  for (const p of dim.getPlayers({ location: c, maxDistance: 2.5, excludeGameModes: SEM_CRIATIVO })) {
    danoMagico(p, 2, undefined, EntityDamageCause.magic);
    efeito(p, "poison", 80, 0);
  }
  // a nuvem que fica
  for (let t = 0; t <= 100; t += 10) {
    system.runTimeout(() => {
      particula(dim, "sp:fx_nuvem_veneno", c);
      try {
        for (const p of dim.getPlayers({ location: c, maxDistance: 2.2, excludeGameModes: SEM_CRIATIVO })) {
          efeito(p, "poison", 50, 0);
          if (t % 40 === 0) efeito(p, "nausea", 60, 0);
        }
      } catch (err) {
        /* chunk descarregado */
      }
    }, t);
  }
}
