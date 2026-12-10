#!/usr/bin/env python3
"""Cria um mundo de teste (.mcworld) com o addon já embutido e ativado.

O mundo só traz o level.dat e os pacotes: o terreno é gerado pelo jogo ao abrir.
Uso: python3 ferramentas/mundo.py   (rode depois de ferramentas/gerar.py)
"""
import io
import json
import os
import struct
import time
import zipfile

from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
BP = os.path.join(RAIZ, "SangueDePrata_BP")
RP = os.path.join(RAIZ, "SangueDePrata_RP")
SAIDA = os.path.join(RAIZ, "dist", "SangueDePrata_MundoDeTeste.mcworld")

NOME_MUNDO = "Sangue de Prata - Teste"
SEMENTE = 1528202612
VERSAO_JOGO = [1, 21, 100, 0, 0]
VERSAO_REDE = 827  # protocolo da 1.21.100; versões mais novas atualizam o mundo ao abrir

# ---------------------------------------------------------------------------
# NBT little-endian (formato do Bedrock)
# ---------------------------------------------------------------------------


class Byte(int):
    pass


class Int(int):
    pass


class Long(int):
    pass


class Float(float):
    pass


class ListaInt(list):
    pass


def _str(s):
    b = s.encode("utf-8")
    return struct.pack("<H", len(b)) + b


def _payload(v):
    if isinstance(v, Byte):
        return 1, struct.pack("<b", v)
    if isinstance(v, Int):
        return 3, struct.pack("<i", v)
    if isinstance(v, Long):
        return 4, struct.pack("<q", v)
    if isinstance(v, Float):
        return 5, struct.pack("<f", v)
    if isinstance(v, str):
        return 8, _str(v)
    if isinstance(v, ListaInt):
        return 9, struct.pack("<bi", 3, len(v)) + b"".join(struct.pack("<i", x) for x in v)
    if isinstance(v, dict):
        return 10, _compound(v)
    raise TypeError(type(v))


def _compound(d):
    out = b""
    for k, v in d.items():
        tipo, dados = _payload(v)
        out += struct.pack("<b", tipo) + _str(k) + dados
    return out + b"\x00"


def nbt_raiz(d):
    return struct.pack("<b", 10) + _str("") + _compound(d)


def level_dat(nome=None, gerador=1, camadas=None, extras=None):
    """level.dat do mundo. O mundo de Ermeria usa o gerador plano (2) com camadas de mar."""
    agora = int(time.time())
    B, I, L, F = Byte, Int, Long, Float
    d = {
        "BiomeOverride": "",
        "CenterMapsToOrigin": B(0),
        "ConfirmedPlatformLockedContent": B(0),
        "Difficulty": I(2),
        "FlatWorldLayers": camadas or ('{"biome_id":1,"block_layers":[{"block_name":"minecraft:bedrock","count":1},'
                                       '{"block_name":"minecraft:dirt","count":2},{"block_name":"minecraft:grass_block","count":1}],'
                                       '"encoding_version":6,"structure_options":null,"world_version":"version.post_1_18"}'),
        "ForceGameType": B(0),
        "GameType": I(0),
        "Generator": I(gerador),
        "InventoryVersion": "1.21.100",
        "LANBroadcast": B(1),
        "LANBroadcastIntent": B(1),
        "LastPlayed": L(agora),
        "LevelName": nome or NOME_MUNDO,
        "LimitedWorldOriginX": I(0),
        "LimitedWorldOriginY": I(32767),
        "LimitedWorldOriginZ": I(0),
        "MinimumCompatibleClientVersion": ListaInt(VERSAO_JOGO),
        "MultiplayerGame": B(1),
        "MultiplayerGameIntent": B(1),
        "NetherScale": I(8),
        "NetworkVersion": I(VERSAO_REDE),
        "Platform": I(2),
        "PlatformBroadcastIntent": I(3),
        "RandomSeed": L(SEMENTE),
        "SpawnV1Villagers": B(0),
        "SpawnX": I(0),
        "SpawnY": I(32767),
        "SpawnZ": I(0),
        "StorageVersion": I(10),
        "Time": L(0),
        "WorldVersion": I(1),
        "XBLBroadcastIntent": I(3),
        "baseGameVersion": "*",
        "bonusChestEnabled": B(0),
        "bonusChestSpawned": B(0),
        "commandblockoutput": B(1),
        "commandblocksenabled": B(1),
        "commandsEnabled": B(1),
        "currentTick": L(0),
        "daylightCycle": I(0),
        "dodaylightcycle": B(1),
        "doentitydrops": B(1),
        "dofiretick": B(1),
        "doimmediaterespawn": B(0),
        "doinsomnia": B(1),
        "dolimitedcrafting": B(0),
        "domobloot": B(1),
        "domobspawning": B(1),
        "dotiledrops": B(1),
        "doweathercycle": B(1),
        "drowningdamage": B(1),
        "eduOffer": I(0),
        "educationFeaturesEnabled": B(0),
        "experiments": {"experiments_ever_used": B(0), "saved_with_toggled_experiments": B(0)},
        "falldamage": B(1),
        "firedamage": B(1),
        "freezedamage": B(1),
        "functioncommandlimit": I(10000),
        "hasBeenLoadedInCreative": B(0),
        "hasLockedBehaviorPack": B(0),
        "hasLockedResourcePack": B(0),
        "immutableWorld": B(0),
        "isCreatedInEditor": B(0),
        "isExportedFromEditor": B(0),
        "isFromLockedTemplate": B(0),
        "isFromWorldTemplate": B(0),
        "isRandomSeedAllowed": B(0),
        "isSingleUseWorld": B(0),
        "isWorldTemplateOptionLocked": B(0),
        "keepinventory": B(1),
        "lastOpenedWithVersion": ListaInt(VERSAO_JOGO),
        "lightningLevel": F(0.0),
        "lightningTime": I(100000),
        "limitedWorldDepth": I(16),
        "limitedWorldWidth": I(16),
        "maxcommandchainlength": I(65535),
        "mobgriefing": B(1),
        "naturalregeneration": B(1),
        "permissionsLevel": I(0),
        "playerPermissionsLevel": I(1),
        "playerssleepingpercentage": I(100),
        "projectilescanbreakblocks": B(1),
        "pvp": B(1),
        "rainLevel": F(0.0),
        "rainTime": I(100000),
        "randomtickspeed": I(1),
        "recipesunlock": B(1),
        "requiresCopiedPackRemovalCheck": B(0),
        "respawnblocksexplode": B(1),
        "sendcommandfeedback": B(1),
        "serverChunkTickRange": I(4),
        "showbordereffect": B(1),
        "showcoordinates": B(1),
        "showdeathmessages": B(1),
        "showrecipemessages": B(1),
        "showtags": B(1),
        "spawnMobs": B(1),
        "spawnradius": I(5),
        "startWithMapEnabled": B(0),
        "texturePacksRequired": B(0),
        "tntexplodes": B(1),
        "useMsaGamertagsOnly": B(0),
        "worldStartCount": L(0),
        "world_policies": {},
    }
    d.update(extras or {})
    corpo = nbt_raiz(d)
    return struct.pack("<ii", 10, len(corpo)) + corpo


# ---------------------------------------------------------------------------
# Montagem
# ---------------------------------------------------------------------------


def manifesto(pasta):
    h = json.load(open(os.path.join(pasta, "manifest.json"), encoding="utf-8"))["header"]
    return {"pack_id": h["uuid"], "version": h["version"]}


def icone():
    """Ícone do mundo: alguns monstros do bestiário sobre fundo escuro."""
    tela = Image.new("RGB", (800, 450), (20, 22, 28))
    prev = os.path.join(RAIZ, "previews")
    for i, m in enumerate(["lobisomem", "vampiro_ancestral", "dragao_anciao"]):
        im = Image.open(os.path.join(prev, m + ".png")).convert("RGBA")
        im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        tela.paste(im, (40 + i * 250, 450 - im.height - 20), im)
    b = io.BytesIO()
    tela.save(b, "JPEG", quality=88)
    return b.getvalue()


def main():
    with zipfile.ZipFile(SAIDA, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("level.dat", level_dat())
        z.writestr("levelname.txt", NOME_MUNDO)
        z.writestr("world_icon.jpeg", icone())
        z.writestr("world_behavior_packs.json", json.dumps([manifesto(BP)], indent=2))
        z.writestr("world_resource_packs.json", json.dumps([manifesto(RP)], indent=2))
        for pasta, destino in ((BP, "behavior_packs/SangueDePrata_BP"), (RP, "resource_packs/SangueDePrata_RP")):
            for base, _, arquivos in os.walk(pasta):
                for a in sorted(arquivos):
                    cam = os.path.join(base, a)
                    z.write(cam, os.path.join(destino, os.path.relpath(cam, pasta)))
    print("Mundo:", SAIDA)


if __name__ == "__main__":
    main()
