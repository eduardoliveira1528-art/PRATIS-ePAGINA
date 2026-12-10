// Academia da Lua Violeta: torre das magas, aprimoramento de runas e purificação do sangue
import { caminho, telaAprendiz, corrompido } from "./magia.js";
import { world, system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { st } from "./estado.js";
import { nivelRunas } from "./combate.js";
import { som, particula, dist, contarItem, removerItem, darItem } from "./util.js";
import { Obra, chao, carregado, gerarAcademia, ACADEMIA_NPCS, placa, rngDe } from "./construcao.js";
import { posAcademia, entradaAcademia } from "./rede.js";
import { eventoHistoria, telaHistoria } from "./historia.js";
import { telaPortal } from "./reinos.js";

const NOME = "Academia da Lua Violeta";
const CUSTO_RUNA = [40, 80, 140, 220, 320];
const NOMES_MAGAS = ["Maga Liora", "Maga Sevra", "Maga Ondine", "Maga Tamsin", "Maga Corvina", "Maga Elsabet"];
const FALAS_MAGAS = [
  "A lua violeta só aparece para quem estuda as estrelas com paciência.",
  "Runas não são enfeites, caçador. Cada traço é uma promessa ao caos.",
  "A Arquimaga recebe todos que sobem a escada. Poucos sobem até o fim.",
  "Já vi bruxos que tratam magia como martelo. Ela é mais parecida com um rio.",
  "Os portais antigos estão dormindo. Alguém terá de acordá-los.",
  "Prata para os mortos, aço para os vivos, e paciência para nós.",
];
let construindo = false;

/** @returns {{x:number,y:number,z:number,pronta:boolean}|undefined} */
export function infoAcademia() {
  const v = world.getDynamicProperty("sp:academia");
  if (typeof v !== "string") return undefined;
  try {
    return JSON.parse(v);
  } catch (e) {
    return undefined;
  }
}

export function centroAcademia() {
  return infoAcademia() || { ...posAcademia(world.getDefaultSpawnLocation()), y: 0, pronta: false };
}

function alturaBase(dim, alvo) {
  const ys = [];
  for (const [dx, dz] of [[0, 0], [-16, -16], [16, -16], [-16, 16], [16, 16], [0, -20], [0, 20], [-20, 0], [20, 0]]) {
    const g = chao(dim, alvo.x + dx, alvo.z + dz);
    if (g) ys.push(g.id.includes("water") ? g.y : g.y + 1);
  }
  ys.sort((a, b) => a - b);
  const y = ys.length ? ys[Math.floor(ys.length / 2)] : 70;
  return Math.max(64, Math.min(140, y));
}

/** Ergue a academia quando alguém se aproxima e mantém seus moradores. Chamado a cada ~5 s. */
export function tickAcademia() {
  const dim = world.getDimension("overworld");
  const info = infoAcademia();
  const alvo = info || posAcademia(world.getDefaultSpawnLocation());
  const perto = world.getAllPlayers().filter((p) => p.dimension.id === dim.id && Math.hypot(p.location.x - alvo.x, p.location.z - alvo.z) < 140);
  if (!perto.length) return;
  if (!info || !info.pronta) {
    if (construindo || !carregado(dim, alvo, 28)) return;
    construindo = true;
    construir(dim, alvo);
    return;
  }
  if (perto.some((p) => dist(p.location, info) < 64) && carregado(dim, info, 20)) povoar(dim, info);
}

function construir(dim, alvo) {
  const y = alturaBase(dim, alvo);
  const centro = { x: alvo.x, y, z: alvo.z };
  const obra = new Obra(dim, centro);
  system.runJob(
    (function* () {
      try {
        yield* gerarAcademia(obra);
        world.setDynamicProperty("sp:academia", JSON.stringify({ ...centro, pronta: true }));
        const e = entradaAcademia(centro);
        placa(dim, { x: e.x + 4, z: e.z }, { x: 0, z: -1 }, `§l§5${NOME}§r\nmagas, runas\ne portais`);
        for (const p of dim.getPlayers({ location: centro, maxDistance: 160 })) {
          p.onScreenDisplay.setTitle("§5" + NOME, { subtitle: "§7a torre desperta sob a lua", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
        }
        system.runTimeout(() => povoar(dim, centro), 10);
      } finally {
        construindo = false;
      }
    })(),
  );
}

function povoar(dim, info) {
  const abs = (r) => ({ x: info.x + r.x + 0.5, y: info.y + r.y, z: info.z + r.z + 0.5 });
  let presentes = [];
  try {
    presentes = dim.getEntities({ location: info, maxDistance: 48, families: ["sp_academia"] });
  } catch (e) {
    return;
  }
  if (!presentes.some((e) => e.typeId === "sp:arquimaga")) {
    try {
      const casa = abs(ACADEMIA_NPCS.arquimaga);
      const a = dim.spawnEntity("sp:arquimaga", casa);
      a.nameTag = "§5Arquimaga Isolde Vaelmar\n§7Academia da Lua Violeta";
      a.setDynamicProperty("sp:casa", casa);
    } catch (e) {
      /* nada */
    }
  }
  const magas = presentes.filter((e) => e.typeId === "sp:maga").length;
  const rnd = rngDe(system.currentTick);
  for (let i = magas; i < ACADEMIA_NPCS.magas.length; i++) {
    try {
      const casa = abs(ACADEMIA_NPCS.magas[i]);
      const m = dim.spawnEntity("sp:maga", casa);
      m.nameTag = `§d${NOMES_MAGAS[Math.floor(rnd() * NOMES_MAGAS.length)]}`;
      m.setDynamicProperty("sp:casa", casa);
    } catch (e) {
      /* nada */
    }
  }
}

// ---------------------------------------------------------------------------
// Conversas
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function falarComArquimaga(p) {
  if (await eventoHistoria(p, "falar", "arquimaga")) return;
  const n = nivelRunas(p);
  const r = await new ActionFormData()
    .title("§l§5Arquimaga Isolde Vaelmar")
    .body(
      "§o\"Um caçador na minha torre. Que raro. Fale, mas fale com cuidado: as paredes daqui escutam.\"§r\n\n" +
        `§7Nível das suas runas: §d${"◆".repeat(n)}${"◇".repeat(5 - n)} §7(${n}/5)`,
    )
    .button("Lições arcanas")
    .button("Aprimorar runas")
    .button("Purificar o sangue\n§820 florins")
    .button("A história e os portais")
    .button(caminho(p) === "violeta" ? "§dLições do Círculo" : caminho(p) === "sombra" ? "§5Falar sobre o pacto" : "§dTornar-se aprendiz da torre")
    .button("Até logo")
    .show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection === 4) return telaAprendiz(p);
  if (r.selection === 0) {
    await new ActionFormData()
      .title("Lições arcanas")
      .body(
        "§f• §dRunas§f são os sinais que você traça com a Gravura de Runas. Agache e use para trocar de runa.\n\n" +
          "§f• Cada monstro teme uma runa. O Bestiário diz qual.\n\n" +
          "§f• Aqui eu fortaleço as suas runas: cada nível aumenta em 20% o poder delas.\n\n" +
          "§f• Elixires deixam toxinas no sangue. Eu posso limpá-las de uma vez, por um preço modesto.\n\n" +
          "§f• Nas torres altas guardamos a biblioteca, o laboratório de alquimia e a mesa de encantamentos. Use-os à vontade.",
      )
      .button("Voltar")
      .show(p);
    return falarComArquimaga(p);
  }
  if (r.selection === 1) return aprimorar(p);
  if (r.selection === 2) {
    const s = st(p);
    if (s.tox <= 0) p.sendMessage("§7Seu sangue já está limpo.");
    else if (!removerItem(p, "sp:florim", 20)) p.sendMessage("§cVocê precisa de 20 florins.");
    else {
      s.tox = 0;
      s.sujo = true;
      particula(p.dimension, "minecraft:totem_particle", { x: p.location.x, y: p.location.y + 1, z: p.location.z });
      som(p.dimension, "random.levelup", p.location, 0.5, 1.6);
      p.sendMessage("§dA Arquimaga traça um sinal no ar. As toxinas deixam o seu sangue.");
    }
    return;
  }
  if (r.selection === 3) {
    const r2 = await new ActionFormData()
      .title("A história e os portais")
      .body("§o\"O Portal Violeta fica no jardim, cercado por quatro pilares de ametista. Pise no círculo central e ele mostrará os reinos que você pode alcançar.\"")
      .button("Ver a minha história")
      .button("Usar o Portal Violeta agora")
      .button("Voltar")
      .show(p);
    if (r2.selection === 0) return telaHistoria(p, "arquimaga");
    if (r2.selection === 1) return telaPortal(p);
    return falarComArquimaga(p);
  }
}

/** @param {import("@minecraft/server").Player} p */
async function aprimorar(p) {
  const n = nivelRunas(p);
  const florins = contarItem(p, "sp:florim");
  if (n >= 5) {
    await new ActionFormData().title("Runas").body("§dSuas runas já brilham com toda a força que eu sei dar.").button("Voltar").show(p);
    return falarComArquimaga(p);
  }
  const custo = CUSTO_RUNA[n];
  const r = await new ActionFormData()
    .title("Aprimorar runas")
    .body(`§7Nível atual: §d${n}/5 §7(+${n * 20}% de poder)\n§7Próximo: §d${n + 1}/5 §7(+${(n + 1) * 20}%)\n\n§7Custo: §e${custo} florins §8(você tem ${florins})`)
    .button(`Aprimorar por ${custo} florins`)
    .button("Voltar")
    .show(p);
  if (r.selection !== 0) return falarComArquimaga(p);
  if (!removerItem(p, "sp:florim", custo)) {
    p.sendMessage(`§cFlorins insuficientes (${florins}/${custo}).`);
    return;
  }
  p.setDynamicProperty("sp:runa_nivel", n + 1);
  som(p.dimension, "block.enchanting_table.use", p.location, 1, 0.8);
  particula(p.dimension, "minecraft:totem_particle", { x: p.location.x, y: p.location.y + 1, z: p.location.z });
  p.sendMessage(`§dSuas runas agora estão no nível ${n + 1}.`);
  return aprimorar(p);
}

/** @param {import("@minecraft/server").Player} p @param {import("@minecraft/server").Entity} npc */
export async function falarComMaga(p, npc) {
  const nome = (npc.nameTag || "Maga").split("\n")[0];
  if (corrompido(p)) {
    p.sendMessage(`§5${nome}: §o"Afaste-se. Você carrega as sombras."`);
    return;
  }
  const r = await new ActionFormData()
    .title(nome)
    .body(`§o"${FALAS_MAGAS[Math.floor(Math.random() * FALAS_MAGAS.length)]}"`)
    .button("Pedir um conselho")
    .button("Comprar um pergaminho de cura\n§85 florins")
    .button("Até logo")
    .show(p);
  if (r.selection === 0) {
    await new ActionFormData()
      .title(nome)
      .body("§7Suba a escada em espiral da torre: biblioteca no 1º andar, alquimia no 2º, encantamentos no 3º e o observatório no topo. A Arquimaga fica no salão de entrada.")
      .button("Obrigado")
      .show(p);
  } else if (r.selection === 1) {
    if (removerItem(p, "sp:florim", 5)) {
      darItem(p, "minecraft:golden_apple", 1);
      p.sendMessage("§dA maga entrega um fruto dourado encantado.");
    } else p.sendMessage("§cVocê precisa de 5 florins.");
  }
}

/** Texto para o mapa do Diário. */
export function linhaAcademia(p) {
  const a = infoAcademia();
  if (a && a.pronta) return `§5${NOME} §7— §e${a.x}, ${a.y}, ${a.z} §8(${Math.round(dist(p.location, a))} blocos)`;
  const c = centroAcademia();
  return `§8${NOME} — envolta em brumas, perto de §7${Math.round(c.x)}, ${Math.round(c.z)}`;
}
