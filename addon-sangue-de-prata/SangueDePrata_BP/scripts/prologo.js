// Prólogo: a história de origem do caçador, contada antes da escolha da escola.
// Cada página vem com a câmera girando devagar sobre o mundo, escurecendo entre uma cena e outra.
import { system } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { som } from "./util.js";

const PAGINAS = [
  {
    titulo: "§l§6Ermeria, há vinte invernos",
    texto:
      "§fA aldeia de Vau do Salgueiro dormia quando a névoa desceu do pântano.\n\n" +
      "§7Ninguém ouviu os carniçais chegarem. Ao amanhecer, restavam cinzas, cercas partidas e uma criança " +
      "escondida dentro de um barril de sal.\n\n§fEssa criança era você.",
    som: "ambient.weather.thunder",
    alt: 26,
  },
  {
    titulo: "§l§6O caçador de manto cinzento",
    texto:
      "§fUm forasteiro apareceu à tarde, com duas espadas às costas: uma de aço, outra de prata.\n\n" +
      "§7Ele queimou os corpos, contou as pegadas e matou o último carniçal na beira do rio. " +
      "Depois olhou para você por muito tempo.\n\n§o\"Não tem mais ninguém, não é? Então vem comigo. " +
      "O mundo é cruel com quem fica parado.\"",
    som: "mob.horse.idle",
    alt: 18,
  },
  {
    titulo: "§l§6As oito fortalezas",
    texto:
      "§fEm Ermeria, oito escolas de caçadores guardam o continente dos monstros.\n\n" +
      "§7Cada uma ensina de um jeito: a força do urso, a astúcia do gato, o voo do grifo, a paciência da garça, " +
      "a sombra do lince, o veneno da víbora, a fúria da mantícora e a disciplina do lobo.\n\n" +
      "§fTodo outono, os mestres recebem as crianças sem lar. Poucas ficam. Menos ainda sobrevivem.",
    som: "block.bell.hit",
    alt: 40,
  },
  {
    titulo: "§l§4A Prova das Mutações",
    texto:
      "§fSete noites de elixires amargos, febre e sonhos com olhos que brilham no escuro.\n\n" +
      "§7Das onze crianças daquele outono, só você acordou na oitava manhã.\n\n" +
      "§fSeu coração agora bate devagar. Seus olhos enxergam no breu. E quando você se corta, " +
      "o sangue escorre com um brilho de §lprata§r§f.",
    som: "mob.wither.ambient",
    alt: 14,
  },
  {
    titulo: "§l§fSangue de Prata",
    texto:
      "§fVocê é um caçador agora.\n\n§7Resta decidir quem vai terminar o seu treino: qual fortaleza vai chamar " +
      "de casa, que estilo de luta vai carregar, e que irmãos de armas vão dividir a mesa com você.\n\n" +
      "§6Escolha a sua escola.",
    som: "random.totem",
    alt: 30,
  },
];

const espera = (t) => new Promise((res) => system.runTimeout(() => res(undefined), t));

function cmd(p, c) {
  try {
    p.runCommand(c);
  } catch (e) {
    /* comando indisponível nesta versão */
  }
}

async function pagina(p, i) {
  const pg = PAGINAS[i];
  for (let k = 0; k < 40; k++) {
    try {
      const f = new ActionFormData().title(pg.titulo).body(pg.texto).button(i < PAGINAS.length - 1 ? "§lContinuar" : "§lEscolher a escola");
      if (i < PAGINAS.length - 1) f.button("§8Pular a história");
      const r = await f.show(p);
      if (r.canceled && r.cancelationReason === "UserBusy") {
        await espera(20);
        continue;
      }
      if (r.canceled) return "fechou";
      return r.selection === 1 ? "pular" : "ok";
    } catch (e) {
      return "fechou";
    }
  }
  return "fechou";
}

/** Câmera girando em volta do jogador, no alto, olhando para ele. */
function cena(p, i) {
  const l = p.location;
  const a = (i * 72 * Math.PI) / 180;
  const r = 22;
  const alt = PAGINAS[i].alt;
  const x = (l.x + Math.cos(a) * r).toFixed(1), z = (l.z + Math.sin(a) * r).toFixed(1), y = (l.y + alt).toFixed(1);
  const x2 = (l.x + Math.cos(a + 0.9) * r).toFixed(1), z2 = (l.z + Math.sin(a + 0.9) * r).toFixed(1);
  try {
    p.camera.fade({ fadeTime: { fadeInTime: 0.4, holdTime: 0.4, fadeOutTime: 0.8 }, fadeColor: { red: 0, green: 0, blue: 0 } });
  } catch (e) {
    /* sem fade */
  }
  cmd(p, `camera @s set minecraft:free pos ${x} ${y} ${z} facing ${l.x.toFixed(1)} ${l.y.toFixed(1)} ${l.z.toFixed(1)}`);
  system.runTimeout(() => {
    cmd(p, `camera @s set minecraft:free ease 14 linear pos ${x2} ${(+y + 4).toFixed(1)} ${z2} facing ${l.x.toFixed(1)} ${l.y.toFixed(1)} ${l.z.toFixed(1)}`);
  }, 12);
  som(p.dimension, PAGINAS[i].som, l, 0.7, 0.9);
}

/**
 * Conta a história de origem (uma vez por jogador). Fechar a janela só adia: ela volta na próxima vez.
 * @param {import("@minecraft/server").Player} p
 */
export async function contarPrologo(p) {
  if (p.getDynamicProperty("sp:prologo") === true) return;
  cmd(p, "effect @s resistance 600 255 true");
  try {
    for (let i = 0; i < PAGINAS.length; i++) {
      cena(p, i);
      await espera(16);
      const r = await pagina(p, i);
      if (r === "fechou") return;
      if (r === "pular") break;
    }
    p.setDynamicProperty("sp:prologo", true);
  } finally {
    cmd(p, "camera @s clear");
    cmd(p, "effect @s resistance 0");
  }
}
