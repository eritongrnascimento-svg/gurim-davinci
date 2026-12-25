"""Abre a janela de verdade num monitor falso, usa os botões e salva imagens. Rodar por tela.sh."""
import os
import shutil
import sys
import time
import traceback

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(AQUI, "../fonte/usr/lib/gurim-davinci"), "/usr/lib/gurim"]
import cairo
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk
import janela as J
import motor as N

SAI, VINDO, BAIXADOS, TEMA = *sys.argv[1:4], os.environ["GURIM_TEMA"]
falhas, est = [], {"instalado": False, "versao": "", "studio": False, "nosso": False, "pacote": "", "anterior": False, "versao_anterior": "", "placa": {}}
ROT = {"v": "true"}
N.estado = lambda: dict(est)
N.placa = lambda: ("ok", "GeForce RTX 3060 Ti", "CUDA pronta para acelerar o DaVinci.")
N.som = lambda: True
N.versao_oficial = lambda: {"gratuito": ("21.2.2", "15/12/2026"), "studio": ("21.2.2", "15/12/2026")}
N.livre = lambda *_: 200 * 10 ** 9
Orig = N.Pedido
N.Pedido = lambda a, x, f, c=None: Orig(a, x, f, ["sh", "-c", ROT["v"]])
app = J.Aplicacao()
presos = set()                  # o monitor falso não tem gerenciador de sessão: aqui se confere só o pedido
app.inhibit = lambda *a: (presos.add(7), 7)[1]
app.uninhibit = presos.discard


def ok(c, t):
    print(("ok    " if c else "FALHA ") + t)
    if not c:
        falhas.append(t)


def foto(n, w=None):
    w = w or app.janela
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w.get_allocated_width(), w.get_allocated_height())
    w.draw(cairo.Context(s))
    s.write_to_png(f"{SAI}/{n}-{TEMA}.png")


def calma(s=0.4):
    f = time.time() + s
    while time.time() < f:
        Gtk.main_iteration_do(False)
        time.sleep(0.004)


def ate(c, lim=15):
    f = time.time() + lim
    while time.time() < f:
        if c():
            return True
        calma(0.03)
    return False


def licenca(aceitar, nome=None):
    """Responde ao contrato quando ele aparecer."""
    def r():
        d = getattr(app.janela, "dialogo", None)
        if not d:
            return True
        calma(0.4)
        if nome:
            foto(nome, d)
        bs = []

        def desce(w):
            if isinstance(w, Gtk.Button):
                bs.append(w)
            if isinstance(w, Gtk.Container):
                w.forall(desce)
        desce(d)
        ck = next(b for b in bs if isinstance(b, Gtk.CheckButton))
        sim = next(b for b in bs if getattr(b, "rotulo", None) and "Concordo" in b.rotulo.get_text())
        ok(not sim.get_sensitive(), "sem marcar a caixa, não dá para concordar")
        if aceitar:
            ck.set_active(True)
            sim.clicked()
        else:
            d.response(Gtk.ResponseType.CANCEL)
        return False
    GLib.timeout_add(60, r)


def roteiro():
    try:
        j = app.janela
        calma(1)
        foto("1-inicio")
        ok(not j.b_instalar.get_sensitive(), "sem pacote, Instalar fica apagado")
        ok("21.2.2" in j.c_site.s.get_text(), "mostra a versão oficial")
        j.usar("/x/DaVinci_Resolve_21_Windows.exe")
        ok("Linux" in j.c_pacote.s.get_text() and not j.b_instalar.get_sensitive(), "pacote do Windows é explicado")
        calma(0.3)
        foto("2-windows")
        shutil.copy(VINDO + "/DaVinci_Resolve_3.1_Linux.zip", BAIXADOS)
        ok(ate(lambda: j.pac), "acha sozinho em Downloads")
        ok(j.b_instalar.get_sensitive() and "mais nova" in j.c_pacote.s.get_text(), "libera Instalar e avisa que há versão mais nova")
        calma(0.3)
        foto("3-pacote")
        licenca(False)
        j.b_instalar.clicked()
        ok(ate(lambda: not j._ocupado) and "não foi aceita" in j.l_fim_s.get_text(), "recusar a licença não instala")
        ok(ate(lambda: not os.path.exists(os.environ["XDG_CACHE_HOME"] + "/gurim-davinci/DaVinci_Resolve_3.1_Linux.run")), "e apaga o temporário")
        ROT["v"] = "echo gurim-progresso:42:Copiando o DaVinci Resolve; cat >/dev/null; echo gurim-erro:Instalação cancelada.; exit 1"
        licenca(True, "4-licenca")
        j.b_instalar.clicked()
        ok(ate(lambda: "Copiando" in j.l_anda.get_text()), "mostra o andamento")
        calma(0.4)
        foto("5-andamento")
        ok(not j.b_escolher.get_sensitive() and presos, "trava as escolhas e segura a suspensão")
        j.b_parar.clicked()
        ok(ate(lambda: not j._ocupado) and "cancelada" in j.l_fim_s.get_text() and not presos, "Parar funciona")
        ROT["v"] = "echo linha de registro >&2; echo gurim-erro:Falta espaço no disco.; exit 1"
        licenca(True)
        j.b_instalar.clicked()
        ok(ate(lambda: not j._ocupado) and j.b_detalhes.get_visible(), "falha mostra Detalhes")
        calma(0.4)
        foto("6-falha")
        ROT["v"] = "echo gurim-progresso:100:Pronto"
        licenca(True)
        est.update(instalado=True, versao="21.1", nosso=True, placa={"placa": "nvidia", "ok": True})
        j.b_instalar.clicked()
        ok(ate(lambda: not j._ocupado) and j.b_abrir.get_visible() and "pronto" in j.l_fim.get_text(), "termina e oferece Abrir")
        calma(0.4)
        foto("7-pronto")
        ok("21.2.2" in j.l_topo_s.get_text(), "avisa da versão mais nova")
        est.update(anterior=True, versao_anterior="21.0")
        j.est = N.estado()
        j.usar(VINDO + "/DaVinci_Resolve_3.1_Linux.run")
        ok("Manutenção" in j.c_instalar.s.get_text() and not j.b_instalar.get_sensitive(), "não atualiza por cima da anterior guardada")
        for n, k in enumerate(("placa", "manutencao", "sobre"), 8):
            j.abas[k].set_active(True)
            calma(0.4)
            foto(f"{n}-{k}")
        ok(j.b_voltar.get_sensitive() and j.b_apagar.get_sensitive() and j.b_remover.get_sensitive(), "manutenção liberada")
        j.confirmar = lambda *a: True
        ROT["v"] = "echo gurim-progresso:100:Pronto"
        est.update(instalado=False, versao="", anterior=False, placa={})
        j.b_remover.clicked()
        ok(ate(lambda: not j._ocupado) and "removido" in j.l_fim.get_text() and not j.b_abrir.get_visible(), "remover")
        est.update(instalado=True, pacote="davinci-resolve")
        j.est = N.estado()
        j.mostrar()
        ok(not j.b_remover.get_sensitive() and "davinci-resolve" in j.c_instalar.s.get_text(), "respeita instalação feita por outro pacote")
        est.update(instalado=False, pacote="")
        j.est = N.estado()
        N.livre = lambda *_: 10 ** 6
        j.mostrar()
        ok("espaço" in j.c_instalar.s.get_text(), "avisa a falta de espaço antes")
        N.livre = lambda *_: 200 * 10 ** 9
        j.resize(820, 560)
        j.abas["instalar"].set_active(True)
        j.mostrar()
        calma(0.5)
        foto("11-menor")
        ROT["v"] = "echo gurim-progresso:5:x; cat >/dev/null; echo gurim-erro:p; exit 1"
        licenca(True)
        j.b_instalar.clicked()
        ate(lambda: j.pedido)
        calma(0.3)
        j.close()
        ok(ate(lambda: j._morta), "fechar no meio pede para parar e fecha")
    except Exception:
        traceback.print_exc()
        falhas.append("exceção")
    print("falhas =", len(falhas))
    sys.stdout.flush()
    os._exit(bool(falhas))


app.connect_after("activate", lambda *_: GLib.idle_add(roteiro))
app.run([])
