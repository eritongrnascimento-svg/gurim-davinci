"""Testes do que não precisa de administrador. Uso: python3 -B testes/testar_motor.py"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import threading
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(AQUI, "../fonte/usr/lib/gurim-davinci"), AQUI]
import fabricar as F  # noqa: E402
import motor as M  # noqa: E402
import pacote as P  # noqa: E402

falhas = []


def ok(c, t):
    print(("ok    " if c else "FALHA ") + t)
    if not c:
        falhas.append(t)


def erro(f, *a, tipo=(P.ErroDePacote, M.Erro)):
    try:
        f(*a)
    except tipo as e:
        return str(e)
    return ""


T = tempfile.TemporaryDirectory()
T_ = T.name
os.environ["XDG_CACHE_HOME"] = T_ + "/cache"
zipe = F.fabricar(T_, "3.1", zipado=True)
run = zipe[:-4] + ".run"
p, z = P.ler(run), P.ler(zipe)
ok((p.tipo, p.versao, p.studio, p.inicio) == ("run", "3.1", False, 4096), "lê o .run")
ok((z.tipo, z.versao, z.tamanho) == ("zip", "3.1", p.tamanho), "lê o .run dentro do .zip")
ok(P._do_nome("DaVinci_Resolve_Studio_21.0b3_Linux.run") == ("21.0b3", True), "reconhece Studio e versão beta")
ok(P.chave("21.2") < P.chave("21.2.1") < P.chave("21.10") and P.chave("21.0b3") < P.chave("21.0"), "ordem das versões")
b = open(run, "rb").read()


def arq(n, d):
    open(f"{T_}/{n}", "wb").write(d)
    return f"{T_}/{n}"


ok("incompleto" in erro(P.ler, arq("DaVinci_Resolve_1.0_Linux.run", b[:len(b) // 2])), "recusa .run cortado")
ok("incompleto" in erro(P.ler, arq("a.run", b[:4100])), "recusa .run cortado no começo")
ok("incompleto" in erro(P.ler, arq("a.zip", open(zipe, "rb").read()[:-3000])), "recusa .zip cortado")
ok("Windows" in erro(P.ler, arq("x.run", b"MZ" + b"\0" * 200)), "recusa programa do Windows com outro nome")
ok("outro sistema" in erro(P.ler, arq("DaVinci_Resolve_21_Windows.zip", b"PK\x03\x04")), "recusa o pacote do Windows pelo nome")
ok(erro(P.ler, arq("vazio.run", b"")) and erro(P.ler, "/nao/existe"), "vazio e inexistente têm mensagem")
ok(erro(P.ler, T_), "pasta tem mensagem")
with zipfile.ZipFile(T_ + "/outro.zip", "w") as x:
    x.writestr("leia.txt", "nada")
ok("não tem o instalador" in erro(P.ler, T_ + "/outro.zip"), "recusa .zip de outra coisa")
an = []
s = M.preparar(z, an.append)
ok(open(s, "rb").read() == b and an[-1] == 1, "extrai o .run do .zip, igual ao original")
ok("Contrato de teste." in M.licenca(s, z.inicio) and "p{}" not in M.licenca(s, z.inicio), "mostra a licença do pacote")
ok(not os.path.exists("/tmp/EXECUTOU-O-PACOTE"), "nada do pacote foi executado")
ok(M.preparar(p) == os.path.realpath(run), "o .run é usado no lugar, sem cópia")
ruim = bytearray(open(zipe, "rb").read())
ruim[len(ruim) // 2] ^= 255
r = P.ler(arq("DaVinci_Resolve_3.1_Linux.zip", bytes(ruim)))
ok("defeito" in erro(M.preparar, r) and not os.path.exists(M.pasta_temporaria() + "/" + os.path.basename(run)), "zip corrompido é recusado e não deixa sobra")
F.fabricar(T_, "3.1", zipado=True)
ok("cancelada" in erro(M.preparar, z, lambda f: None, lambda: True), "parar durante a abertura")
d = T_ + "/baixados"
os.mkdir(d)
for n in ("DaVinci_Resolve_21.1_Linux.zip", "DaVinci_Resolve_21.2.1_Linux.zip", "DaVinci_Resolve_21.3_Linux.zip", "DaVinci_Resolve_21.3_Linux.zip.part", "DaVinci_Resolve_22_Windows.zip"):
    open(f"{d}/{n}", "w").close()
ok(M.procurar([d, "/nao/existe"]).endswith("21.2.1_Linux.zip"), "acha o mais novo já terminado em Downloads")


def item(v, prod="davinci-resolve", beta=255):
    a, b_, c = v
    return {"date": "15 Dec 2026", "urls": {"Linux": [{"product": prod, "major": a, "minor": b_, "releaseNum": c, "beta": beta}]}}


o = M.versao_oficial({"downloads": [item((21, 1, 0)), item((21, 2, 2)), item((22, 0, 0), beta=1), item((21, 2, 2), "davinci-resolve-studio"), {"urls": None}, "lixo", {}]})
ok(o == {"gratuito": ("21.2.2", "15/12/2026"), "studio": ("21.2.2", "15/12/2026")}, "versão oficial, sem contar a beta")
ok("formato" in erro(M.versao_oficial, {"downloads": []}) and erro(M.versao_oficial, []), "lista oficial mudada tem mensagem")

# ajudante: funções puras e conversa com a janela
os.environ["PKEXEC_UID"] = ""
antes = dict(os.environ)
c = importlib.machinery.SourceFileLoader("ajudante", os.path.join(AQUI, "../fonte/usr/libexec/gurim-davinci-ajudante"))
sys.path.insert(0, os.path.join(AQUI, "../fonte/usr/lib/gurim-davinci"))
A = importlib.util.module_from_spec(importlib.util.spec_from_loader("ajudante", c))
c.exec_module(A)
os.environ.update(antes)
clin = ("[AMD/0] CL_DEVICE_TYPE   CL_DEVICE_TYPE_GPU\n[AMD/0] CL_DEVICE_VENDOR  Advanced Micro Devices, Inc.\n[AMD/0] CL_DEVICE_IMAGE_SUPPORT  CL_TRUE\n")
ok(A.serve_amd(clin) and not A.serve_amd(clin.replace("CL_TRUE", "CL_FALSE")) and not A.serve_amd(clin.replace("GPU", "CPU")) and not A.serve_amd(""),
   "reconhece a placa AMD que serve e recusa a que não serve")
pci = T_ + "/pci"
for i, (cl, v) in enumerate((("0x030000", "0x1002"), ("0x030200", "0x10de"), ("0x020000", "0x8086"))):
    os.makedirs(f"{pci}/{i}")
    open(f"{pci}/{i}/class", "w").write(cl + "\n")
    open(f"{pci}/{i}/vendor", "w").write(v + "\n")
ok(A.placas(pci) == {"amd", "nvidia"}, "acha as placas de vídeo e ignora a rede")
base = "[Desktop Entry]\nName=x\nExec=RESOLVE_INSTALL_LOCATION/bin/resolve %u\nIcon=RESOLVE_INSTALL_LOCATION/graphics/DV_Resolve.png\nMimeType=a\n"
at = A.atalho(base, "DaVinci Resolve", {"placa": "amd", "ambiente": {"OCL_ICD_VENDORS": "/etc/OpenCL/vendors/amd.icd"}}, True)
ok("Exec=env OCL_ICD_VENDORS=/etc/OpenCL/vendors/amd.icd /opt/resolve/bin/resolve %u" in at and "PrefersNonDefaultGPU=true" in at, "atalho da AMD leva o OpenCL testado")
ok("Exec=/opt/resolve/bin/resolve %u" in A.atalho(base, "DaVinci Resolve", {"placa": "nvidia", "ambiente": {}}, True), "atalho da NVIDIA é direto")


def pedir(roteiro, parar=False):
    fim, ev, an = [], threading.Event(), []
    q = M.Pedido([], lambda n, t: an.append((n, t)), lambda e, a: (fim.append((e, a)), ev.set()), ["sh", "-c", roteiro])
    q.iniciar()
    if parar:
        while not an:
            pass
        q.parar()
    ev.wait(10)
    return fim[0], an, q.registro


(e, a), an, reg = pedir("echo gurim-progresso:50:a:b; echo gurim-aviso:cuidado; echo log >&2")
ok(not e and a == ["cuidado"] and an == [(50, "a:b")] and reg == "log\n", "entende progresso, aviso e registro")
ok(pedir("echo gurim-erro:deu ruim; exit 1")[0][0] == "deu ruim", "entende o erro")
ok("senha" in pedir("exit 126")[0][0] and "parou" in pedir("exit 9")[0][0], "senha recusada e queda têm mensagem")
ok(pedir("echo gurim-progresso:1:x; cat >/dev/null; echo gurim-erro:parei; exit 1", True)[0][0] == "parei", "parar chega ao ajudante")
print("falhas =", len(falhas))
sys.exit(bool(falhas))
