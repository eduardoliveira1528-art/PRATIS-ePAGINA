"""Gravador mínimo do banco de dados de mundo do Minecraft Bedrock (LevelDB da Mojang).

Escreve as chaves já em ordem em tabelas .ldb (blocos comprimidos com zlib "raw",
compressor 4 do LevelDB da Mojang), mais o MANIFEST e o CURRENT. Nenhuma biblioteca
nativa é necessária. Também traz o codificador de sub-chunks (formato 9) e de Data3D.
"""
import os
import struct
import zlib

import numpy as np

try:  # rápido, se existir
    from crc32c import crc32c as _crc32c
except Exception:  # pragma: no cover - alternativa em Python puro
    _TAB = []
    for _i in range(256):
        _c = _i
        for _ in range(8):
            _c = (_c >> 1) ^ 0x82F63B78 if _c & 1 else _c >> 1
        _TAB.append(_c)

    def _crc32c(dados, crc=0):
        crc ^= 0xFFFFFFFF
        for b in dados:
            crc = _TAB[(crc ^ b) & 0xFF] ^ (crc >> 8)
        return crc ^ 0xFFFFFFFF


def crc_mascarado(dados):
    c = _crc32c(dados) & 0xFFFFFFFF
    return ((((c >> 15) | (c << 17)) & 0xFFFFFFFF) + 0xA282EAD8) & 0xFFFFFFFF


def varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


# ---------------------------------------------------------------------------
# NBT little-endian
# ---------------------------------------------------------------------------


class Byte(int):
    pass


class Int(int):
    pass


def _s(t):
    b = t.encode("utf-8")
    return struct.pack("<H", len(b)) + b


def _nbt_valor(v):
    if isinstance(v, bool):
        return 1, struct.pack("<b", int(v))
    if isinstance(v, Byte):
        return 1, struct.pack("<b", v)
    if isinstance(v, int):
        return 3, struct.pack("<i", v)
    if isinstance(v, str):
        return 8, _s(v)
    if isinstance(v, dict):
        return 10, _nbt_comp(v)
    raise TypeError(type(v))


def _nbt_comp(d):
    out = b""
    for k, v in d.items():
        t, p = _nbt_valor(v)
        out += struct.pack("<b", t) + _s(k) + p
    return out + b"\x00"


def nbt(d):
    return b"\x0a" + _s("") + _nbt_comp(d)


# ---------------------------------------------------------------------------
# Sub-chunks e Data3D
# ---------------------------------------------------------------------------

BITS_VALIDOS = (1, 2, 3, 4, 5, 6, 8, 16)


def _bits_para(n):
    for b in BITS_VALIDOS:
        if (1 << b) >= n:
            return b
    raise ValueError(n)


def empacotar(indices, n_paleta):
    """indices: 4096 inteiros na ordem XZY (y varia mais rápido). Devolve (cabeçalho, palavras)."""
    bits = _bits_para(max(n_paleta, 2))
    por_palavra = 32 // bits
    n_pal = -(-4096 // por_palavra)
    a = np.zeros(n_pal * por_palavra, dtype=np.uint64)
    a[:4096] = indices
    a = a.reshape(n_pal, por_palavra)
    desloc = (np.arange(por_palavra, dtype=np.uint64) * np.uint64(bits))
    palavras = (a << desloc).sum(axis=1).astype(np.uint32)
    return bytes([bits << 1]), palavras.astype("<u4").tobytes()


def subchunk(y_indice, blocos, paleta_nbt):
    """blocos: matriz (16,16,16) [x,z,y] de índices locais; paleta_nbt: lista de bytes NBT."""
    cab, pal = empacotar(blocos.reshape(-1), len(paleta_nbt))
    return (bytes([9, 1, y_indice & 0xFF]) + cab + pal + struct.pack("<i", len(paleta_nbt))
            + b"".join(paleta_nbt))


def data3d(altura, biomas_col, n_sub=24):
    """altura: (16,16) [x,z] altura do mapa relativa a -64; biomas_col: (16,16) [x,z] id do bioma por coluna."""
    hm = np.asarray(altura, dtype="<i2").T.reshape(-1).tobytes()  # índice z*16+x
    ids = np.unique(biomas_col)
    if len(ids) == 1:
        um = struct.pack("<B", 1 << 1) + bytes(512) + struct.pack("<ii", 1, int(ids[0]))
    else:
        mapa = {int(v): i for i, v in enumerate(ids)}
        idx = np.vectorize(mapa.get)(biomas_col).astype(np.int64)
        col = np.repeat(idx.reshape(16, 16, 1), 16, axis=2)  # x,z,y
        cab, pal = empacotar(col.reshape(-1), len(ids))
        um = cab + pal + struct.pack("<i", len(ids)) + b"".join(struct.pack("<i", int(v)) for v in ids)
    return hm + um * n_sub


def chave_chunk(cx, cz, tag, extra=b""):
    return struct.pack("<iiB", cx, cz, tag) + extra


TAG_DATA3D = 43
TAG_VERSAO = 44
TAG_SUBCHUNK = 47
TAG_FINALIZADO = 54

# ---------------------------------------------------------------------------
# Tabelas (.ldb)
# ---------------------------------------------------------------------------

COMP_ZLIB_RAW = 4


class _Bloco:
    def __init__(self, reinicio=16):
        self.buf = bytearray()
        self.reinicios = [0]
        self.cont = 0
        self.ultima = b""
        self.reinicio = reinicio

    def add(self, k, v):
        comp = 0
        if self.cont < self.reinicio:
            lim = min(len(k), len(self.ultima))
            while comp < lim and k[comp] == self.ultima[comp]:
                comp += 1
        else:
            self.reinicios.append(len(self.buf))
            self.cont = 0
        self.buf += varint(comp) + varint(len(k) - comp) + varint(len(v)) + k[comp:] + v
        self.ultima = k
        self.cont += 1

    def terminar(self):
        out = bytes(self.buf) + b"".join(struct.pack("<I", r) for r in self.reinicios)
        return out + struct.pack("<I", len(self.reinicios))

    def tamanho(self):
        return len(self.buf)


class _Tabela:
    def __init__(self, caminho, tam_bloco):
        self.f = open(caminho, "wb")
        self.pos = 0
        self.tam_bloco = tam_bloco
        self.bloco = _Bloco()
        self.indice = _Bloco(1)
        self.menor = None
        self.maior = None
        self.entradas = 0

    def _escrever_bloco(self, dados, comprimir):
        tipo = 0
        if comprimir:
            c = zlib.compressobj(9, zlib.DEFLATED, -15)
            z = c.compress(dados) + c.flush()
            if len(z) < len(dados) - len(dados) // 8:
                dados, tipo = z, COMP_ZLIB_RAW
        trailer = bytes([tipo]) + struct.pack("<I", crc_mascarado(dados + bytes([tipo])))
        pos = self.pos
        self.f.write(dados + trailer)
        self.pos += len(dados) + 5
        return varint(pos) + varint(len(dados))

    def _fechar_bloco(self):
        if not self.bloco.buf:
            return
        h = self._escrever_bloco(self.bloco.terminar(), True)
        self.indice.add(self.maior, h)
        self.bloco = _Bloco()

    def add(self, k, v):
        if self.menor is None:
            self.menor = k
        self.maior = k
        self.bloco.add(k, v)
        self.entradas += 1
        if self.bloco.tamanho() >= self.tam_bloco:
            self._fechar_bloco()

    def terminar(self):
        self._fechar_bloco()
        meta = self._escrever_bloco(_Bloco().terminar(), False)
        ind = self._escrever_bloco(self.indice.terminar(), False)
        rod = (meta + ind).ljust(40, b"\x00") + struct.pack("<Q", 0xDB4775248B80FB57)
        self.f.write(rod)
        self.pos += 48
        self.f.close()
        return self.pos


def _log_registros(dados, bloco=32768):
    """Formato de log do LevelDB (usado pelo MANIFEST)."""
    out = bytearray()
    resto = dados
    primeiro = True
    while True:
        livre = bloco - (len(out) % bloco)
        if livre < 7:
            out += b"\x00" * livre
            livre = bloco
        pedaco = resto[: livre - 7]
        resto = resto[len(pedaco):]
        fim = not resto
        tipo = 1 if primeiro and fim else 2 if primeiro else 4 if fim else 3
        out += struct.pack("<IHB", crc_mascarado(bytes([tipo]) + pedaco), len(pedaco), tipo) + pedaco
        primeiro = False
        if fim:
            return bytes(out)


class Banco:
    """Recebe as chaves em ordem crescente (bytes) e grava a pasta db/ do mundo."""

    SEQ = 1

    def __init__(self, pasta, tam_tabela=24 << 20, tam_bloco=96 << 10):
        os.makedirs(pasta, exist_ok=True)
        for a in os.listdir(pasta):
            os.remove(os.path.join(pasta, a))
        self.pasta = pasta
        self.tam_tabela = tam_tabela
        self.tam_bloco = tam_bloco
        self.num = 5
        self.tabela = None
        self.arquivos = []
        self.ultima = None
        self.bytes = 0

    def put(self, chave, valor):
        if self.ultima is not None and chave <= self.ultima:
            raise ValueError("chaves fora de ordem: %r depois de %r" % (chave, self.ultima))
        self.ultima = chave
        ik = chave + struct.pack("<Q", (self.SEQ << 8) | 1)
        if self.tabela is None:
            self.tabela = _Tabela(os.path.join(self.pasta, "%06d.ldb" % self.num), self.tam_bloco)
            self.tabela.num = self.num
            self.num += 1
        self.tabela.add(ik, valor)
        if self.tabela.pos >= self.tam_tabela:
            self._fechar()

    def _fechar(self):
        t = self.tabela
        if t is None:
            return
        tam = t.terminar()
        self.arquivos.append((t.num, tam, t.menor, t.maior))
        self.bytes += tam
        self.tabela = None

    def terminar(self):
        self._fechar()
        log = self.num
        prox = self.num + 1
        ed = bytearray()
        ed += varint(1) + varint(len(b"leveldb.BytewiseComparator")) + b"leveldb.BytewiseComparator"
        ed += varint(2) + varint(log)
        ed += varint(9) + varint(0)
        ed += varint(3) + varint(prox)
        ed += varint(4) + varint(self.SEQ)
        for num, tam, menor, maior in self.arquivos:
            ed += varint(7) + varint(6) + varint(num) + varint(tam)
            ed += varint(len(menor)) + menor + varint(len(maior)) + maior
        with open(os.path.join(self.pasta, "MANIFEST-000002"), "wb") as f:
            f.write(_log_registros(bytes(ed)))
        with open(os.path.join(self.pasta, "CURRENT"), "w") as f:
            f.write("MANIFEST-000002\n")
        open(os.path.join(self.pasta, "%06d.log" % log), "wb").close()
        return self.bytes
