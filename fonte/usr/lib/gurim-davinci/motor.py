"""Gurim DaVinci: tudo o que não é janela nem administrador. Consulta a versão, acha o pacote e fala com o ajudante."""
import glob
import json
import os
import re
import shutil
import subprocess
import threading
import urllib.request
import zipfile

import pacote as P

LISTA = "https://www.blackmagicdesign.com/api/support/us/downloads.json"
AJUDANTE = "/usr/libexec/gurim-davinci-ajudante"
DESTINO, ANTERIOR = "/opt/resolve", "/opt/.gurim-davinci-anterior"
REGISTRO, REGISTRO_ANT = "/var/lib/gurim-davinci/instalacao.json", "/var/lib/gurim-davinci/anterior.json"


class Erro(Exception):
    pass


class Cancelado(Erro):
    pass


# ---------------------------------------------------------------- versão oficial
def versao_oficial(dados=None):
    """{"gratuito": (versão, data), "studio": (versão, data)} pela lista pública da Blackmagic."""
    if dados is None:
        ped = urllib.request.Request(LISTA, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)", "Accept": "application/json"})
        with urllib.request.urlopen(ped, timeout=20) as r:
            if not r.geturl().startswith("https://"):
                raise Erro("Resposta sem segurança")
            b = r.read((24 << 20) + 1)
        if len(b) > 24 << 20:
            raise Erro("Resposta grande demais")
        dados = json.loads(b)
    melhor = {}
    for x in dados.get("downloads", []) if isinstance(dados, dict) else []:
        try:
            for l in (x.get("urls") or {}).get("Linux") or []:
                ed = {"davinci-resolve": "gratuito", "davinci-resolve-studio": "studio"}.get(l.get("product"))
                if not ed or l.get("beta") != 255:       # 255 = versão final
                    continue
                v = ".".join(str(int(l[k])) for k in ("major", "minor", "releaseNum"))
                v = re.sub(r"\.0$", "", v)
                if P.chave(v) > P.chave(melhor.get(ed, ("",))[0]):
                    melhor[ed] = (v, _data(str(x.get("date", ""))))
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
    if "gratuito" not in melhor:
        raise Erro("A lista da Blackmagic mudou de formato")
    return melhor


def _data(d):
    m = re.fullmatch(r"(\d{1,2}) (\w{3})\w* (\d{4})", d)
    meses = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return f"{int(m.group(1)):02}/{meses.index(m.group(2)) + 1:02}/{m.group(3)}" if m and m.group(2) in meses else ""


# ---------------------------------------------------------------- o que já existe no computador
def _ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def estado():
    """instalado, versao, studio, nosso (instalado por este app), pacote (se veio de um .deb), anterior, placa."""
    tem = os.path.isfile(f"{DESTINO}/bin/resolve")
    reg = _ler(REGISTRO) if tem else {}
    deb = ""
    if tem and not reg:
        r = subprocess.run(["dpkg-query", "-S", f"{DESTINO}/bin/resolve"], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})
        deb = r.stdout.split(":")[0] if r.returncode == 0 else ""
    v = str(reg.get("versao") or "") if reg else ""
    if tem and not v:
        v = _versao_no_leiame()
    return {"instalado": tem, "versao": v, "studio": bool(reg.get("studio")), "nosso": bool(reg), "pacote": deb,
            "anterior": os.path.isfile(f"{ANTERIOR}/bin/resolve"), "versao_anterior": str(_ler(REGISTRO_ANT).get("versao") or ""),
            "placa": reg.get("placa") if isinstance(reg.get("placa"), dict) else {}}


def _versao_no_leiame():
    try:
        with open(f"{DESTINO}/docs/ReadMe.html", encoding="utf-8", errors="replace") as f:
            m = re.search(r"DaVinci Resolve (?:Studio )?(\d+\.\d+(?:\.\d+)*)", f.read(200000))
        return m.group(1) if m else ""
    except OSError:
        return ""


def placa():
    """(situação, texto, detalhe): situação ok | aviso | erro. Só leitura."""
    v, nomes = set(), []
    for d in sorted(glob.glob("/sys/bus/pci/devices/*")):
        try:
            with open(d + "/class") as f, open(d + "/vendor") as g:
                if f.read().startswith("0x03"):
                    v.add(g.read().strip())
                    nomes.append(os.path.basename(d))
        except OSError:
            pass
    nome = {}
    try:
        for l in subprocess.run(["lspci", "-mm", "-D"], capture_output=True, text=True, timeout=10).stdout.splitlines():
            c = re.findall(r'"([^"]*)"', l)
            if l.split(" ")[0] in nomes and len(c) >= 3:
                m = re.search(r"\[(.+?)\]", c[2])
                nome["0x10de" if "NVIDIA" in c[1] else "0x1002" if "AMD" in c[1] else "0x8086"] = m.group(1) if m else c[2]
    except (OSError, subprocess.SubprocessError):
        pass
    if "0x10de" in v:
        n = nome.get("0x10de", "Placa NVIDIA")
        if not os.path.exists("/proc/driver/nvidia/version"):
            if "0x1002" not in v:
                return "erro", n, "Falta o driver da NVIDIA. Instale na aba Drivers do Gurim Update."
        elif os.path.exists("/usr/lib/x86_64-linux-gnu/libcuda.so.1"):
            return "ok", n, "CUDA pronta para acelerar o DaVinci."
        else:
            return "aviso", n, "O driver está sem o CUDA. O app instala junto com o DaVinci."
    if "0x1002" in v:
        n = nome.get("0x1002", "Placa AMD")
        p = estado()["placa"]
        if p.get("placa") == "amd" and p.get("ok"):
            return "ok", n, str(p.get("texto", ""))
        if p.get("placa") == "amd":
            return "erro", n, str(p.get("texto", ""))
        return "aviso", n, "O app instala e testa a aceleração da AMD junto com o DaVinci."
    return "erro", nome.get("0x8086", "Nenhuma placa compatível"), "O DaVinci Resolve precisa de uma placa NVIDIA ou AMD."


def som():
    base = os.environ.get("XDG_RUNTIME_DIR", "")
    return bool(base) and os.path.exists(os.path.join(base, "pipewire-0"))


def livre(pasta="/opt"):
    try:
        return shutil.disk_usage(pasta if os.path.isdir(pasta) else "/").free
    except OSError:
        return 0


# ---------------------------------------------------------------- achar e preparar o pacote
def procurar(pastas):
    """O pacote mais novo já baixado, terminado, nas pastas dadas."""
    achados = []
    for p in pastas:
        try:
            for e in os.scandir(p):
                m = P.NOME.search(e.name)
                if m and e.name.lower().endswith((".zip", ".run")) and e.is_file():
                    if not any(os.path.exists(e.path + x) for x in (".part", ".crdownload")):
                        achados.append((P.chave(m.group(2) + (m.group(3) or "").lower()), e.stat().st_mtime, e.path))
        except OSError:
            continue
    return max(achados)[2] if achados else None


def pasta_temporaria():
    p = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "gurim-davinci")
    os.makedirs(p, mode=0o700, exist_ok=True)
    return p


def limpar_temporarios():
    shutil.rmtree(pasta_temporaria(), ignore_errors=True)


def _em_fuse(caminho):
    """Pastas de rede ou celular montadas pelo usuário: o administrador não consegue ler de lá."""
    melhor, tipo = "", ""
    try:
        with open("/proc/self/mounts", encoding="utf-8") as f:
            for l in f:
                c = l.split()
                m = c[1].encode().decode("unicode_escape").encode("latin-1", "replace").decode("utf-8", "replace")
                if (caminho + "/").startswith(m.rstrip("/") + "/") and len(m) >= len(melhor):
                    melhor, tipo = m, c[2]
    except OSError:
        pass
    return tipo.startswith("fuse.")


def preparar(pac, ao_andar=lambda f: None, parar=lambda: False):
    """Devolve o caminho do .run. Se veio num .zip, extrai para a pasta temporária, conferindo o CRC."""
    if pac.tipo == "run" and not _em_fuse(os.path.realpath(pac.caminho)):
        return os.path.realpath(pac.caminho)
    limpar_temporarios()
    pasta = pasta_temporaria()
    if livre(pasta) < pac.tamanho + (1 << 30):
        raise Erro(f"Falta espaço para abrir o pacote: são {(pac.tamanho + (1 << 30)) / 1e9:.0f} GB livres na sua pasta pessoal.")
    saida = os.path.join(pasta, os.path.basename(pac.membro or pac.caminho))
    try:
        with (zipfile.ZipFile(pac.caminho) if pac.tipo == "zip" else open(os.devnull, "rb")) as z:
            with (z.open(pac.membro) if pac.tipo == "zip" else open(pac.caminho, "rb")) as e, open(saida, "xb") as s:
                feito = 0
                while b := e.read(4 << 20):
                    if parar():
                        raise Cancelado("Instalação cancelada. Nada mudou no seu computador.")
                    s.write(b)
                    feito += len(b)
                    if feito > pac.tamanho:
                        raise Erro("O pacote está com defeito. Baixe de novo.")
                    ao_andar(feito / pac.tamanho)
        if feito != pac.tamanho:
            raise Erro("O pacote está incompleto. Baixe de novo.")
    except (zipfile.BadZipFile, EOFError, OSError) as x:
        limpar_temporarios()
        raise Erro("O pacote está com defeito. Baixe de novo." if not isinstance(x, OSError) else f"Não consegui abrir o pacote ({x.strerror}).")
    except Erro:
        limpar_temporarios()
        raise
    return saida


def licenca(run, inicio):
    """O texto da licença que vem dentro do próprio pacote, sem executar nada dele."""
    try:
        r = subprocess.run(["unsquashfs", "-cat", "-o", str(inicio), run, "docs/License.html"], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        r = None
    if not r or r.returncode or len(r.stdout) < 1000:
        raise Erro("Não achei a licença dentro do pacote. Baixe de novo no site oficial.")
    return texto_html(r.stdout.decode("utf-8", "replace"))


def texto_html(h):
    import html.parser

    class T(html.parser.HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.t, self.fora = [], 0

        def handle_starttag(self, n, _a):
            self.fora += n in ("style", "script", "title")
            if n in ("p", "br", "h1", "h2", "h3", "h4", "li", "tr", "div"):
                self.t.append("\n\n" if n in ("p", "h1", "h2", "h3", "h4") else "\n")

        def handle_endtag(self, n):
            self.fora -= n in ("style", "script", "title") and self.fora > 0

        def handle_data(self, d):
            if not self.fora:
                self.t.append(re.sub(r"\s+", " ", d))
    p = T()
    p.feed(h)
    return re.sub(r"\n{3,}", "\n\n", re.sub(r" *\n *", "\n", "".join(p.t))).strip()


# ---------------------------------------------------------------- ajudante
class Pedido:
    """Roda o ajudante numa thread. ao_andar(porcento, texto) e ao_fim(erro ou "", avisos) são chamados fora da interface."""
    def __init__(self, args, ao_andar, ao_fim, comando=None):
        self.args, self.ao_andar, self.ao_fim = args, ao_andar, ao_fim
        self.comando = comando or ["pkexec", "--disable-internal-agent", AJUDANTE]
        self.proc, self.registro, self._parar = None, "", False
        self._trava = threading.Lock()

    def iniciar(self):
        threading.Thread(target=self._rodar, daemon=True).start()

    def parar(self):
        with self._trava:
            self._parar = True
            if self.proc and self.proc.stdin and not self.proc.stdin.closed:
                try:
                    self.proc.stdin.close()       # o ajudante entende como pedido para desfazer e parar
                except OSError:
                    pass

    def _rodar(self):
        erro, avisos, log = "", [], []
        try:
            with self._trava:
                if self._parar:
                    raise Cancelado("Instalação cancelada. Nada mudou no seu computador.")
                self.proc = subprocess.Popen([*self.comando, *self.args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            def ler_erros():
                for l in self.proc.stderr:
                    log.append(l.decode("utf-8", "replace"))
                    del log[:-200]
            t = threading.Thread(target=ler_erros, daemon=True)
            t.start()
            for l in self.proc.stdout:
                l = l.decode("utf-8", "replace").rstrip("\n")
                if l.startswith("gurim-progresso:"):
                    _, n, x = l.split(":", 2)
                    self.ao_andar(int(n), x)
                elif l.startswith("gurim-aviso:"):
                    avisos.append(l.split(":", 1)[1])
                elif l.startswith("gurim-erro:"):
                    erro = l.split(":", 1)[1]
            r = self.proc.wait()
            t.join(2)
            if r and not erro:
                erro = "A senha não foi confirmada. Nada mudou no seu computador." if r in (126, 127) else "O ajudante parou sem terminar."
        except Erro as x:
            erro = str(x)
        except (OSError, ValueError) as x:
            erro = f"Não consegui chamar o ajudante ({type(x).__name__})."
        self.registro = "".join(log)[-8000:]
        self.ao_fim(erro, avisos)


def abrir_resolve():
    from gi.repository import Gio
    a = Gio.DesktopAppInfo.new("com.blackmagicdesign.resolve.desktop")
    if a is None:
        raise Erro("O atalho do DaVinci Resolve não foi encontrado. Use Conferir e corrigir, na aba Manutenção.")
    a.launch([], None)
