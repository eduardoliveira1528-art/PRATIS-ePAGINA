// Lutas de chefe: três fases (pela vida), rugido e título na troca de fase, ataques fortes avisados no chão
// (dá para desviar) e poderes próprios de cada chefe, que ficam mais rápidos a cada fase.
import { system, GameMode, EntityDamageCause } from "@minecraft/server";
import { DADOS } from "./dados.js";
import { tremer, rugidoChefe } from "./impacto.js";
import { particula, som, vivo, vida, curar, efeito, danoMagico, horizontal, dist, somar } from "./util.js";

const ROMANO = ["", "I", "II", "III"];
const SEM_CRIATIVO = [GameMode.creative, GameMode.spectator];
/** @type {Map<string, {fase:number, rec:Record<string, number>, vidaAntes:number}>} */
const estados = new Map();

// ---------------------------------------------------------------------------
// utilidades da luta
// ---------------------------------------------------------------------------

function estado(e) {
  let s = estados.get(e.id);
  if (!s) {
    s = { fase: 0, rec: {}, vidaAntes: -1 };
    estados.set(e.id, s);
  }
  return s;
}

/** Recarga que encurta nas fases 2 (80%) e 3 (60%). */
function pronto(s, chave, intervalo) {
  const t = system.currentTick;
  const k = s.fase >= 3 ? 0.6 : s.fase === 2 ? 0.8 : 1;
  if (s.rec[chave] === undefined) {
    s.rec[chave] = t + Math.floor(intervalo * k * (0.3 + Math.random() * 0.4));
    return false;
  }
  if (t < s.rec[chave]) return false;
  s.rec[chave] = t + Math.floor(intervalo * k);
  return true;
}

function prop(e, nome, valor) {
  try {
    e.setProperty(nome, valor);
  } catch (err) {
    /* entidade sem a propriedade */
  }
}

/** Liga um poder (para a animação do cliente) por alguns ticks. 1 = sopro/conjuração forte, 2 = rugido, 3 = magia. */
function poder(e, codigo, duracao) {
  prop(e, "sp:poder", codigo);
  system.runTimeout(() => {
    if (vivo(e)) prop(e, "sp:poder", 0);
  }, duracao);
}

function jogadores(e, raio) {
  return e.dimension.getPlayers({ location: e.location, maxDistance: raio, excludeGameModes: SEM_CRIATIVO });
}

function maisProximo(e, raio) {
  let melhor, md = 1e9;
  for (const p of jogadores(e, raio)) {
    const d = dist(p.location, e.location);
    if (d < md) {
      md = d;
      melhor = p;
    }
  }
  return melhor;
}

function contar(e, tipo, raio) {
  return e.dimension.getEntities({ location: e.location, maxDistance: raio, type: tipo }).length;
}

function invocar(e, tipo, qtd, raio = 3, nome) {
  for (let i = 0; i < qtd; i++) {
    const a = Math.random() * Math.PI * 2;
    const loc = { x: e.location.x + Math.cos(a) * raio, y: e.location.y + 0.5, z: e.location.z + Math.sin(a) * raio };
    try {
      const n = e.dimension.spawnEntity(tipo, loc);
      if (nome) n.nameTag = nome;
      particula(e.dimension, "minecraft:huge_explosion_emitter", loc);
    } catch (err) {
      /* local inválido */
    }
  }
}

function anel(dim, c, r, nome, n) {
  const k = n || Math.max(10, Math.round(r * 7));
  for (let i = 0; i < k; i++) {
    const a = (i / k) * Math.PI * 2;
    particula(dim, nome, { x: c.x + Math.cos(a) * r, y: c.y + 0.15, z: c.z + Math.sin(a) * r });
  }
}

/** Desenha o aviso (círculo que pulsa) e, ao fim, executa o golpe no mesmo lugar. */
function aviso(dim, c, raio, nome, ticks, fim) {
  const centro = { x: c.x, y: c.y, z: c.z };
  for (let t = 0; t < ticks; t += 5) {
    system.runTimeout(() => {
      try {
        anel(dim, centro, raio, nome);
        if (t >= ticks / 2) anel(dim, centro, raio * 0.5, nome, 6);
      } catch (err) {
        /* chunk descarregado */
      }
    }, t);
  }
  system.runTimeout(() => {
    try {
      fim(centro);
    } catch (err) {
      /* chefe ou dimensão sumiram */
    }
  }, ticks);
}

/** Fere os jogadores dentro do círculo (altura parecida). */
function atingir(e, dim, c, raio, dano, causa = EntityDamageCause.magic, extra) {
  tremer(dim, c, raio + 8, 0.35 + raio * 0.08, 0.35);
  for (const p of dim.getPlayers({ location: c, maxDistance: raio + 3, excludeGameModes: SEM_CRIATIVO })) {
    if (Math.hypot(p.location.x - c.x, p.location.z - c.z) > raio || Math.abs(p.location.y - c.y) > 3) continue;
    danoMagico(p, dano, vivo(e) ? e : undefined, causa);
    if (extra) extra(p);
  }
}

function empurrar(p, de, forca, altura) {
  const h = horizontal(de, p.location);
  try {
    p.applyKnockback(h.x, h.z, forca, altura);
  } catch (err) {
    /* nada */
  }
}

function perto(p, raio) {
  const a = Math.random() * Math.PI * 2, r = Math.random() * raio;
  return { x: p.location.x + Math.cos(a) * r, y: p.location.y, z: p.location.z + Math.sin(a) * r };
}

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

/** Ponto de saída do fogo: a cabeça (acompanha o tamanho do chefe). */
function boca(e) {
  try {
    return e.getHeadLocation();
  } catch (err) {
    return somar(e.location, { x: 0, y: 2.5, z: 0 });
  }
}

function bolaDeFogo(e, alvo) {
  const o = boca(e);
  const dx = alvo.location.x - o.x, dy = alvo.location.y + 1 - o.y, dz = alvo.location.z - o.z;
  const l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1;
  try {
    const fb = e.dimension.spawnEntity("minecraft:small_fireball", somar(o, { x: dx / l, y: dy / l, z: dz / l }, 2));
    const proj = /** @type {any} */ (fb.getComponent("minecraft:projectile"));
    if (proj) {
      proj.owner = e;
      proj.shoot({ x: (dx / l) * 1.4, y: (dy / l) * 1.4, z: (dz / l) * 1.4 });
    }
  } catch (err) {
    /* nada */
  }
}

/** Linha de partículas de a até b. */
function linha(dim, a, b, nome, passo = 1) {
  const d = dist(a, b);
  for (let i = 0; i <= d; i += passo) particula(dim, nome, somar(a, { x: (b.x - a.x) / d, y: (b.y - a.y) / d, z: (b.z - a.z) / d }, i));
}

/** Coloca um bloco temporário só onde há ar; devolve o ar depois. */
function blocoTemporario(dim, loc, tipo, ticks) {
  try {
    const b = dim.getBlock(loc);
    if (!b || !b.isAir) return;
    b.setType(tipo);
    system.runTimeout(() => {
      try {
        const b2 = dim.getBlock(loc);
        if (b2 && b2.typeId === tipo) b2.setType("minecraft:air");
      } catch (err) {
        /* chunk descarregado */
      }
    }, ticks);
  } catch (err) {
    /* fora do mundo */
  }
}

// ---------------------------------------------------------------------------
// Dragão Ancião
// ---------------------------------------------------------------------------

function soproFogo(e, alvo) {
  const o = boca(e);
  const dx = alvo.location.x - o.x, dy = alvo.location.y + 1 - o.y, dz = alvo.location.z - o.z;
  const l = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1;
  const dir = { x: dx / l, y: dy / l, z: dz / l };
  const alcance = 20;
  const dim = e.dimension;
  poder(e, 1, 55);
  som(dim, "mob.enderdragon.growl", e.location, 2, 1.1);
  // aviso: fumaça na linha do sopro (a direção fica travada: dá para sair dela)
  for (let t = 0; t < 20; t += 5)
    system.runTimeout(() => {
      for (let i = 2; i <= alcance; i += 2) particula(dim, "minecraft:white_smoke_particle", somar(o, dir, i));
    }, t);
  for (let k = 0; k < 4; k++)
    system.runTimeout(() => {
      if (!vivo(e)) return;
      for (let i = 1; i <= alcance; i++) {
        particula(dim, "minecraft:basic_flame_particle", somar(o, dir, i));
        if (i % 2 === 0) particula(dim, "minecraft:mobflame_single", somar(o, dir, i));
      }
      for (const p of dim.getPlayers({ location: o, maxDistance: alcance + 2, excludeGameModes: SEM_CRIATIVO })) {
        const vx = p.location.x - o.x, vy = p.location.y + 1 - o.y, vz = p.location.z - o.z;
        const proj = vx * dir.x + vy * dir.y + vz * dir.z;
        if (proj < 0 || proj > alcance + 1) continue;
        const px = vx - dir.x * proj, py = vy - dir.y * proj, pz = vz - dir.z * proj;
        if (Math.sqrt(px * px + py * py + pz * pz) <= 3.2) {
          try {
            p.setOnFire(4, true);
          } catch (err) {
            /* resistente */
          }
          danoMagico(p, 4, e, EntityDamageCause.fire);
        }
      }
    }, 20 + k * 8);
}

function ventoAsas(e) {
  som(e.dimension, "mob.enderdragon.flap", e.location, 2, 0.6);
  anel(e.dimension, e.location, 4, "minecraft:white_smoke_particle", 20);
  for (const p of jogadores(e, 10)) empurrar(p, e.location, 2.5, 0.7);
}

function meteoros(e) {
  som(e.dimension, "mob.enderdragon.growl", e.location, 3, 0.6);
  for (const p of jogadores(e, 32).slice(0, 4)) {
    for (let k = 0; k < 2; k++) {
      aviso(e.dimension, perto(p, 3), 2.5, "minecraft:basic_flame_particle", 35 + k * 10, (c) => {
        particula(e.dimension, "minecraft:huge_explosion_emitter", c);
        for (let i = 0; i < 8; i++) particula(e.dimension, "minecraft:lava_particle", somar(c, { x: Math.random() * 3 - 1.5, y: 0.5, z: Math.random() * 3 - 1.5 }));
        som(e.dimension, "random.explode", c, 1.2, 0.8);
        atingir(e, e.dimension, c, 2.5, 8, EntityDamageCause.fire, (q) => {
          try {
            q.setOnFire(5, true);
          } catch (err) {
            /* nada */
          }
        });
      });
    }
  }
}

function mergulho(e, alvo) {
  const dim = e.dimension;
  som(dim, "mob.enderdragon.growl", e.location, 3, 0.5);
  try {
    e.teleport(somar(e.location, { x: 0, y: 10, z: 0 }));
  } catch (err) {
    return;
  }
  linha(dim, e.location, somar(e.location, { x: 0, y: -10, z: 0 }), "minecraft:white_smoke_particle", 1);
  aviso(dim, alvo.location, 4, "minecraft:basic_flame_particle", 40, (c) => {
    if (!vivo(e)) return;
    try {
      e.teleport({ x: c.x, y: c.y + 0.5, z: c.z });
    } catch (err) {
      return;
    }
    particula(dim, "minecraft:huge_explosion_emitter", c);
    som(dim, "random.explode", c, 2, 0.5);
    atingir(e, dim, c, 4.5, 12, EntityDamageCause.entityAttack, (p) => empurrar(p, c, 2.8, 0.8));
  });
}

function dragao(e, s, alvo, d) {
  if (d < 18 && pronto(s, "sopro", 110)) soproFogo(e, alvo);
  if (d > 6 && pronto(s, "bolas", 180)) {
    const n = s.fase >= 2 ? 5 : 3;
    for (let i = 0; i < n; i++) system.runTimeout(() => vivo(e) && vivo(alvo) && bolaDeFogo(e, alvo), i * 7);
  }
  if (d < 10 && pronto(s, "asas", 240)) ventoAsas(e);
  if (s.fase >= 2 && pronto(s, "meteoros", 220)) meteoros(e);
  if (s.fase >= 3 && pronto(s, "mergulho", 280)) mergulho(e, alvo);
}

// ---------------------------------------------------------------------------
// Guardião do Bosque
// ---------------------------------------------------------------------------

function raizes(e) {
  som(e.dimension, "dig.grass", e.location, 2, 0.5);
  for (const p of jogadores(e, 14).slice(0, 4)) {
    aviso(e.dimension, p.location, 1.6, "minecraft:villager_happy", 25, (c) => {
      particula(e.dimension, "minecraft:crop_growth_emitter", c);
      som(e.dimension, "block.big_dripleaf.tilt_down", c, 1, 0.6);
      atingir(e, e.dimension, c, 1.6, 4, EntityDamageCause.magic, (q) => efeito(q, "slowness", 40, 10)); // preso pelas raízes
    });
  }
}

function ondaEspinhos(e) {
  const dim = e.dimension;
  const c = { ...e.location };
  const atingidos = new Set();
  som(dim, "mob.ravager.roar", c, 2, 0.8);
  for (let r = 1; r <= 12; r++) {
    system.runTimeout(() => {
      anel(dim, c, r, "minecraft:basic_crit_particle");
      for (const p of dim.getPlayers({ location: c, maxDistance: r + 2, excludeGameModes: SEM_CRIATIVO })) {
        const d = Math.hypot(p.location.x - c.x, p.location.z - c.z);
        // pulando, o espinho passa por baixo
        if (Math.abs(d - r) < 0.9 && p.isOnGround && !atingidos.has(p.id)) {
          atingidos.add(p.id);
          danoMagico(p, 6, vivo(e) ? e : undefined);
          efeito(p, "poison", 60, 0);
        }
      }
    }, r * 2);
  }
}

function cipo(e) {
  let longe, ld = 0;
  for (const p of jogadores(e, 16)) {
    const d = dist(p.location, e.location);
    if (d > 5 && d > ld) {
      ld = d;
      longe = p;
    }
  }
  if (!longe) return;
  linha(e.dimension, somar(e.location, { x: 0, y: 1.5, z: 0 }), somar(longe.location, { x: 0, y: 1, z: 0 }), "minecraft:villager_happy", 0.7);
  const h = horizontal(longe.location, e.location);
  try {
    longe.applyKnockback(h.x, h.z, 2.4, 0.4);
  } catch (err) {
    /* nada */
  }
  efeito(longe, "slowness", 40, 1);
}

function esporos(e) {
  for (const p of jogadores(e, 18).slice(0, 3)) {
    const c = perto(p, 2);
    for (let t = 0; t < 100; t += 10) {
      system.runTimeout(() => {
        for (let i = 0; i < 6; i++) particula(e.dimension, "minecraft:villager_happy", somar(c, { x: Math.random() * 5 - 2.5, y: Math.random() * 1.5, z: Math.random() * 5 - 2.5 }));
        if (t % 20 === 0) atingir(e, e.dimension, c, 2.5, 2, EntityDamageCause.magic, (q) => efeito(q, "poison", 60, 1));
      }, t);
    }
  }
}

function guardiao(e, s, alvo, d) {
  if (pronto(s, "lobos", 260) && contar(e, "sp:lobo_sombrio", 24) < 6) {
    som(e.dimension, "mob.wolf.howl", e.location, 2, 0.5);
    invocar(e, "sp:lobo_sombrio", s.fase >= 3 ? 3 : 2);
  }
  if (pronto(s, "raizes", 140)) raizes(e);
  if (s.fase >= 2 && pronto(s, "espinhos", 200)) ondaEspinhos(e);
  if (s.fase >= 2 && pronto(s, "cipo", 180)) cipo(e);
  if (s.fase >= 3 && pronto(s, "esporos", 160)) esporos(e);
  if (s.fase >= 3) curar(e, 1);
}

// ---------------------------------------------------------------------------
// Vampiro Ancestral
// ---------------------------------------------------------------------------

function drenoSangue(e, alvo) {
  poder(e, 3, 70);
  som(e.dimension, "mob.evocation_illager.prepare_attack", e.location, 1.5, 0.6);
  for (let k = 0; k < 7; k++) {
    system.runTimeout(() => {
      if (!vivo(e) || !vivo(alvo) || dist(e.location, alvo.location) > 12) return;
      linha(e.dimension, somar(alvo.location, { x: 0, y: 1, z: 0 }), somar(e.location, { x: 0, y: 1.6, z: 0 }), "minecraft:redstone_ore_dust_particle", 0.6);
      danoMagico(alvo, 2, e);
      curar(e, 4);
    }, k * 10);
  }
}

function nevoa(e, alvo) {
  for (let i = 0; i < 16; i++) particula(e.dimension, "minecraft:white_smoke_particle", somar(e.location, { x: Math.random() * 2 - 1, y: Math.random() * 2.5, z: Math.random() * 2 - 1 }));
  efeito(e, "invisibility", 60, 0, false);
  som(e.dimension, "mob.bat.takeoff", e.location, 1.5, 0.5);
  system.runTimeout(() => {
    if (!vivo(e) || !vivo(alvo)) return;
    try {
      e.removeEffect("invisibility");
    } catch (err) {
      /* nada */
    }
    teleportarAtras(e, alvo);
    atingir(e, e.dimension, alvo.location, 2, 7, EntityDamageCause.entityAttack);
  }, 60);
}

function chuvaSangue(e) {
  som(e.dimension, "ambient.weather.thunder", e.location, 1, 0.5);
  for (const p of jogadores(e, 24).slice(0, 4)) {
    for (let k = 0; k < 2; k++) {
      aviso(e.dimension, perto(p, 3), 2, "minecraft:redstone_ore_dust_particle", 25 + k * 8, (c) => {
        for (let i = 0; i < 10; i++) particula(e.dimension, "minecraft:redstone_ore_dust_particle", somar(c, { x: Math.random() * 3 - 1.5, y: 2.5 - Math.random() * 2.5, z: Math.random() * 3 - 1.5 }));
        atingir(e, e.dimension, c, 2, 6, EntityDamageCause.magic, (q) => efeito(q, "wither", 40, 0));
      });
    }
  }
}

function vampiro(e, s, alvo, d) {
  if (d > 4 && pronto(s, "teleporte", 180)) teleportarAtras(e, alvo);
  if (pronto(s, "morcegos", 280) && contar(e, "sp:morcego_vampiro", 24) < 8) invocar(e, "sp:morcego_vampiro", 3);
  if (s.fase >= 2 && d < 12 && pronto(s, "dreno", 200)) drenoSangue(e, alvo);
  if (s.fase >= 2 && pronto(s, "nevoa", 240)) nevoa(e, alvo);
  if (s.fase >= 3) {
    for (const p of jogadores(e, 24)) efeito(p, "darkness", 60, 0, false);
    if (pronto(s, "chuva", 180)) chuvaSangue(e);
    if (pronto(s, "ilusoes", 420) && contar(e, "sp:vampiro", 24) < 2) invocar(e, "sp:vampiro", 2, 4, "§7Ilusão Sangrenta");
  }
}

// ---------------------------------------------------------------------------
// Rainha da Cripta
// ---------------------------------------------------------------------------

function teia(alvo) {
  const loc = { x: Math.floor(alvo.location.x), y: Math.floor(alvo.location.y), z: Math.floor(alvo.location.z) };
  efeito(alvo, "slowness", 80, 4);
  for (let i = 0; i < 8; i++) particula(alvo.dimension, "minecraft:white_smoke_particle", somar(alvo.location, { x: 0, y: i * 0.25, z: 0 }));
  blocoTemporario(alvo.dimension, loc, "minecraft:web", 100);
}

function cusparada(e, alvo) {
  som(e.dimension, "mob.spider.say", e.location, 2, 0.6);
  aviso(e.dimension, alvo.location, 2.5, "minecraft:villager_happy", 25, (c) => {
    for (let t = 0; t < 80; t += 10) {
      system.runTimeout(() => {
        for (let i = 0; i < 6; i++) particula(e.dimension, "minecraft:villager_happy", somar(c, { x: Math.random() * 5 - 2.5, y: Math.random(), z: Math.random() * 5 - 2.5 }));
        if (t % 20 === 0) atingir(e, e.dimension, c, 2.5, 2, EntityDamageCause.magic, (q) => efeito(q, "poison", 80, 1));
      }, t);
    }
  });
}

function salto(e, alvo) {
  const h = horizontal(e.location, alvo.location);
  const d = dist(e.location, alvo.location);
  som(e.dimension, "mob.spider.say", e.location, 2, 0.4);
  aviso(e.dimension, alvo.location, 3.5, "minecraft:basic_crit_particle", 20, () => {});
  try {
    e.applyImpulse({ x: h.x * Math.min(2.2, d * 0.18), y: 0.9, z: h.z * Math.min(2.2, d * 0.18) });
  } catch (err) {
    return;
  }
  system.runTimeout(() => {
    if (!vivo(e)) return;
    particula(e.dimension, "minecraft:huge_explosion_emitter", e.location);
    som(e.dimension, "random.explode", e.location, 1, 0.7);
    atingir(e, e.dimension, e.location, 4, 8, EntityDamageCause.entityAttack, (p) => empurrar(p, e.location, 1.6, 0.5));
  }, 22);
}

function rainha(e, s, alvo, d) {
  if (pronto(s, "crias", 200) && contar(e, "sp:aranha_cripta", 24) < (s.fase >= 3 ? 9 : 6)) {
    som(e.dimension, "mob.spider.say", e.location, 2, 0.5);
    invocar(e, "sp:aranha_cripta", s.fase >= 3 ? 3 : 2);
  }
  if (pronto(s, "teia", 120)) {
    if (s.fase >= 2) for (const p of jogadores(e, 12)) teia(p);
    else teia(alvo);
  }
  if (s.fase >= 2 && pronto(s, "cusparada", 160)) cusparada(e, alvo);
  if (s.fase >= 3 && d > 4 && pronto(s, "salto", 200)) salto(e, alvo);
}

// ---------------------------------------------------------------------------
// Kaldrith, o Rei-Espectro
// ---------------------------------------------------------------------------

function estacasGelo(e) {
  som(e.dimension, "random.glass", e.location, 2, 0.5);
  for (const p of jogadores(e, 20).slice(0, 4)) {
    aviso(e.dimension, p.location, 1.8, "minecraft:snowflake_particle", 25, (c) => {
      particula(e.dimension, "minecraft:ice_evaporation_emitter", c);
      for (let i = 0; i < 8; i++) particula(e.dimension, "minecraft:snowflake_particle", somar(c, { x: Math.random() * 2 - 1, y: Math.random() * 2.5, z: Math.random() * 2 - 1 }));
      som(e.dimension, "random.glass", c, 1, 1.2);
      atingir(e, e.dimension, c, 1.8, 6, EntityDamageCause.freezing, (q) => efeito(q, "slowness", 80, 2));
    });
  }
}

function nevasca(e, alvo) {
  poder(e, 3, 40);
  som(e.dimension, "ambient.weather.rain", e.location, 2, 0.5);
  // some na nevasca e reaparece perto do alvo
  for (let i = 0; i < 14; i++) particula(e.dimension, "minecraft:snowflake_particle", somar(e.location, { x: Math.random() * 3 - 1.5, y: Math.random() * 3, z: Math.random() * 3 - 1.5 }));
  try {
    e.teleport(perto(alvo, 5), { facingLocation: alvo.location });
  } catch (err) {
    /* sem espaço */
  }
  for (let t = 0; t < 100; t += 20) {
    system.runTimeout(() => {
      if (!vivo(e)) return;
      for (const p of jogadores(e, 20)) {
        efeito(p, "slowness", 30, 1, false);
        danoMagico(p, 1, e, EntityDamageCause.freezing);
        for (let i = 0; i < 4; i++) particula(e.dimension, "minecraft:snowflake_particle", somar(p.location, { x: Math.random() * 2 - 1, y: 1 + Math.random() * 1.5, z: Math.random() * 2 - 1 }));
      }
    }, t);
  }
}

function prisaoGelo(e, alvo) {
  const b = { x: Math.floor(alvo.location.x), y: Math.floor(alvo.location.y), z: Math.floor(alvo.location.z) };
  som(e.dimension, "random.glass", alvo.location, 2, 0.4);
  danoMagico(alvo, 4, e, EntityDamageCause.freezing);
  efeito(alvo, "slowness", 60, 3);
  for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]])
    for (const dy of [0, 1]) blocoTemporario(e.dimension, { x: b.x + dx, y: b.y + dy, z: b.z + dz }, "minecraft:packed_ice", 60);
  blocoTemporario(e.dimension, { x: b.x, y: b.y + 2, z: b.z }, "minecraft:packed_ice", 60);
}

function reiEspectro(e, s, alvo, d) {
  if (pronto(s, "cavaleiros", 300) && contar(e, "sp:cavaleiro_gelido", 24) < 4) {
    som(e.dimension, "mob.evocation_illager.prepare_summon", e.location, 2, 0.7);
    poder(e, 3, 30);
    invocar(e, "sp:cavaleiro_gelido", 2);
  }
  if (pronto(s, "estacas", 160)) estacasGelo(e);
  if (s.fase >= 2 && pronto(s, "nevasca", 300)) nevasca(e, alvo);
  if (s.fase >= 3 && pronto(s, "prisao", 260)) prisaoGelo(e, alvo);
}

// ---------------------------------------------------------------------------
// Draven, o Regicida (caçador renegado)
// ---------------------------------------------------------------------------

function bombaRenegado(e, alvo, tipo) {
  som(e.dimension, "random.bow", e.location, 1, 0.6);
  const cor = tipo === "gelo" ? "minecraft:snowflake_particle" : "minecraft:lava_particle";
  linha(e.dimension, somar(e.location, { x: 0, y: 1.6, z: 0 }), alvo.location, "minecraft:white_smoke_particle", 1.5);
  aviso(e.dimension, alvo.location, 2.5, cor, 20, (c) => {
    particula(e.dimension, "minecraft:large_explosion", c);
    som(e.dimension, "random.explode", c, 1, 1.1);
    atingir(e, e.dimension, c, 2.5, 6, tipo === "gelo" ? EntityDamageCause.freezing : EntityDamageCause.fire, (q) => {
      if (tipo === "gelo") efeito(q, "slowness", 100, 2);
      else
        try {
          q.setOnFire(4, true);
        } catch (err) {
          /* nada */
        }
    });
  });
}

function investida(e, alvo) {
  const h = horizontal(alvo.location, e.location);
  const destino = { x: alvo.location.x + h.x * 1.5, y: alvo.location.y, z: alvo.location.z + h.z * 1.5 };
  linha(e.dimension, e.location, destino, "minecraft:basic_crit_particle", 0.8);
  try {
    e.teleport(destino, { facingLocation: alvo.location });
  } catch (err) {
    return;
  }
  som(e.dimension, "mob.vindicator.celebrate", destino, 1, 0.7);
  danoMagico(alvo, 7, e, EntityDamageCause.entityAttack);
}

function brasa(e, alvo) {
  poder(e, 3, 25);
  const dir = horizontal(e.location, alvo.location);
  som(e.dimension, "mob.blaze.shoot", e.location, 1.5, 0.8);
  for (let i = 1; i <= 7; i++)
    for (let k = -1; k <= 1; k++)
      particula(e.dimension, "minecraft:basic_flame_particle", { x: e.location.x + dir.x * i - dir.z * k * i * 0.3, y: e.location.y + 1.2, z: e.location.z + dir.z * i + dir.x * k * i * 0.3 });
  for (const p of jogadores(e, 7.5)) {
    const h = horizontal(e.location, p.location);
    if (h.x * dir.x + h.z * dir.z < 0.75) continue; // cone estreito à frente
    danoMagico(p, 6, e, EntityDamageCause.fire);
    try {
      p.setOnFire(4, true);
    } catch (err) {
      /* nada */
    }
  }
}

function escudo(e) {
  poder(e, 3, 20);
  efeito(e, "resistance", 80, 3, false);
  som(e.dimension, "random.anvil_land", e.location, 0.8, 1.6);
  for (let t = 0; t < 80; t += 10) system.runTimeout(() => vivo(e) && anel(e.dimension, somar(e.location, { x: 0, y: 1, z: 0 }), 1.2, "minecraft:endrod", 12), t);
}

function rajada(e) {
  poder(e, 3, 20);
  som(e.dimension, "mob.enderdragon.flap", e.location, 1.5, 1.4);
  anel(e.dimension, e.location, 3, "minecraft:white_smoke_particle", 20);
  for (const p of jogadores(e, 6)) {
    danoMagico(p, 3, e);
    empurrar(p, e.location, 3, 0.6);
  }
}

function renegado(e, s, alvo, d) {
  const h = vida(e);
  // esquiva: ao levar um golpe, às vezes salta para o lado
  if (h && s.vidaAntes > 0 && h.currentValue < s.vidaAntes && Math.random() < 0.4 && pronto(s, "esquiva", 60)) {
    const lado = horizontal(e.location, alvo.location);
    const sinal = Math.random() < 0.5 ? 1 : -1;
    const destino = { x: e.location.x - lado.z * 3 * sinal, y: e.location.y, z: e.location.z + lado.x * 3 * sinal };
    particula(e.dimension, "minecraft:white_smoke_particle", e.location);
    try {
      e.teleport(destino, { facingLocation: alvo.location });
    } catch (err) {
      /* parede */
    }
  }
  if (pronto(s, "bomba", 160)) bombaRenegado(e, alvo, Math.random() < 0.5 ? "fogo" : "gelo");
  if (d > 5 && pronto(s, "investida", 140)) {
    const n = s.fase >= 3 ? 3 : 1;
    for (let i = 0; i < n; i++) system.runTimeout(() => vivo(e) && vivo(alvo) && investida(e, alvo), i * 15);
  }
  if (s.fase >= 2 && d < 8 && pronto(s, "brasa", 150)) brasa(e, alvo);
  if (s.fase >= 2 && pronto(s, "escudo", 260)) escudo(e);
  if (s.fase >= 2 && d < 5 && pronto(s, "rajada", 200)) rajada(e);
}

// ---------------------------------------------------------------------------
// fases
// ---------------------------------------------------------------------------

const LUTAS = {
  "sp:dragao_anciao": {
    fases: ["Senhor das Alturas", "Céu em Chamas", "Fúria Ancestral"], som: "mob.enderdragon.growl", aura: "minecraft:lava_particle", acao: dragao,
  },
  "sp:guardiao_bosque": {
    fases: ["Raízes Despertas", "Fúria da Mata", "Coração da Floresta"], som: "mob.ravager.roar", aura: "minecraft:villager_happy", acao: guardiao,
  },
  "sp:vampiro_ancestral": {
    fases: ["Senhor da Cripta", "Sede de Sangue", "Noite Eterna"], som: "mob.evocation_illager.prepare_wololo", aura: "minecraft:redstone_ore_dust_particle", acao: vampiro,
  },
  "sp:rainha_cripta": {
    fases: ["Ninhada", "Peçonha", "Mãe Furiosa"], som: "mob.spider.death", aura: "minecraft:villager_happy", acao: rainha,
  },
  "sp:rei_espectro": {
    fases: ["Coroa de Gelo", "Nevasca", "Grande Geada"], som: "mob.wither.ambient", aura: "minecraft:snowflake_particle", acao: reiEspectro,
  },
  "sp:renegado": {
    fases: ["Mercenário", "Sinais Proibidos", "Último Contrato"], som: "mob.vindicator.celebrate", aura: "minecraft:basic_flame_particle", acao: renegado,
    aoFase: (e, f) => {
      if (f === 3) {
        // bebe as últimas poções
        som(e.dimension, "random.drink", e.location, 1.5, 0.8);
        efeito(e, "regeneration", 200, 1);
      }
    },
  },
};

function titulo(e, texto, sub) {
  for (const p of e.dimension.getPlayers({ location: e.location, maxDistance: 48 })) {
    try {
      p.onScreenDisplay.setTitle(texto, { subtitle: sub, fadeInDuration: 8, stayDuration: 50, fadeOutDuration: 15 });
    } catch (err) {
      /* nada */
    }
  }
}

function mudarFase(e, L, s, f) {
  const nome = DADOS.monstros[e.typeId]?.nome || "Chefe";
  s.fase = f;
  prop(e, "sp:fase", f);
  try {
    e.nameTag = `§c${nome} §8· §6${ROMANO[f]}`;
  } catch (err) {
    /* nada */
  }
  titulo(e, "§4§l" + nome, `§6Fase ${ROMANO[f]} · §f${L.fases[f - 1]}`);
  if (f === 1) return;
  // troca de fase: rugido, invulnerável por um instante e onda de choque
  poder(e, 2, 50);
  efeito(e, "resistance", 50, 4, false);
  som(e.dimension, L.som, e.location, 3, 0.7);
  particula(e.dimension, "minecraft:huge_explosion_emitter", e.location);
  anel(e.dimension, e.location, 3, "minecraft:sonic_explosion", 6);
  rugidoChefe(e);
  for (const p of jogadores(e, 8)) empurrar(p, e.location, 2.2, 0.6);
  if (f === 3) {
    efeito(e, "strength", 20000, 0, false);
    efeito(e, "speed", 20000, 0, false);
  }
  if (L.aoFase) L.aoFase(e, f);
}

/** Chamado a cada segundo para cada chefe; devolve false se o tipo não tem luta própria. */
export function lutaChefe(e) {
  const L = LUTAS[e.typeId];
  if (!L) return false;
  const s = estado(e);
  const h = vida(e);
  if (!h) return true;
  const alvo = maisProximo(e, 40);
  const frac = h.currentValue / h.effectiveMax;
  const f = frac > 0.66 ? 1 : frac > 0.33 ? 2 : 3;
  if (alvo && f > s.fase) {
    // mesmo que pule fases com um golpe forte, cada fase é anunciada
    for (let k = s.fase + 1; k <= f; k++) mudarFase(e, L, s, k);
  }
  if (s.fase >= 3) for (let i = 0; i < 4; i++) particula(e.dimension, L.aura, somar(e.location, { x: Math.random() * 2.4 - 1.2, y: Math.random() * 2.5, z: Math.random() * 2.4 - 1.2 }));
  if (alvo && s.fase > 0) L.acao(e, s, alvo, dist(alvo.location, e.location));
  s.vidaAntes = h.currentValue;
  return true;
}

/** Limpa o estado de chefes que não existem mais. */
export function esquecerLutas(existe) {
  for (const id of estados.keys()) if (!existe(id)) estados.delete(id);
}
