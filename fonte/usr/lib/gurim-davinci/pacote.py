"""Leitura do pacote do DaVinci Resolve, sem executar nada dele. Usado pela janela e pelo ajudante de administrador."""
import os
import re
import struct
import zipfile

NOME = re.compile(r"DaVinci_Resolve_(Studio_)?(\d{1,3}\.\d{1,3}(?:\.\d{1,3}){0,2})(b\d{1,3})?_Linux", re.I)
SITE = "https://www.blackmagicdesign.com/support/family/davinci-resolve-and-fusion"


class ErroDePacote(Exception):
    pass


class Pacote:
    """tipo: run | zip. inicio: onde começa o conteúdo. tamanho: do .run, já fora do .zip."""
    def __init__(self, caminho, tipo, versao, studio, inicio, tamanho, membro=""):
        self.caminho, self.tipo, self.versao, self.studio = caminho, tipo, versao, studio
        self.inicio, self.tamanho, self.membro = inicio, tamanho, membro

    @property
    def nome(self):
        return "DaVinci Resolve " + ("Studio " if self.studio else "") + (self.versao or "")


def ler_run(f, tamanho):
    """Confere o cabeçalho de um .run (programa Linux de 64 bits com um SquashFS no fim). Devolve onde o SquashFS começa."""
    h = f.read(64)
    if h[:2] == b"MZ":
        raise ErroDePacote("Este é o instalador do Windows. No site, escolha a versão para Linux.")
    if len(h) < 64 or h[:4] != b"\x7fELF" or h[4] != 2 or h[5] != 1 or struct.unpack_from("<H", h, 18)[0] != 62:
        raise ErroDePacote("Este arquivo não é o instalador do DaVinci Resolve para Linux.")
    inicio = struct.unpack_from("<Q", h, 40)[0] + struct.unpack_from("<H", h, 58)[0] * struct.unpack_from("<H", h, 60)[0]
    if not 64 <= inicio <= 64 << 20:
        raise ErroDePacote("Este arquivo não é o instalador do DaVinci Resolve para Linux.")
    falta = inicio - 64
    while falta:
        b = f.read(min(falta, 1 << 20))
        if not b:
            raise ErroDePacote("O arquivo está incompleto. Baixe de novo.")
        falta -= len(b)
    s = f.read(96)
    if s[:4] != b"hsqs":
        raise ErroDePacote("Este arquivo não é o instalador do DaVinci Resolve para Linux.")
    if len(s) < 96 or inicio + struct.unpack_from("<Q", s, 40)[0] > tamanho:
        raise ErroDePacote("O arquivo está incompleto. Baixe de novo.")
    return inicio


def _do_nome(nome):
    m = NOME.search(nome)
    return (m.group(2) + (m.group(3) or "").lower(), bool(m.group(1))) if m else ("", "studio" in nome.lower())


def ler(caminho):
    nome = os.path.basename(caminho)
    if re.search(r"_(Windows|Mac)", nome, re.I) or nome.lower().endswith((".exe", ".dmg", ".msi", ".pkg")):
        raise ErroDePacote("Este pacote é de outro sistema. No site, escolha a versão para Linux.")
    try:
        with open(caminho, "rb") as f:
            tam = os.fstat(f.fileno()).st_size
            if f.read(4) != b"PK\x03\x04":
                f.seek(0)
                inicio = ler_run(f, tam)
                versao, studio = _do_nome(nome)
                return Pacote(caminho, "run", versao, studio, inicio, tam)
        with zipfile.ZipFile(caminho) as z:
            runs = [i for i in z.infolist() if i.filename.lower().endswith(".run") and NOME.search(i.filename)]
            if not runs:
                de_fora = any(i.filename.lower().endswith((".exe", ".msi", ".dmg", ".pkg")) for i in z.infolist())
                raise ErroDePacote("Este pacote é de outro sistema. No site, escolha a versão para Linux." if de_fora else
                                   "Este .zip não tem o instalador do DaVinci Resolve para Linux.")
            i = runs[0]
            if len(runs) > 1 or i.flag_bits & 1:
                raise ErroDePacote("Este .zip não é o original do site da Blackmagic.")
            with z.open(i) as f:
                inicio = ler_run(f, i.file_size)
            versao, studio = _do_nome(os.path.basename(i.filename))
            return Pacote(caminho, "zip", versao, studio, inicio, i.file_size, i.filename)
    except (zipfile.BadZipFile, NotImplementedError, EOFError):
        raise ErroDePacote("O arquivo está incompleto ou com defeito. Baixe de novo.")
    except OSError as e:
        raise ErroDePacote(f"Não consegui abrir o arquivo ({e.strerror or type(e).__name__}).")


def chave(versao):
    """Para comparar versões: 21.2 < 21.2.1; 21.0b3 < 21.0."""
    m = re.fullmatch(r"(\d+(?:\.\d+)*)(?:b(\d+))?", versao or "")
    if not m:
        return ()
    n = [int(x) for x in m.group(1).split(".")]
    return tuple((n + [0, 0, 0, 0])[:4]) + (int(m.group(2)) if m.group(2) else 10 ** 6,)
