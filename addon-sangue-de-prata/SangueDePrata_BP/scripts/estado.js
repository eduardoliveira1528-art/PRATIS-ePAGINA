// Estado de cada caçador (salvo em propriedades dinâmicas do jogador)
import { DADOS } from "./dados.js";
import { itemNaMao, equip } from "./util.js";
import { EquipmentSlot } from "@minecraft/server";

const cache = new Map();

function num(v, padrao) {
  return typeof v === "number" ? v : padrao;
}
function str(v, padrao) {
  return typeof v === "string" ? v : padrao;
}
function json(v, padrao) {
  try {
    return typeof v === "string" ? JSON.parse(v) : padrao;
  } catch (e) {
    return padrao;
  }
}

/** Escolas de versões antigas do addon deixam de existir: o jogador escolhe de novo. */
function escolaValida(id) {
  return DADOS.escolas[id] ? id : "";
}

/**
 * @typedef {{
 *  escola: string, vigor: number, tox: number, runa: number, oleo: string, oleoCargas: number,
 *  sedeAte: number, kills: Record<string, number>, contrato: any, ultimoCast: number,
 *  ultimoSentido: number, kit: boolean, sujo: boolean, avisoTox: number
 * }} Estado
 */

/** @param {import("@minecraft/server").Player} p @returns {Estado} */
export function st(p) {
  let s = cache.get(p.id);
  if (!s) {
    s = {
      escola: escolaValida(str(p.getDynamicProperty("sp:escola"), "")),
      vigor: num(p.getDynamicProperty("sp:vigor"), 100),
      tox: num(p.getDynamicProperty("sp:tox"), 0),
      runa: num(p.getDynamicProperty("sp:runa"), 0),
      oleo: str(p.getDynamicProperty("sp:oleo"), ""),
      oleoCargas: num(p.getDynamicProperty("sp:oleo_cargas"), 0),
      sedeAte: 0,
      kills: json(p.getDynamicProperty("sp:kills"), {}),
      contrato: json(p.getDynamicProperty("sp:contrato"), null),
      ultimoCast: 0,
      ultimoSentido: 0,
      kit: p.getDynamicProperty("sp:kit") === true,
      sujo: false,
      avisoTox: 0,
    };
    cache.set(p.id, s);
  }
  return s;
}

/** @param {import("@minecraft/server").Player} p */
export function salvar(p) {
  const s = cache.get(p.id);
  if (!s || !s.sujo) return;
  p.setDynamicProperty("sp:escola", s.escola);
  p.setDynamicProperty("sp:vigor", Math.round(s.vigor));
  p.setDynamicProperty("sp:tox", Math.round(s.tox));
  p.setDynamicProperty("sp:runa", s.runa);
  p.setDynamicProperty("sp:oleo", s.oleo);
  p.setDynamicProperty("sp:oleo_cargas", s.oleoCargas);
  p.setDynamicProperty("sp:kills", JSON.stringify(s.kills));
  p.setDynamicProperty("sp:contrato", JSON.stringify(s.contrato));
  p.setDynamicProperty("sp:kit", s.kit);
  s.sujo = false;
}

export function esquecer(id) {
  cache.delete(id);
}

export function totalAbates(s) {
  let t = 0;
  for (const k in s.kills) t += s.kills[k];
  return t;
}

export function nivel(s) {
  return Math.min(50, Math.floor(Math.sqrt(totalAbates(s) * 1.5)));
}

/** @param {import("@minecraft/server").Player} p */
export function setCompleto(p, s) {
  if (!s.escola) return false;
  const eq = equip(p);
  if (!eq) return false;
  for (const slot of [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet]) {
    const it = eq.getEquipment(slot);
    if (!it || !it.typeId.startsWith("sp:") || !it.typeId.endsWith("_" + s.escola)) return false;
  }
  return true;
}

export function vigorMax(s) {
  return (s.escola === "grifo" ? 150 : s.escola === "lobo" ? 125 : 100) + Math.min(50, nivel(s) * 2);
}

export function toxMax(s) {
  return s.escola === "manticora" ? 150 : 100;
}

export function nomeEscola(s) {
  return s.escola ? DADOS.escolas[s.escola].nome : "Sem escola";
}

/** @param {import("@minecraft/server").Player} p */
export function segurandoPrata(p) {
  const it = itemNaMao(p);
  return !!it && it.typeId.startsWith("sp:espada_prata");
}

/** Quantas peças de armadura de escola (qualquer escola) o caçador está vestindo. */
export function pecasDeEscola(p) {
  const eq = equip(p);
  if (!eq) return 0;
  let n = 0;
  for (const slot of [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet]) {
    const it = eq.getEquipment(slot);
    if (it && /^sp:(capacete|peitoral|calcas|botas)_/.test(it.typeId)) n++;
  }
  return n;
}

/**
 * Proteção extra da armadura de escola, que cresce com o nível do caçador.
 * Nível 0: 5% • nível 25: 25% • nível 50: 45% (com as 4 peças). Vestir a armadura da SUA escola soma +5%.
 */
export function protecaoArmadura(p, s) {
  const n = pecasDeEscola(p);
  if (n === 0) return 0;
  const base = Math.min(0.45, 0.05 + nivel(s) * 0.008);
  const bonus = setCompleto(p, s) ? 0.05 : 0;
  return Math.min(0.5, (base * n) / 4 + bonus);
}
