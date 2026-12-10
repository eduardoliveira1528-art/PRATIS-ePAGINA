// Interfaces: Diário do Caçador (status, escola, bestiário, contratos, loja e ajuda)
import { ilus } from "./ilustracoes.js";
import { world, system } from "@minecraft/server";
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
import { DADOS } from "./dados.js";
import { st, nivel, totalAbates, vigorMax, toxMax, nomeEscola, setCompleto, protecaoArmadura, pecasDeEscola } from "./estado.js";
import { darItem, contarItem, removerItem, som, dist } from "./util.js";
import { telaEscolhaInicial, irParaFortaleza, infoFortaleza } from "./fortaleza.js";
import { vilaMaisProxima, listaVilas } from "./vilas.js";
import { telaMeditacao } from "./meditacao.js";
import { abrirLivro } from "./livro.js";
import { linhaAcademia } from "./academia.js";
import { linhaMagia } from "./magia.js";
import { linhasCapitais } from "./cidades.js";
import { linhasReinos } from "./reinos.js";
import { telaHistoria } from "./historia.js";
import { abrirAtlas } from "./atlas.js";

const nome = (id) => DADOS.nomes[id] || id;

// ---------------------------------------------------------------------------
// Contratos
// ---------------------------------------------------------------------------

export const CONTRATOS = Object.entries(DADOS.monstros).map(([tid, m]) => {
  const n = m.chefe ? 1 : m.florins <= 4 ? 6 : m.florins <= 10 ? 4 : m.florins <= 20 ? 2 : 1;
  return {
    alvo: tid,
    n,
    nome: m.nome,
    chefe: m.chefe,
    recompensa: Math.round(m.florins * n * 1.5 + 10),
  };
});

function contratosDoDia() {
  const dia = Math.floor(world.getAbsoluteTime() / 24000);
  const comuns = CONTRATOS.filter((c) => !c.chefe);
  const chefes = CONTRATOS.filter((c) => c.chefe);
  // embaralhamento determinístico pelo dia
  let semente = (dia * 9301 + 49297) % 233280;
  const rnd = () => {
    semente = (semente * 9301 + 49297) % 233280;
    return semente / 233280;
  };
  const lista = [...comuns].sort(() => rnd() - 0.5).slice(0, 6);
  lista.push(chefes[dia % chefes.length]);
  return lista;
}

/** @param {import("@minecraft/server").Player} p */
export function progressoContrato(p, tipo) {
  const s = st(p);
  const c = s.contrato;
  if (!c || c.alvo !== tipo) return;
  c.feitos += 1;
  s.sujo = true;
  if (c.feitos >= c.n) {
    darItem(p, "sp:florim", c.recompensa);
    p.onScreenDisplay.setTitle("§6Contrato cumprido!", {
      subtitle: `§f${c.nome} §7— recompensa: §e${c.recompensa} florins`,
      fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20,
    });
    som(p.dimension, "random.levelup", p.location, 1, 1);
    s.contrato = null;
  } else {
    p.onScreenDisplay.setActionBar(`§6Contrato: §f${c.nome} ${c.feitos}/${c.n}`);
  }
}

/** @param {import("@minecraft/server").Player} p */
export async function telaContratos(p) {
  const s = st(p);
  const f = new ActionFormData().title("§lQuadro de Contratos");
  const lista = contratosDoDia();
  let corpo = "Os aldeões pagam bem para quem livra a região dos monstros.\n";
  if (s.contrato) {
    corpo += `\n§6Contrato ativo: §f${s.contrato.nome} §7(${s.contrato.feitos}/${s.contrato.n}) — §e${s.contrato.recompensa} florins§r\n`;
  }
  corpo += "\n§7Os contratos mudam a cada dia do jogo.";
  f.body(corpo);
  for (const c of lista) {
    f.button(`${c.chefe ? "§4[CHEFE] " : ""}§0${c.nome} x${c.n}\n§2${c.recompensa} florins`);
  }
  if (s.contrato) f.button("§cAbandonar contrato atual");
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection < lista.length) {
    const c = lista[r.selection];
    if (s.contrato) {
      const conf = await new MessageFormData()
        .title("Trocar contrato?")
        .body(`Você já tem um contrato ativo (${s.contrato.nome}). Deseja trocá-lo por: ${c.nome} x${c.n}?`)
        .button1("Sim, trocar")
        .button2("Não")
        .show(p);
      if (conf.selection !== 0) return telaContratos(p);
    }
    s.contrato = { alvo: c.alvo, n: c.n, feitos: 0, nome: c.nome, recompensa: c.recompensa };
    s.sujo = true;
    p.sendMessage(`§6Contrato aceito: §fabater ${c.n}x ${c.nome}§6. Recompensa: §e${c.recompensa} florins.`);
    if (c.chefe) {
      const m = DADOS.monstros[c.alvo];
      if (m.ritual) p.sendMessage(`§7Dica: crie o item §f${nome("sp:" + m.ritual)}§7 na Bancada de Alquimia para invocar o chefe.`);
    }
    return;
  }
  if (s.contrato && r.selection === lista.length) {
    s.contrato = null;
    s.sujo = true;
    p.sendMessage("§cContrato abandonado.");
    return telaContratos(p);
  }
  return abrirDiario(p);
}

// ---------------------------------------------------------------------------
// Escolas
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function telaEscolha(p) {
  const s = st(p);
  if (!s.escola) return telaEscolhaInicial(p, false);
  const e = DADOS.escolas[s.escola];
  const r = await new ActionFormData()
    .title(e.nome)
    .body(
      `§l${e.titulo}§r\n§o"${e.lema}"§r\n\n${e.descricao}\n\n§ePassiva: §f${e.passiva}\n§bConjunto: §f${e.conjunto}\n\n` +
        `§7Fortaleza: §f${e.fortaleza.nome}\n§7Mestre: §f${e.mestre}\n§7Emblema (para criar equipamento): §f${e.emblema_nome}\n\n` +
        "§7Para trocar de escola beba o §5Elixir da Mutação§7.",
    )
    .button("Viajar para a Fortaleza")
    .button("Voltar")
    .show(p);
  if (r.selection === 0) return viajar(p);
  return abrirDiario(p);
}

const ultimaViagem = new Map();

/** @param {import("@minecraft/server").Player} p */
function viajar(p) {
  const s = st(p);
  if (!s.escola) return;
  const t = ultimaViagem.get(p.id) || -99999;
  const falta = Math.ceil((t + 2400 - system.currentTick) / 20);
  if (falta > 0 && p.getGameMode() !== "creative") {
    p.sendMessage(`§cVocê ainda está cansado da última viagem. Aguarde ${falta}s.`);
    return;
  }
  ultimaViagem.set(p.id, system.currentTick);
  irParaFortaleza(p, s.escola, false);
}

/** @param {import("@minecraft/server").Player} p */
async function telaMapa(p) {
  const linhas = [];
  for (const id of DADOS.ordemEscolas) {
    const e = DADOS.escolas[id];
    const f = infoFortaleza(id);
    linhas.push(
      f && f.pronta
        ? `§f${e.fortaleza.nome} §7(${e.nome}) — §e${f.x}, ${f.y}, ${f.z} §8(${Math.round(dist(p.location, f))} blocos)`
        : `§8${e.fortaleza.nome} — ainda envolta em brumas`,
    );
  }
  const v = vilaMaisProxima(p.location);
  const total = listaVilas().length;
  const paisagem = world.getDynamicProperty("sp:paisagem") !== false;
  const corpo =
    "§l§6Capitais§r\n" + linhasCapitais(p).join("\n") +
    "\n\n§l§6Fortalezas§r\n" + linhas.join("\n") +
    "\n\n§l§5Academia§r\n" + linhaAcademia(p) +
    "\n\n§l§dMagia§r\n" + linhaMagia(p) +
    "\n\n§l§5Reinos além do véu§r\n" + linhasReinos(p).join("\n") +
    `\n\n§l§6Povoados conhecidos: §r§f${total}\n` +
    (v ? `§7Mais próximo: §f${v.nome} §7(${v.regiao}) — §e${v.x}, ${v.y}, ${v.z} §8(${Math.round(v.d)} blocos)` : "§7Nenhum povoado descoberto. Explore o mundo!") +
    "\n\n§7Nações: Valmora ao norte (neve), Tharnvale a leste (bosques e pomares), Solcárdia ao sul (areias) e Brumária a oeste (pântanos e costa). As estradas ligam tudo à Encruzilhada.";
  const r = await new ActionFormData()
    .title(ilus("§lMapa de Ermeria", "mapa"))
    .body(corpo)
    .button("Voltar")
    .button(paisagem ? "Paisagens de Ermeria: §2ligadas" : "Paisagens de Ermeria: §4desligadas")
    .show(p);
  if (r.selection === 1) {
    world.setDynamicProperty("sp:paisagem", !paisagem);
    p.sendMessage(paisagem ? "§7O terreno não será mais transformado nas regiões do mod." : "§7O terreno voltará a ser transformado nas regiões do mod conforme você explora.");
    return telaMapa(p);
  }
  return abrirDiario(p);
}

// ---------------------------------------------------------------------------
// Bestiário
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
async function telaBestiario(p) {
  const s = st(p);
  const cats = Object.keys(DADOS.categorias);
  const f = new ActionFormData().title("§lBestiário").body(`Monstros abatidos: §e${totalAbates(s)}`);
  for (const c of cats) {
    const ms = Object.entries(DADOS.monstros).filter(([, m]) => m.cat === c);
    const vistos = ms.filter(([t]) => (s.kills[t] || 0) > 0).length;
    f.button(`§l${DADOS.categorias[c].nome}§r\n§8${vistos}/${ms.length} catalogados`);
  }
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= cats.length) return abrirDiario(p);
  return telaCategoria(p, cats[r.selection]);
}

/** @param {import("@minecraft/server").Player} p */
async function telaCategoria(p, cat) {
  const s = st(p);
  const c = DADOS.categorias[cat];
  const ms = Object.entries(DADOS.monstros).filter(([, m]) => m.cat === cat);
  const f = new ActionFormData()
    .title(c.nome)
    .body(`${c.desc}\n\n§7Fraquezas gerais: §f${nome("sp:oleo_" + cat)}§7, §f${nome("sp:" + c.bomba)}§7.`);
  for (const [t, m] of ms) {
    const k = s.kills[t] || 0;
    f.button(`${m.chefe ? "§4" : "§0"}${m.nome}\n§8${k > 0 ? "abatidos: " + k : "não catalogado"}`);
  }
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= ms.length) return telaBestiario(p);
  const [t, m] = ms[r.selection];
  const k = s.kills[t] || 0;
  const runa = DADOS.runas.find((x) => x.id === m.runa);
  let corpo = `§l${m.nome}§r ${m.chefe ? "§4(Chefe)" : ""}\n§7Categoria: §f${c.nome}\n§7Onde encontrar: §f${m.habitat}\n\n`;
  if (k > 0) {
    corpo +=
      `§o${m.lore}§r\n\n§7Vida: §c${m.vida} §7| Dano: §c${m.dano}\n` +
      `§aFraquezas:\n §f• ${nome("sp:oleo_" + m.cat)}\n §f• ${nome("sp:" + m.bomba)}\n §f• ${runa ? runa.nome : "?"}\n` +
      `${m.cat === "espectro" || m.cat === "vampirico" ? " §f• Lâminas de prata (aço causa metade do dano)\n" : " §f• Lâminas de prata\n"}` +
      `\n§7Recompensa: §e${m.florins} florins §7| Abatidos: §f${k}`;
  } else {
    corpo += "§8???\n\nAbata uma destas criaturas para revelar a história, os atributos e as fraquezas.";
  }
  await new ActionFormData().title(ilus(m.nome, (k > 0 ? "m_" : "s_") + t.replace("sp:", ""))).body(corpo).button("Voltar").show(p);
  return telaCategoria(p, cat);
}

// ---------------------------------------------------------------------------
// Loja
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function telaLoja(p) {
  const saldo = contarItem(p, "sp:florim");
  const f = new ActionFormData().title("§lMercador Ambulante").body(`Seus florins: §e${saldo}`);
  for (const o of DADOS.loja) f.button(`§0${nome(o.item)} x${o.qtd}\n§2${o.preco} florins`);
  f.button("§6Vender partes de monstros (2 florins cada)");
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection < DADOS.loja.length) {
    const o = DADOS.loja[r.selection];
    if (removerItem(p, "sp:florim", o.preco)) {
      darItem(p, o.item, o.qtd);
      som(p.dimension, "random.orb", p.location, 1, 1.2);
      p.sendMessage(`§aComprado: ${nome(o.item)} x${o.qtd}`);
    } else {
      p.sendMessage(`§cFlorins insuficientes (precisa de ${o.preco}).`);
    }
    return telaLoja(p);
  }
  if (r.selection === DADOS.loja.length) {
    let total = 0;
    for (const parte of Object.keys(DADOS.partes)) {
      const n = contarItem(p, parte);
      if (n > 0 && removerItem(p, parte, n)) total += n;
    }
    if (total > 0) {
      darItem(p, "sp:florim", total * 2);
      p.sendMessage(`§aVocê vendeu ${total} partes por §e${total * 2} florins§a.`);
    } else p.sendMessage("§7Você não tem partes de monstros para vender.");
    return telaLoja(p);
  }
  return abrirDiario(p);
}

// ---------------------------------------------------------------------------
// Status e ajuda
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
async function telaStatus(p) {
  const s = st(p);
  const c = s.contrato;
  const runa = DADOS.runas[s.runa];
  const corpo =
    `§7Escola: §f${nomeEscola(s)}${setCompleto(p, s) ? " §b(conjunto completo)" : ""}\n` +
    `§7Nível de caçador: §e${nivel(s)}\n` +
    `§7Armadura de escola: §f${pecasDeEscola(p)}/4 peças §7— proteção extra §b${Math.round(protecaoArmadura(p, s) * 100)}%\n` +
    `§7Monstros abatidos: §f${totalAbates(s)}\n` +
    `§7Vigor: §b${Math.round(s.vigor)}/${vigorMax(s)}\n` +
    `§7Toxicidade: §a${Math.round(s.tox)}/${toxMax(s)}\n` +
    `§7Runa selecionada: §f${runa.nome}\n` +
    `§7Óleo na lâmina: §f${s.oleo ? DADOS.categorias[s.oleo].nome + " (" + s.oleoCargas + " golpes)" : "nenhum"}\n` +
    `§7Contrato: §f${c ? `${c.nome} ${c.feitos}/${c.n}` : "nenhum"}\n` +
    `§7Florins: §e${contarItem(p, "sp:florim")}`;
  await new ActionFormData().title("§lFicha do Caçador").body(corpo).button("Voltar").show(p);
  return abrirDiario(p);
}

const AJUDA = [
  ["Primeiros passos",
    "1. Ao entrar, escolha sua §lescola§r: você nasce na fortaleza dela com colar, espadas e armadura da escola.\n" +
    "2. Espadas de §fprata§r ferem muito mais os monstros; espadas de aço servem para o resto.\n" +
    "3. Monstros surgem pelo mundo conforme o bioma e a hora do dia. O Bestiário mostra onde.\n" +
    "4. O colar vibra (aviso na tela) quando há monstros por perto. Use-o para localizá-los.\n" +
    "5. Fale com o §6Mestre§r da fortaleza (arsenal, lições, contratos) e com os bruxos (conselhos).\n" +
    "6. Explore: povoados surgem pelo mapa com §fQuadro de Avisos§r e mercador."],
  ["Runas e Vigor",
    "Segure a §fGravura de Runas§r:\n• Usar: lança a runa selecionada.\n• Agachar + usar: troca a runa.\n\n" +
    "Runas gastam §bVigor§r, que se recupera sozinho.\n" +
    "• Vento: empurra e fere em cone.\n• Brasa: incendeia em cone.\n• Égide: escudo de absorção.\n" +
    "• Grilhão: círculo que prende monstros.\n• Encanto: deixa o alvo lento, fraco e cego."],
  ["Alquimia",
    "Construa a §fBancada de Alquimia§r (garrafas + suporte de poções + tábuas).\n\n" +
    "• §lElixires§r: bebidas com efeitos fortes. Cada uma aumenta a §aToxicidade§r; acima do limite você sofre overdose.\n" +
    "• §lÓleos§r: use para cobrir a lâmina — +50% de dano contra uma categoria por 40 golpes.\n" +
    "• §lBombas§r: arremesse como bola de neve.\n" +
    "• §lRituais§r: invocam chefes.\n\nIngredientes: partes de monstros + itens comuns."],
  ["Meditação",
    "Para meditar: §lagache e use o Diário§r, agache e use uma §ffogueira§r com a mão vazia, ou escolha §lMeditar§r no Diário.\n\n" +
    "Escolha quanto tempo meditar (1, 3 ou 6 horas, ou até o amanhecer, o meio-dia ou o anoitecer). Ao terminar:\n" +
    "• vida e vigor cheios e toxicidade zerada;\n" +
    "• os §lelixires que estão no seu inventário§r voltam a ter 3 doses (5 na Escola da Mantícora).\n\n" +
    "§cElixires que você não carrega não são recuperados.§r Guarde ao menos 1 dose de cada para poder reabastecer.\n" +
    "Não é possível meditar com inimigos por perto, logo depois de lutar ou dentro d'água. Andar interrompe a meditação."],
  ["Contratos, loja e chefes",
    "No §lQuadro de Contratos§r aceite uma caçada; ao concluí-la você recebe §eflorins§r automaticamente.\n" +
    "Gaste florins com o Mercador ou venda partes de monstros.\n\n" +
    "Chefes (Guardião do Bosque, Vampiro Ancestral, Dragão Ancião, Rainha da Cripta) são invocados com itens de ritual " +
    "e deixam §dMutágenos§r e §6Troféus§r — troféus dão bônus na mão secundária."],
  ["Prata e equipamentos",
    "§fMinério de Prata§r aparece no subsolo (Y -48 a 48). Funda a Prata Bruta na fornalha.\n\n" +
    "Equipamentos de escola são criados com o §femblema§r da escola:\n" +
    DADOS.ordemEscolas.map((id) => ` • ${DADOS.escolas[id].nome}: ${DADOS.escolas[id].emblema_nome}`).join("\n") +
    "\n\nUse o conjunto completo da SUA escola para ganhar o bônus de conjunto."],
];

/** @param {import("@minecraft/server").Player} p */
async function telaAjuda(p) {
  const f = new ActionFormData().title("§lGuia do Caçador").body("Escolha um tópico:");
  for (const [t] of AJUDA) f.button(t);
  f.button("Voltar");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  if (r.selection >= AJUDA.length) return abrirDiario(p);
  const [t, txt] = AJUDA[r.selection];
  await new ActionFormData().title(t).body(txt).button("Voltar").show(p);
  return telaAjuda(p);
}

// ---------------------------------------------------------------------------
// Menu principal
// ---------------------------------------------------------------------------

/** @param {import("@minecraft/server").Player} p */
export async function abrirDiario(p) {
  const s = st(p);
  const f = new ActionFormData()
    .title("§lDiário do Caçador")
    .body(`§7${nomeEscola(s)} • Nível ${nivel(s)} • ${contarItem(p, "sp:florim")} florins`)
    .button("Ficha do Caçador")
    .button(s.escola ? "Minha Escola" : "§5Escolher Escola")
    .button("Bestiário")
    .button("Quadro de Contratos")
    .button("Mercador")
    .button("Meditar")
    .button("Mapa de Ermeria")
    .button("Guia do Caçador")
    .button("§1Livro do Caçador (manual)")
    .button("§6História: A Saga do Sangue de Prata")
    .button("§4Atlas e Crônicas de Ermeria");
  const r = await f.show(p);
  if (r.canceled || r.selection === undefined) return;
  const telas = [telaStatus, telaEscolha, telaBestiario, telaContratos, telaLoja, telaMeditacao, telaMapa, telaAjuda, abrirLivro, telaHistoria, abrirAtlas];
  return telas[r.selection](p);
}

/** Abre um formulário mesmo que o chat/menu ainda esteja fechando. */
export function abrirComTentativas(p, fn) {
  system.run(() => {
    fn(p).catch(() => {});
  });
}
