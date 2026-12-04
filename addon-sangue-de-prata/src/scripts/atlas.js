// Atlas e Crônicas de Ermeria: o livro do mundo do add-on (dentro do jogo)
import { world } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { DADOS } from "./dados.js";
import { posCapital, posFortaleza, posAcademia } from "./rede.js";

const SETAS = ["norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste"];

function rumo(de, para) {
  const dx = para.x - de.x, dz = para.z - de.z;
  // norte = -z no Minecraft
  const ang = (Math.atan2(dx, -dz) * 180) / Math.PI;
  const i = ((Math.round(ang / 45) % 8) + 8) % 8;
  return `${SETAS[i]}, ${Math.round(Math.hypot(dx, dz))} blocos`;
}

async function pagina(p, titulo, corpo, icone) {
  const f = new ActionFormData().title(titulo).body(corpo);
  if (icone) f.button("Voltar", icone);
  else f.button("Voltar");
  await f.show(p);
}

/** @param {import("@minecraft/server").Player} p */
export async function abrirAtlas(p) {
  const f = new ActionFormData()
    .title("§l§4Atlas e Crônicas de Ermeria")
    .body("§7Um livro só do mundo do add-on: nações, reis, cidades, escolas, a Academia, os reinos além do véu, os personagens da saga e os símbolos de cada povo.\n\n§8A versão ilustrada, com o mapa desenhado, está no arquivo Atlas_de_Ermeria.pdf.")
    .button("O mundo e as eras", "textures/items/sp/atlas")
    .button("Onde estou? (mapa)", "textures/items/compass_item")
    .button("As quatro nações", "textures/items/sp/selo_valmora")
    .button("Escolas e fortalezas", "textures/items/sp/colar_lobo")
    .button("Academia e reinos além do véu", "textures/items/sp/coracao_brasas")
    .button("Personagens da saga", "textures/items/sp/livro_cacador")
    .button("Símbolos e brasões", "textures/items/sp/gravura_runas")
    .button("Fechar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  const telas = [mundo, mapa, nacoes, escolas, alemDoVeu, personagens, simbolos];
  if (r.selection < telas.length) {
    await telas[r.selection](p);
    return abrirAtlas(p);
  }
}

async function mundo(p) {
  const m = DADOS.historia.mundo;
  const eras = m.eras.map(([n, t], i) => `§6${i + 1}. ${n}\n§f${t}`).join("\n\n");
  const conc = m.conceitos.map(([n, t]) => `§d${n}\n§f${t}`).join("\n\n");
  await pagina(p, "O mundo de " + m.nome, `${m.resumo}\n\n§l§6As eras§r\n\n${eras}\n\n§l§6Palavras do mundo§r\n\n${conc}`);
}

async function mapa(p) {
  const spawn = world.getDefaultSpawnLocation();
  const l = p.location;
  const linhas = [`§f✚ Encruzilhada §7— ${rumo(l, spawn)}`, ""];
  for (const id of DADOS.ordemNacoes) {
    const n = DADOS.nacoes[id];
    linhas.push(`§6♛ ${n.capital} §7(${n.nome}) — ${rumo(l, posCapital(id, spawn))}`);
  }
  linhas.push("");
  linhas.push(`§5✦ Academia da Lua Violeta §7— ${rumo(l, posAcademia(spawn))}`);
  linhas.push("");
  for (const id of DADOS.ordemEscolas) {
    const e = DADOS.escolas[id];
    linhas.push(`§f⚔ ${e.fortaleza.nome} §7(${e.nome}) — ${rumo(l, posFortaleza(id, spawn))}`);
  }
  const x = Math.round(l.x - spawn.x), z = Math.round(l.z - spawn.z);
  await pagina(p, "Onde estou?", `§7Você está a §f${Math.abs(x)} §7blocos a ${x >= 0 ? "leste" : "oeste"} e §f${Math.abs(z)} §7a ${z >= 0 ? "sul" : "norte"} da Encruzilhada.\n\n${linhas.join("\n")}\n\n§8Siga as estradas: todas levam à Encruzilhada.`);
}

async function nacoes(p) {
  const f = new ActionFormData().title("As quatro nações").body("§7Cada nação ocupa um quarto do continente, ao redor da sua capital.");
  for (const id of DADOS.ordemNacoes) f.button(`§l${DADOS.nacoes[id].nome}\n§8${DADOS.nacoes[id].governante}`, `textures/items/sp/selo_${id}`);
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined || r.selection >= DADOS.ordemNacoes.length) return;
  const id = DADOS.ordemNacoes[r.selection];
  const n = DADOS.nacoes[id];
  const brasao = { sol: "um sol dourado de doze raios", ancora: "uma âncora de prata sobre ondas", torre: "uma torre branca de três ameias", carvalho: "um carvalho dourado de raízes à mostra" }[n.brasao] || n.brasao;
  await pagina(
    p,
    n.nome,
    `§7Capital: §f${n.capital} §7(${n.direcao})\n§7Governante: §f${n.governante}\n§7Lema: §o${n.lema}§r\n§7Brasão: §f${brasao}\n\n${n.desc}\n\n§6Como é ${n.titulo === "Rei" ? "o rei" : n.titulo === "Príncipe" ? "o príncipe" : "a " + n.titulo.toLowerCase()}:§f ${n.persona}`,
    `textures/items/sp/selo_${id}`,
  );
  return nacoes(p);
}

async function escolas(p) {
  const linhas = DADOS.ordemEscolas.map((id) => {
    const e = DADOS.escolas[id];
    return `§l${e.nome}§r\n§7Fortaleza: §f${e.fortaleza.nome}${e.fortaleza.montanha ? " §8(no cume de uma montanha, com túnel e escadaria por dentro da rocha)" : ""}\n§7Mestre: §f${e.mestre}\n§7Lema: §o${e.lema}`;
  });
  await pagina(p, "Escolas e fortalezas", "§7As oito escolas de caçadores formam um anel ao redor da Encruzilhada.\n\n" + linhas.join("\n\n"));
}

async function alemDoVeu(p) {
  const reinos = Object.values(DADOS.reinos).map((r) => `§5§l${r.nome}§r\n§f${r.desc}`).join("\n\n");
  await pagina(
    p,
    "Academia e reinos além do véu",
    "§5§lAcademia da Lua Violeta§r\n§fTorre de magas a sudeste da Encruzilhada. Biblioteca, laboratório de alquimia, sala de encantamentos e observatório. No jardim fica o Portal Violeta, que leva aos reinos além do véu.\n\n" +
      reinos +
      "\n\n§8Os reinos são lugares fechados pela névoa. Para voltar, pise na Pedra do Retorno.",
  );
}

async function personagens(p) {
  const l = DADOS.historia.personagens.map(([n, t]) => `§6${n}\n§f${t}`).join("\n\n");
  const gov = DADOS.ordemNacoes.map((id) => `§6${DADOS.nacoes[id].governante}\n§f${DADOS.nacoes[id].persona}`).join("\n\n");
  await pagina(p, "Personagens da saga", l + "\n\n" + gov);
}

async function simbolos(p) {
  const runas = DADOS.runas.map((r) => `§b${r.nome}§f: ${r.desc}`).join("\n");
  const esc = DADOS.ordemEscolas.map((id) => `§f${DADOS.escolas[id].nome}: §7emblema — ${DADOS.escolas[id].emblema_nome}`).join("\n");
  await pagina(
    p,
    "Símbolos e brasões",
    "§l§6Brasões das nações§r\n§fSolcárdia: sol dourado sobre vermelho\nBrumária: âncora de prata sobre cinza\nValmora: torre branca sobre azul\nTharnvale: carvalho dourado sobre verde\n\n" +
      "§l§6Emblemas das escolas§r\n" + esc + "\n\n§l§6Runas§r\n" + runas +
      "\n\n§l§6Sinais do mapa§r\n§f✚ Encruzilhada  ♛ capital  ⚔ fortaleza  ✦ Academia  ◆ objetivo da história",
  );
}
