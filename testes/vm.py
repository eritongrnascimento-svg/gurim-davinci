"""Prova o ajudante de administrador. MEXE NO SISTEMA: rodar só numa VM descartável, como root.
Uso: vm.py USUARIO"""
import glob
import json
import os
import pwd
import stat
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import fabricar as F  # noqa: E402

U = pwd.getpwnam(sys.argv[1])
AJ, OPT, ANT = "/usr/libexec/gurim-davinci-ajudante", "/opt/resolve", "/opt/.gurim-davinci-anterior"
P = U.pw_dir + "/pacotes"
falhas = []


def ok(c, t, d=""):
    print(("ok    " if c else "FALHA ") + t + (f"  [{d}]" if d and not c else ""), flush=True)
    if not c:
        falhas.append(t)


def aj(*a, parar_em=None, uid=None):
    p = subprocess.Popen([AJ, *a], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         env={**os.environ, "PKEXEC_UID": str(U.pw_uid if uid is None else uid)})
    s = ""
    for l in p.stdout:
        s += l
        if parar_em and parar_em in l:
            p.stdin.close()
            parar_em = None
    e = p.stderr.read()
    return p.wait(), s, e


def ler(c):
    with open(c) as f:
        return f.read()


def como(cmd):
    return subprocess.run(["runuser", "-u", U.pw_name, "--", "sh", "-c", cmd], capture_output=True, text=True)


def limpo():
    return not os.path.exists("/opt/.gurim-davinci-novo") and not glob.glob("/usr/share/applications/*.gurim-novo")


os.makedirs(P, exist_ok=True)
r1, r2 = F.fabricar(P, "1.0"), F.fabricar(P, "2.0")
subprocess.run(["chown", "-R", f"{U.pw_uid}:{U.pw_gid}", P])
manual0 = set(subprocess.run(["apt-mark", "showmanual"], capture_output=True, text=True).stdout.split())

print("== recusas")
for n, d in enumerate(("absoluto", "fora", "especial", "incompleto")):
    r = aj("instalar", F.fabricar(P, f"9.{n}", d))
    ok(r[0] == 1 and "gurim-erro:" in r[1] and not os.path.exists(OPT) and limpo(), f"pacote com defeito ({d}) é recusado sem deixar sobra", r[1])
seg = "/root/DaVinci_Resolve_1.0_Linux.run"
with open(r1, "rb") as a, open(seg, "wb") as b:
    b.write(a.read())
os.chmod(seg, 0o600)
ok("Não consegui abrir" in aj("instalar", seg)[1], "não lê arquivo que o usuário não pode ler")
ok("Não consegui abrir" in aj("instalar", "/nao/existe.run")[1] and "não é um arquivo" in aj("instalar", "/dev/null")[1], "inexistente e dispositivo")
ok(aj()[0] == 2 and aj("apagar", "/etc")[0] == 2 and aj("instalar", r1, "x")[0] == 2, "pedido desconhecido é recusado")
ok("como administrador" in aj("instalar", r1, uid=0)[1], "recusa quando não há um usuário")
ok("não está instalado" in aj("remover")[1] and "não está instalado" in aj("placa")[1] and "Não há" in aj("voltar")[1], "pedidos sem o DaVinci")
for em in ("Conferindo o pacote", "Copiando"):
    r = aj("instalar", r1, parar_em=em)
    ok(r[0] == 1 and "cancelada" in r[1] and not os.path.exists(OPT) and limpo(), f"parar em '{em}' desfaz tudo", r[1])

print("== instalar")
for n, t in (("75-davincipanel.rules", 'KERNEL=="hidraw*", SUBSYSTEM=="hidraw", MODE="0777"\n'), ("75-sdx.rules", 'ATTRS{idVendor}=="096e", MODE="0777"\n')):
    with open("/usr/lib/udev/rules.d/" + n, "w") as f:
        f.write(t)
r = aj("instalar", r1)
print(r[1])
ok(r[0] == 0, "instala", r[1] + r[2][-1500:])
ok(not os.path.exists("/tmp/EXECUTOU-O-PACOTE"), "nada do pacote foi executado")
grav, donos, setuid = [], set(), []
for a, ds, fs in os.walk(OPT):
    for x in [a] + [os.path.join(a, f) for f in fs]:
        s = os.lstat(x)
        if stat.S_ISLNK(s.st_mode):
            continue
        if s.st_mode & 0o022:
            grav.append(x)
        if s.st_mode & 0o6000:
            setuid.append(x)
        if s.st_uid:
            donos.add(os.path.relpath(x, OPT).split("/")[0])
ok(not grav and not setuid, "nada gravável por todos nem com permissão especial", str(grav[:3] + setuid))
ok("bin" not in donos and "libs" not in donos and "LUT" in donos, "programa é do administrador; pastas de trabalho são da pessoa", str(donos))
ok(como(f"touch {OPT}/bin/x").returncode and como(f"echo x >> {OPT}/bin/resolve").returncode, "o usuário não altera o programa")
ok(not como(f"touch {OPT}/LUT/a {OPT}/.license/b {OPT}/logs/c {OPT}/GPUCache/d && rm {OPT}/LUT/a {OPT}/.license/b").returncode, "mas grava onde o DaVinci precisa")
ok(not como("touch '/var/BlackmagicDesign/DaVinci Resolve/t'").returncode, "pasta comum aceita escrita")
ok(not [n for n in ("75-davincipanel", "75-sdx") if os.path.exists(f"/usr/lib/udev/rules.d/{n}.rules")], "regras que abriam teclado e mouse a todos saíram")
regra = ler("/etc/udev/rules.d/70-gurim-davinci.rules")
ok("0777" not in regra and "uaccess" in regra and not subprocess.run(["udevadm", "verify", "/etc/udev/rules.d/70-gurim-davinci.rules"]).returncode, "regra nova é restrita e válida")
at = glob.glob("/usr/share/applications/com.blackmagicdesign.*")
ok(len(at) == 5 and not subprocess.run(["desktop-file-validate", *at]).returncode and "RESOLVE_INSTALL" not in "".join(map(ler, at)), "cinco atalhos válidos")
ok(os.path.exists("/usr/lib64/libDaVinciPanelAPI.so") and not os.path.exists("/etc/fora"), "bibliotecas dos painéis, sem sair da pasta")
reg = json.loads(ler("/var/lib/gurim-davinci/instalacao.json"))
ok(reg["versao"] == "1.0" and len(reg["sha256"]) == 64, "registro com versão e SHA-256")
ok(como("cat /var/lib/gurim-davinci/instalacao.json").returncode == 0, "a janela consegue ler o registro")
ok(limpo(), "sem sobras")

print("== remover o aplicativo não mexe no DaVinci")
s = subprocess.run("apt-get -s remove --autoremove gurim-davinci </dev/null", shell=True, capture_output=True, text=True).stdout
sai = {l.split()[1] for l in s.splitlines() if l.startswith("Remv")}
print("sairiam:", sorted(sai))
usa = {"libapr1t64", "libaprutil1t64", "libxcb-composite0", "libxcb-damage0", "libglu1-mesa", "ocl-icd-libopencl1"}
ok(not sai & usa, "os componentes do DaVinci ficam", str(sai & usa))

print("== atualizar")
como(f"mkdir -p {OPT}/LUT/Meus && echo meu > {OPT}/LUT/Meus/a.cube && echo lic > {OPT}/.license/chave && ln -s /etc {OPT}/LUT/atalho && mkfifo {OPT}/LUT/cano; ln -s /root {OPT}/Extras/raiz")
subprocess.run(["cp", "-L", "/usr/bin/dash", OPT + "/bin/dorme"], check=True)
q = subprocess.Popen([OPT + "/bin/dorme", "-c", "read x"], stdin=subprocess.PIPE)
time.sleep(1)
ok("está aberto" in aj("instalar", r2)[1], "não atualiza com o DaVinci aberto")
q.kill()
q.wait()
os.unlink(OPT + "/bin/dorme")
r = aj("instalar", r2, parar_em="Copiando")
ok(r[0] == 1 and "falso 1.0" in ler(OPT + "/bin/resolve") and not os.path.exists(ANT) and limpo(), "parar a atualização mantém a versão atual", r[1])
r = aj("instalar", r2)
ok(r[0] == 0 and "falso 2.0" in ler(OPT + "/bin/resolve") and "falso 1.0" in ler(ANT + "/bin/resolve"), "atualiza e guarda a anterior", r[1] + r[2][-1500:])
ok(ler(OPT + "/LUT/Meus/a.cube") == "meu\n" and ler(OPT + "/.license/chave") == "lic\n" and os.stat(OPT + "/LUT/Meus/a.cube").st_uid == U.pw_uid, "leva LUT e licença, com o mesmo dono")
ok(ler(OPT + "/LUT/Fabrica/base.cube") == "lut 2.0\n", "arquivo do pacote novo não é trocado pelo velho")
ok(os.path.islink(OPT + "/LUT/atalho") and not os.path.exists(OPT + "/LUT/cano"), "atalho é copiado como atalho; cano é ignorado")
ok("versão anterior guardada" in aj("instalar", r2)[1], "não apaga a anterior sem autorização")
r = aj("placa")
ok(r[0] == 0, "conferir e corrigir", r[1] + r[2][-800:])

print("== voltar, apagar e remover")
como(f"echo novo > {OPT}/LUT/depois.cube")
r = aj("voltar")
ok(r[0] == 0 and "falso 1.0" in ler(OPT + "/bin/resolve") and not os.path.exists(ANT) and limpo(), "volta à anterior", r[1] + r[2][-1500:])
ok(os.path.exists(OPT + "/LUT/depois.cube") and not os.path.exists(OPT + "/libs/so-na-antiga.so"), "leva o que foi posto depois, sem misturar o programa")
ok(json.loads(ler("/var/lib/gurim-davinci/instalacao.json"))["versao"] == "1.0", "registro volta junto")
aj("instalar", r2)
r = aj("apagar-anterior")
ok(r[0] == 0 and not os.path.exists(ANT), "apaga a anterior quando pedem", r[1])
r = aj("remover")
sobra = subprocess.run(["find", OPT, "!", "-type", "d"], capture_output=True, text=True).stdout.split()
print("ficaram:", sobra)
ok(r[0] == 0 and OPT + "/LUT/Meus/a.cube" in sobra and OPT + "/.license/chave" in sobra and not os.path.exists(OPT + "/bin"), "remove e mantém o que é da pessoa", r[1] + r[2][-1500:])
ok(os.path.isdir("/etc/apt") and os.path.isdir("/root"), "não segue atalhos ao apagar")
resto = [c for c in reg["arquivos"] if os.path.lexists(c)]
ok(not resto and not os.path.exists("/var/lib/gurim-davinci/instalacao.json"), "atalhos, regra e registro saem", str(resto))
manual1 = set(subprocess.run(["apt-mark", "showmanual"], capture_output=True, text=True).stdout.split())
print("marcação de pacotes: a mais", sorted(manual1 - manual0), "a menos", sorted(manual0 - manual1))
ok(not manual0 - manual1, "não desmarca pacote que a pessoa instalou")
r = aj("instalar", r1)
ok(r[0] == 0 and ler(OPT + "/LUT/Meus/a.cube") == "meu\n" and "falso 1.0" in ler(OPT + "/bin/resolve"), "instala de novo por cima do que ficou", r[1])
ok(not os.path.exists(ANT) and not glob.glob("/opt/resolve-*"), "sem falsa versão anterior")
aj("remover")
como(f"mkdir -p {OPT}/libs; mkfifo {OPT}/LUT/cano")
os.makedirs(OPT + "/libs", exist_ok=True)
with open(OPT + "/libs/libexemplo.so.1", "w") as f:
    f.write("da pessoa")
r = aj("instalar", r1)
g = glob.glob("/opt/resolve-arquivos-antigos-*")
ok(r[0] == 0 and len(g) == 1 and ler(g[0] + "/libs/libexemplo.so.1") == "da pessoa" and ler(OPT + "/libs/libexemplo.so.1") == "x\n", "conflito: guarda o da pessoa à parte e avisa", r[1])

print("== pasta comum trocada por atalho")
aj("remover")
subprocess.run("rm -rf /var/BlackmagicDesign; mkdir -p /var/BlackmagicDesign /root/alvo; chmod 700 /root/alvo; ln -s /root/alvo '/var/BlackmagicDesign/DaVinci Resolve'", shell=True)
r = aj("instalar", r1)
ok(r[0] == 1 and "atalho" in r[1] and stat.S_IMODE(os.stat("/root/alvo").st_mode) == 0o700 and not os.path.exists(OPT + "/bin/resolve"), "não abre a permissão de outra pasta", r[1])
os.unlink("/var/BlackmagicDesign/DaVinci Resolve")
ok(ler(OPT + "/LUT/Meus/a.cube") == "meu\n", "a falha não apaga o que é da pessoa")
print("== pacote com permissão especial, falta de espaço e trava")
aj("remover")
r = aj("instalar", F.fabricar(P, "9.9", "setuid"))
ok(r[0] == 1 and "permissão especial" in r[1] and not os.path.exists(OPT + "/bin/resolve") and limpo(), "pacote com setuid é recusado", r[1])
aj("remover")
subprocess.run("mkdir -p /mnt/p && mount -t tmpfs -o size=60m tmpfs /opt", shell=True)
r = aj("instalar", r1)
ok("Falta espaço" in r[1] and not os.listdir("/opt"), "falta de espaço é avisada antes", r[1])
subprocess.run(["umount", "/opt"])
import fcntl  # noqa: E402
with open("/run/gurim-davinci.lock", "w") as t:
    fcntl.flock(t, fcntl.LOCK_EX)
    ok(aj("remover")[0] == 3, "duas operações ao mesmo tempo não")

print("== AMD: a VM não tem placa; prova os pacotes e o caminho de falha")
cod = ("import importlib.machinery as m,importlib.util as u,sys;l=m.SourceFileLoader('a','%s');a=u.module_from_spec(u.spec_from_loader('a',l));l.exec_module(a);"
       "import pwd;a.placas=lambda:{'amd'};SIM;print(a.preparar_placa(pwd.getpwnam('%s')))" % (AJ, U.pw_name))


def amd(sim):
    r = subprocess.run([sys.executable, "-B", "-c", cod.replace("SIM", sim)], capture_output=True, text=True)
    i = subprocess.run(["dpkg-query", "-W", "-f", "${Package}=${db:Status-Status}\n", "rocm-opencl-icd", "mesa-opencl-icd"], capture_output=True, text=True).stdout
    print(r.stdout[-700:])
    return r.stdout, {l.split("=")[0] for l in i.split() if l.endswith("=installed")}, r.stderr[-1500:]


s, i, e = amd("pass")
ok("com o ROCm" in s and "com o Mesa" in s, "tenta o ROCm e depois o Mesa", e)
ok("'ok': False" in s and "não respondeu ao teste" in s and not i, "sem placa, não diz que está pronto nem deixa pacote inútil", str(i) + e)
s, i, e = amd("a.opencl_amd=lambda u,c,v:'mesa' in c or 'rusticl' in c.lower()")
ok("'ok': True" in s and "RUSTICL_ENABLE" in s and i == {"mesa-opencl-icd"}, "placa que só serve no Mesa fica com o Mesa", str(i) + e)
s, i, e = amd("a.opencl_amd=lambda u,c,v:False")
ok(i == {"mesa-opencl-icd"} and "'ok': False" in s, "pacote que já estava no sistema não é removido", str(i) + e)
subprocess.run(["dpkg", "--remove", "mesa-opencl-icd"], capture_output=True)
s, i, e = amd("a.opencl_amd=lambda u,c,v:'amdocl' in c")
ok("'ok': True" in s and i == {"rocm-opencl-icd"} and os.path.isfile(s.split("OCL_ICD_VENDORS': '")[1].split("'")[0]), "placa que serve no ROCm fica com o ROCm", str(i) + e)
ok({"render", "video"} <= set(subprocess.run(["id", "-nG", U.pw_name], capture_output=True, text=True).stdout.split()), "usuário entra nos grupos da placa")
r = subprocess.run("apt-get purge -y gurim-davinci </dev/null; dpkg --audit; apt-get check", shell=True, capture_output=True, text=True)
ok(r.returncode == 0 and not os.path.exists(AJ) and not os.path.exists("/usr/lib/gurim-davinci"), "purge do aplicativo é limpo", r.stdout[-500:])
ok(subprocess.run(["dpkg-query", "-W", "-f", "${db:Status-Status}", "gurim-comum"], capture_output=True, text=True).stdout == "installed", "a base do Gurim continua")
print("falhas =", len(falhas), falhas)
