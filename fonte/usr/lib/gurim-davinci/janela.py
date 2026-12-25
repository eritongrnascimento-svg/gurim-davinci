"""Gurim DaVinci: a janela. Nada demorado roda na thread da interface."""
import os
import threading

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

import gurim_aparencia as AP  # noqa: E402
import gurim_motor as M  # noqa: E402
import motor as N  # noqa: E402
import pacote as P  # noqa: E402

NOME, VERSAO, APP_ID = "Gurim DaVinci", "1.0.0", "io.github.gurim.DaVinci"
CODIGO = "https://github.com/eritongrnascimento-svg/gurim-davinci"
V, H = Gtk.Orientation.VERTICAL, Gtk.Orientation.HORIZONTAL

CSS = """
.gd { background-color: @m_opaco; color: @m_texto; }
.gd label { color: @m_texto; }
.gd headerbar { background-image: none; background-color: @m_opaco; border: none; border-bottom: 1px solid @m_linha;
  box-shadow: none; min-height: 44px; padding: 0 8px; }
.gd scrolledwindow, .gd viewport { background: transparent; border: none; }
.gd label.titulo { font-weight: 800; font-size: 11.5pt; }
.gd label.grande { font-weight: 800; font-size: 15pt; }
.gd label.nome { font-weight: 700; }
.gd label.sub { color: @m_suave; font-size: 9.5pt; }
.gd label.fraco, .gd image.fraco { color: @m_fraco; }
.gd label.rotulo { font-family: "JetBrains Mono", monospace; font-size: 7.5pt; letter-spacing: 2px; color: @m_fraco; }
.gd label.mono { font-family: "JetBrains Mono", monospace; font-size: 8.5pt; color: @m_suave; }
.gd label.num { font-family: "JetBrains Mono", monospace; font-size: 11pt; font-weight: 700; color: @m_fraco; }
.gd .ativo label.num { color: @m_destaque; }
.gd label.ok, .gd image.ok { color: @m_ok; }
.gd label.aviso, .gd image.aviso { color: @m_aviso; }
.gd label.erro, .gd image.erro { color: @m_perigo; }
.gd-card { background-color: @m_card; border: 1px solid @m_linha; border-radius: 4px; padding: 13px 15px; }
.gd-card.ativo { background-color: @m_card2; border-color: @m_linha2; box-shadow: inset 2px 0 @m_destaque; }
.gd-card.sobre { border-color: @m_destaque; background-color: alpha(@m_destaque, .08); }
.gd-lado { background-color: alpha(@m_texto, 0.03); border-right: 1px solid @m_linha; padding: 12px 10px; }
.gd button:not(.titlebutton) { background-image: none; background-color: transparent; border: 1px solid @m_linha2; border-radius: 4px;
  box-shadow: none; text-shadow: none; padding: 6px 12px; color: @m_texto; }
.gd button:not(.titlebutton):hover { background-color: @m_card2; }
.gd button:disabled { opacity: .45; }
.gd button:focus { outline: 2px solid alpha(@m_destaque, 0.8); outline-offset: 1px; }
.gd button.plano { border-color: transparent; padding: 4px 6px; }
.gd button.aba { border-color: transparent; padding: 9px 11px; }
.gd button.aba:checked { background-color: @m_card2; box-shadow: inset 2px 0 @m_destaque; }
.gd button.aba:checked label { font-weight: 700; }
.gd button.aba image { color: @m_fraco; }
.gd button.aba:checked image { color: @m_destaque; }
.gd button.principal { background-color: @m_destaque; border-color: @m_destaque; padding: 10px 18px; }
.gd button.principal:hover { background-color: shade(@m_destaque, 1.08); }
.gd button.principal label, .gd button.principal image { color: @m_sobre_destaque; font-weight: 800; }
.gd button.perigo label { color: @m_perigo; font-weight: 700; }
.gd button.perigo { border-color: alpha(@m_perigo, .5); }
.gd progressbar trough { background-image: none; background-color: alpha(@m_texto, .10); border: none; min-height: 6px; border-radius: 3px; }
.gd progressbar progress { background-image: none; background-color: @m_marca; border: none; min-height: 6px; border-radius: 3px; }
.gd textview, .gd textview text { background-color: @m_campo; color: @m_texto; }
.gd check { background-image: none; background-color: @m_campo; border: 1px solid @m_linha2; border-radius: 3px; color: @m_sobre_destaque; }
.gd check:checked { background-color: @m_destaque; border-color: @m_destaque; }
"""


# ---------------------------------------------------------------- peças
def cl(w, *cs):
    for c in cs:
        w.get_style_context().add_class(c)
    return w


def so(w, todas, *cs):
    ctx = w.get_style_context()
    for c in todas:
        (ctx.add_class if c in cs else ctx.remove_class)(c)


def L(t="", *cs, quebra=False, fim=None):
    w = cl(Gtk.Label(label=t, xalign=0), *cs)
    if quebra:
        w.set_line_wrap(True)
        w.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        w.set_max_width_chars(78)
    if fim:
        w.set_ellipsize(fim)
    return w


def I(n, tam=16, *cs):
    i = cl(Gtk.Image.new_from_icon_name(n, Gtk.IconSize.MENU), *cs)
    i.set_pixel_size(tam)
    return i


def cx(o, esp, *ws, cs=()):
    b = cl(Gtk.Box(orientation=o, spacing=esp), *cs)
    for w in ws:
        exp = isinstance(w, tuple)
        b.pack_start(w[0] if exp else w, exp, exp, 0)
    return b


def B(t=None, icone=None, *cs, ao=None, dica=None, tipo=Gtk.Button):
    b = cl(tipo(), *cs)
    dentro = cx(H, 8, *([I(icone)] if icone else []), *([L(t)] if t else []))
    dentro.set_halign(Gtk.Align.CENTER)
    b.add(dentro)
    b.set_valign(Gtk.Align.CENTER)
    b.rotulo = dentro.get_children()[-1] if t else None
    if dica:
        b.set_tooltip_text(dica)
        b.get_accessible().set_name(dica)
    if ao:
        b.connect("clicked", lambda *_: ao())
    return b


def marca(tam):
    """Película com uma seta para baixo: o desenho é do Gurim, sem o símbolo da Blackmagic."""
    def d(w, c):
        c.scale(tam / 32, tam / 32)
        _, cor = w.get_style_context().lookup_color("m_destaque")
        Gdk.cairo_set_source_rgba(c, cor)
        c.set_line_width(2.4)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.rectangle(3, 5, 26, 22)
        for x in (3, 24.5):
            for y in (10.5, 16, 21.5):
                c.move_to(x, y)
                c.line_to(x + 4.5, y)
        c.move_to(16, 10)
        c.line_to(16, 21)
        c.move_to(11.8, 17)
        c.line_to(16, 21.3)
        c.line_to(20.2, 17)
        c.stroke()
    a = Gtk.DrawingArea(valign=Gtk.Align.CENTER)
    a.set_size_request(tam, tam)
    a.connect("draw", d)
    return a


def gb(b):
    return f"{b / 1e9:.1f} GB".replace(".", ",")


class Janela(Gtk.ApplicationWindow):
    ABAS = (("instalar", "folder-download-symbolic", "Instalar"), ("placa", "video-display-symbolic", "Placa de vídeo"),
            ("manutencao", "applications-system-symbolic", "Manutenção"), ("sobre", "help-about-symbolic", "Sobre"))

    def __init__(self, app):
        super().__init__(application=app, title=NOME, icon_name="gurim-davinci")
        self.pac = self.oficial = self.pedido = None
        self.erro_pac = self.erro_lista = self.registro = ""
        self.est, self.sit_placa = N.estado(), ("aviso", "Verificando…", "")
        self._cancelar = threading.Event()
        self._ocupado = self._fechar_depois = self._morta = False
        self._visto = None               # último pacote oferecido sozinho, para não insistir
        self._inibido = 0
        cl(self, "gd")
        M.aplicar(self, CSS)
        M.ao_mudar(lambda *_: self.queue_draw())
        self.set_default_size(980, 660)
        self.set_size_request(820, 560)
        barra = Gtk.HeaderBar(show_close_button=True)
        barra.set_custom_title(Gtk.Box())
        barra.pack_start(cx(H, 10, marca(26), L(NOME, "titulo")))
        menu = Gtk.Menu()
        for t, f in (("Escolher pacote…", self.escolher), ("Aparência da janela…", lambda: AP.dialogo(self)),
                     (f"Sobre o {NOME}", lambda: self.abas["sobre"].set_active(True))):
            it = Gtk.MenuItem(label=t)
            it.connect("activate", lambda *_a, f=f: self._ocupado and f == self.escolher or f())
            menu.append(it)
        menu.show_all()
        b_menu = B(None, "open-menu-symbolic", "plano", dica="Menu", tipo=Gtk.MenuButton)
        b_menu.set_popup(menu)
        barra.pack_end(b_menu)
        barra.show_all()
        AP.preparar(self, barra, "gd", menus="motor")

        self.pilha = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120)
        lado, grupo, self.abas = cx(V, 4, cs=("gd-lado",)), None, {}
        for k, ic, t in self.ABAS:
            b = cl(Gtk.RadioButton(), "aba")
            b.set_mode(False)
            b.join_group(grupo)
            grupo = b
            b.add(cx(H, 10, I(ic), L(t)))
            b.connect("toggled", lambda b, k=k: b.get_active() and self.pilha.set_visible_child_name(k))
            lado.pack_start(b, False, False, 0)
            self.abas[k] = b
            r = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
            pag = getattr(self, "_pag_" + k)()
            for m in ("top", "bottom", "start", "end"):
                getattr(pag, "set_margin_" + m)(18)
            r.add(pag)
            self.pilha.add_named(r, k)
        lado.set_size_request(190, -1)
        AP.adicionar(self, cx(H, 0, lado, (self.pilha,)))

        self.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.COPY)
        self.drag_dest_add_uri_targets()
        self.connect("drag-data-received", self._soltou)
        self.connect("drag-motion", lambda *_: so(self.c_pacote, ("sobre",), "sobre"))
        self.connect("drag-leave", lambda *_: so(self.c_pacote, ("sobre",)))
        self.connect("delete-event", self._fechar)
        self.connect("destroy", lambda *_: setattr(self, "_morta", True))
        self.show_all()
        self.mostrar()
        self._em_fundo(self._consultar)
        self._vigia = GLib.timeout_add_seconds(3, self._procurar)
        self._procurar()

    # ------------------------------------------------ páginas
    def _passo(self, n, titulo, texto, *botoes):
        t, s = L(titulo, "nome"), L(texto, "sub", quebra=True)
        num = L(n, "num")
        num.set_valign(Gtk.Align.START)
        c = cx(H, 14, num, (cx(V, 4, t, s),), *botoes, cs=("gd-card",))
        c.t, c.s = t, s
        return c

    def _pag_instalar(self):
        self.l_topo, self.l_topo_s = L("", "grande"), L("", "sub", quebra=True)
        self.b_site = B("Abrir site oficial", "web-browser-symbolic", ao=self.abrir_site)
        self.c_site = self._passo("1", "Baixe no site oficial", "", self.b_site)
        self.b_escolher = B("Escolher arquivo", "document-open-symbolic", ao=self.escolher)
        self.c_pacote = self._passo("2", "Aponte o arquivo baixado", "", self.b_escolher)
        self.b_instalar = B("Instalar", "object-select-symbolic", "principal", ao=self.instalar)
        self.c_instalar = self._passo("3", "Instale", "", self.b_instalar)
        self.barra, self.l_anda, self.l_pct = Gtk.ProgressBar(), L("", "nome", fim=Pango.EllipsizeMode.END), L("", "mono")
        self.b_parar = B("Parar", "media-playback-stop-symbolic", "perigo", ao=self.parar)
        self.c_anda = cx(V, 9, cx(H, 10, (self.l_anda,), self.l_pct, self.b_parar), self.barra, cs=("gd-card", "ativo"))
        self.i_fim, self.l_fim, self.l_fim_s = I("object-select-symbolic", 18, "ok"), L("", "nome", quebra=True), L("", "sub", quebra=True)
        self.b_abrir = B("Abrir o DaVinci", "media-playback-start-symbolic", ao=self.abrir)
        self.b_detalhes = B("Detalhes", ao=self.detalhes)
        for i in (self.i_fim,):
            i.set_valign(Gtk.Align.START)
        self.c_fim = cx(H, 12, self.i_fim, (cx(V, 4, self.l_fim, self.l_fim_s),), self.b_detalhes, self.b_abrir, cs=("gd-card",))
        for w in (self.c_anda, self.c_fim):
            w.show_all()
            w.set_no_show_all(True)
            w.hide()
        self.l_rodape = L("", "sub", quebra=True)
        return cx(V, 10, cx(V, 3, self.l_topo, self.l_topo_s), self.c_fim, self.c_site, self.c_pacote, self.c_instalar, self.c_anda, self.l_rodape)

    def _pag_placa(self):
        self.i_placa, self.l_placa, self.l_placa_s = I("video-display-symbolic", 20), L("", "nome", quebra=True), L("", "sub", quebra=True)
        self.i_som, self.l_som, self.l_som_s = I("audio-card-symbolic", 20), L("", "nome"), L("", "sub", quebra=True)
        self.b_placa = B("Conferir e corrigir", "view-refresh-symbolic", ao=lambda: self.pedir(["placa"], "Conferindo a placa de vídeo"))
        return cx(V, 10, cx(V, 3, L("Placa de vídeo", "grande"), L("O DaVinci usa a placa para tudo. Sem aceleração, ele não abre.", "sub", quebra=True)),
                  cx(H, 14, self.i_placa, (cx(V, 4, self.l_placa, self.l_placa_s),), self.b_placa, cs=("gd-card",)),
                  cx(H, 14, self.i_som, (cx(V, 4, self.l_som, self.l_som_s),), cs=("gd-card",)),
                  cx(V, 6, L("NVIDIA", "rotulo"), L("Usa CUDA. O driver vem pela aba Drivers do Gurim Update.", "sub", quebra=True),
                     L("AMD", "rotulo"), L("Usa OpenCL. O app instala o ROCm, testa com a sua placa e, se não servir, tenta o Mesa.", "sub", quebra=True),
                     L("NOTEBOOK COM DUAS PLACAS", "rotulo"), L("O atalho pede ao sistema a placa mais forte.", "sub", quebra=True), cs=("gd-card",)))

    def _pag_manutencao(self):
        def linha(t, s, b):
            c = self._passo("", t, s, b)
            c.get_children()[0].destroy()
            return c
        self.b_corrigir = B("Conferir e corrigir", ao=lambda: self.pedir(["placa"], "Conferindo o DaVinci Resolve"))
        self.c_corrigir = linha("Conferir e corrigir", "Repõe componentes do sistema, atalhos e a aceleração da placa.", self.b_corrigir)
        self.b_voltar = B("Voltar", ao=self.voltar)
        self.c_voltar = linha("Voltar à versão anterior", "", self.b_voltar)
        self.b_apagar = B("Apagar", ao=self.apagar)
        self.c_apagar = linha("Apagar a versão anterior", "Libera cerca de 7 GB. Depois não dá mais para voltar.", self.b_apagar)
        self.b_remover = B("Remover", None, "perigo", ao=self.remover)
        self.c_remover = linha("Remover o DaVinci Resolve", "Seus projetos ficam. LUTs, plug-ins e a licença do Studio também.", self.b_remover)
        self.l_man = L("", "sub", quebra=True)
        return cx(V, 10, cx(V, 3, L("Manutenção", "grande"), self.l_man), self.c_corrigir, self.c_voltar, self.c_apagar, self.c_remover)

    def _pag_sobre(self):
        def link(t, u):
            return B(t, None, ao=lambda: self.abrir_uri(u))
        links = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=4, column_spacing=6, row_spacing=6, homogeneous=False)
        for t, u in (("Site do Gurim OS", "https://gurimos.cloud"), ("Código-fonte", CODIGO), ("Relatar problema", CODIGO + "/issues"),
                     ("Site do DaVinci Resolve", "https://www.blackmagicdesign.com/products/davinciresolve")):
            links.add(link(t, u))
            links.get_children()[-1].set_can_focus(False)
        cab = cx(H, 16, marca(56), (cx(V, 2, L(NOME, "grande"), L(f"Versão {VERSAO}", "mono"),
                                       L("Instala o DaVinci Resolve no Gurim OS e resolve o que costuma dar errado no Linux.", "sub", quebra=True)),))
        return cx(V, 12, cab,
                  cx(V, 6, L("CRÉDITOS", "rotulo"), L("Ériton Nascimento e a equipe do Gurim OS", "nome"),
                     L("contato@gurimos.cloud", "sub"), cs=("gd-card",)),
                  cx(V, 6, L("LICENÇA", "rotulo"), L("GPL-3.0 ou posterior", "nome"),
                     L("Software livre, sem garantia. Você pode usar, estudar, mudar e distribuir nos termos dessa licença.", "sub", quebra=True), cs=("gd-card",)),
                  cx(V, 6, L("DAVINCI RESOLVE", "rotulo"),
                     L("O DaVinci Resolve não vem neste aplicativo. Você o baixa no site oficial e aceita a licença dele.", "sub", quebra=True),
                     L("DaVinci Resolve é marca da Blackmagic Design Pty. Ltd. O Gurim OS não tem ligação com a empresa.", "sub", quebra=True), cs=("gd-card",)),
                  cx(V, 6, L("PRIVACIDADE", "rotulo"),
                     L("O aplicativo consulta a lista pública de versões da Blackmagic e baixa componentes dos repositórios do sistema. Nada seu é enviado.", "sub", quebra=True), cs=("gd-card",)),
                  links)

    # ------------------------------------------------ estado na tela
    def mostrar(self):
        e, tem = self.est, self.est["instalado"]
        ofi = self.oficial and self.oficial.get("studio" if (self.pac.studio if self.pac else e["studio"]) else "gratuito")
        nova = bool(ofi and tem and e["versao"] and P.chave(ofi[0]) > P.chave(e["versao"]))
        nome = "DaVinci Resolve " + ("Studio " if e["studio"] else "") + e["versao"]
        self.l_topo.set_text(nome.strip() + " instalado" if tem else "Instalar o DaVinci Resolve")
        self.l_topo_s.set_text((f"Há uma versão mais nova: {ofi[0]}." if nova else "Você está com a versão mais nova." if ofi and tem and e["versao"]
                                else "") if tem else "Três passos. O aplicativo cuida do resto.")
        self.l_topo_s.set_visible(bool(self.l_topo_s.get_text()))
        if self.oficial:
            v, d = self.oficial["gratuito"]
            t = f"A versão mais nova é a {v}" + (f", de {d}" if d else "") + ". No site, escolha Linux e preencha o cadastro da Blackmagic."
        else:
            t = "No site, escolha DaVinci Resolve para Linux e preencha o cadastro da Blackmagic." + (" " + self.erro_lista if self.erro_lista else "")
        self.c_site.s.set_text(t)
        p = self.pac
        self.c_pacote.t.set_text(p.nome.strip() if p else "Aponte o arquivo baixado")
        velho = p and p.versao and self.oficial and self.oficial.get("studio" if p.studio else "gratuito")
        velho = velho and P.chave(velho[0]) > P.chave(p.versao)
        self.c_pacote.s.set_text(self.erro_pac or (f"{os.path.basename(p.caminho)} · {gb(p.tamanho)}" + (" · há uma versão mais nova no site" if velho else "")
                                                   if p else "Escolha o arquivo .zip ou .run, ou solte ele aqui. Se estiver em Downloads, eu acho sozinho."))
        so(self.c_pacote.s, ("erro", "sub"), *(["erro"] if self.erro_pac else ["sub"]))
        self.b_escolher.rotulo.set_text("Trocar" if p else "Escolher arquivo")
        falta = self._impede()
        verbo = "Instalar" if not tem else "Atualizar" if p and e["versao"] and P.chave(p.versao) > P.chave(e["versao"]) else "Reinstalar"
        self.c_instalar.t.set_text({"Instalar": "Instale", "Atualizar": "Atualize", "Reinstalar": "Reinstale"}[verbo])
        self.b_instalar.rotulo.set_text(verbo)
        self.c_instalar.s.set_text(falta or ("A versão atual fica guardada, para você poder voltar." if tem else "Leva poucos minutos e pede a sua senha uma vez."))
        self.b_instalar.set_sensitive(bool(p) and not falta and not self._ocupado)
        passo = 3 if p else 1 if not self._visto else 2
        for i, c in enumerate((self.c_site, self.c_pacote, self.c_instalar), 1):
            so(c, ("ativo",), *(["ativo"] if i == passo and not self._ocupado else []))
            c.set_visible(not self._ocupado or i == 2)
        self.b_escolher.set_sensitive(not self._ocupado)
        self.c_anda.set_visible(self._ocupado)
        self.l_rodape.set_text("" if self._ocupado else "No Linux, o DaVinci gratuito não abre vídeos H.264 e H.265 nem som AAC. Converta antes para DNxHR ou "
                               "ProRes. Para exportar em outra pasta, cadastre-a em Preferências, Armazenamento de mídia.")
        # placa e som
        s, t, d = self.sit_placa
        self.l_placa.set_text(t)
        self.l_placa_s.set_text(d)
        so(self.i_placa, ("ok", "aviso", "erro"), s)
        som = N.som()
        self.l_som.set_text("Som pronto" if som else "O som do sistema não respondeu")
        self.l_som_s.set_text("O DaVinci usa o som do sistema." if som else "Sem som, o DaVinci pode parar no meio de uma exportação. Reinicie a sessão.")
        so(self.i_som, ("ok", "aviso"), "ok" if som else "aviso")
        # manutenção
        meu = tem and not e["pacote"]
        self.l_man.set_text(f"O DaVinci Resolve veio do pacote {e['pacote']}. Cuide dele por lá." if e["pacote"] else "" if tem else
                            "O DaVinci Resolve não está instalado." if not e["anterior"] else "A versão atual não está no lugar. Volte à anterior.")
        self.l_man.set_visible(bool(self.l_man.get_text()))
        for b, pode in ((self.b_placa, meu), (self.b_corrigir, meu), (self.b_voltar, e["anterior"]), (self.b_apagar, e["anterior"] and tem), (self.b_remover, meu)):
            b.set_sensitive(bool(pode) and not self._ocupado)
        va = e["versao_anterior"]
        self.c_voltar.s.set_text((f"A {va} está guardada." if va else "Está guardada.") + " Projetos abertos na versão nova podem não abrir na antiga."
                                 if e["anterior"] else "Aparece depois da primeira atualização.")
        return False

    def _impede(self):
        if self.est["pacote"]:
            return f"O DaVinci já foi instalado pelo pacote {self.est['pacote']}. Remova esse pacote antes."
        if self.est["anterior"] and self.est["instalado"]:
            return "Antes, apague a versão anterior guardada, na aba Manutenção."
        if self.sit_placa[0] == "erro" and not self.est["placa"]:
            return self.sit_placa[2]
        if self.pac:
            quer = self.pac.tamanho * 2 + (2 << 30)      # o conteúdo aberto ocupa cerca de 1,8 vez o pacote
            if N.livre() < quer:
                return f"Falta espaço no disco do sistema: são {gb(quer)} livres e há {gb(N.livre())}."
        return ""

    # ------------------------------------------------ trabalho em segundo plano
    def _em_fundo(self, f, *a):
        threading.Thread(target=f, args=a, daemon=True).start()

    def _na_tela(self, f, *a):
        GLib.idle_add(lambda: (not self._morta and f(*a), False)[1])

    def _consultar(self):
        s = N.placa()
        self._na_tela(lambda: (setattr(self, "sit_placa", s), self.mostrar()))
        try:
            v, erro = N.versao_oficial(), ""
        except Exception:                    # sem internet ou lista mudada: o app segue, só não mostra a versão
            v, erro = None, "Não consegui consultar a versão mais nova agora."
        self._na_tela(lambda: (setattr(self, "oficial", v), setattr(self, "erro_lista", erro), self.mostrar()))

    def _procurar(self):
        if self._morta:
            return False
        if self.pac or self._ocupado or self.est["instalado"]:
            return True
        d = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or os.path.expanduser("~/Downloads")
        c = N.procurar([d])
        if c and c != self._visto:
            try:
                p = P.ler(c)                 # ainda baixando: não abre como pacote completo, tenta de novo depois
            except P.ErroDePacote:
                return True
            self._visto, self.pac, self.erro_pac = c, p, ""
            self.mostrar()
        return True

    # ------------------------------------------------ ações
    def abrir_uri(self, u):
        try:
            Gtk.show_uri_on_window(self, u, Gdk.CURRENT_TIME)
        except GLib.Error as e:
            self.avisar("Não consegui abrir o navegador", e.message)

    def abrir_site(self):
        self.abrir_uri(P.SITE)

    def escolher(self):
        d = Gtk.FileChooserNative.new("Escolher o pacote do DaVinci Resolve", self, Gtk.FileChooserAction.OPEN, "Escolher", "Cancelar")
        for n, ps in (("DaVinci Resolve para Linux (.zip, .run)", ("*.zip", "*.run", "*.ZIP")), ("Todos os arquivos", ("*",))):
            f = Gtk.FileFilter()
            f.set_name(n)
            for p in ps:
                f.add_pattern(p)
            d.add_filter(f)
        if d.run() == Gtk.ResponseType.ACCEPT and d.get_filename():
            self.usar(d.get_filename())
        d.destroy()

    def _soltou(self, _w, _ctx, _x, _y, dados, _i, _t):
        so(self.c_pacote, ("sobre",))
        cs = [Gio.File.new_for_uri(u).get_path() for u in dados.get_uris()]
        if cs and cs[0] and not self._ocupado:
            self.abas["instalar"].set_active(True)
            self.usar(cs[0])

    def usar(self, caminho):
        if self._ocupado:
            return
        try:
            self.pac, self.erro_pac = P.ler(os.path.abspath(caminho)), ""
        except P.ErroDePacote as e:
            self.pac, self.erro_pac = None, str(e)
        self.c_fim.hide()
        self.mostrar()

    def instalar(self):
        if not self.pac or self._ocupado or self._impede():
            return
        self._comecar("Abrindo o pacote")
        self._em_fundo(self._preparar, self.pac)

    def _preparar(self, pac):
        parte = 15 if pac.tipo == "zip" else 1
        try:
            run = N.preparar(pac, lambda f: self._na_tela(self._andar, f * parte, "Abrindo o pacote"), self._cancelar.is_set)
            texto = N.licenca(run, pac.inicio)
        except N.Erro as e:
            self._na_tela(self._terminou, str(e), [], "")
            return
        self._na_tela(self._licenca, run, parte, texto)

    def _licenca(self, run, parte, texto):
        if self._cancelar.is_set() or not self.perguntar_licenca(texto):
            self._em_fundo(N.limpar_temporarios)
            self._terminou("A licença do DaVinci Resolve não foi aceita. Nada mudou no seu computador."
                           if not self._cancelar.is_set() else "Instalação cancelada. Nada mudou no seu computador.", [], "")
            return
        self._chamar(["instalar", run], parte, "O DaVinci Resolve está pronto")

    def perguntar_licenca(self, texto):
        d = cl(Gtk.Dialog(title="Licença do DaVinci Resolve", transient_for=self, modal=True), "gd")
        d.set_default_size(720, 560)
        tv = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=14, right_margin=14, top_margin=12, bottom_margin=12)
        tv.get_buffer().set_text(texto)
        r = Gtk.ScrolledWindow(vexpand=True)
        r.add(tv)
        ck = Gtk.CheckButton(label="Li e concordo com a licença da Blackmagic Design")
        nao, sim = B("Cancelar", ao=lambda: d.response(Gtk.ResponseType.CANCEL)), B("Concordo e instalar", None, "principal", ao=lambda: d.response(Gtk.ResponseType.OK))
        sim.set_sensitive(False)
        ck.connect("toggled", lambda c: sim.set_sensitive(c.get_active()))
        rod = cx(H, 8, (ck,), nao, sim)
        c = cx(V, 12, L("O DaVinci Resolve é da Blackmagic Design. O contrato abaixo é entre você e ela, em inglês.", "sub", quebra=True), (r,), rod)
        for m in ("top", "bottom", "start", "end"):
            getattr(c, "set_margin_" + m)(16)
        d.get_content_area().pack_start(c, True, True, 0)
        d.show_all()
        self.dialogo = d
        ok = d.run() == Gtk.ResponseType.OK
        d.destroy()
        self.dialogo = None
        return ok

    def _comecar(self, texto):
        self._ocupado = True
        self._cancelar.clear()
        self.registro = ""
        self.c_fim.hide()
        self.b_parar.set_sensitive(True)
        self._andar(0, texto)
        self.abas["instalar"].set_active(True)
        self._inibido = self.get_application().inhibit(self, Gtk.ApplicationInhibitFlags.SUSPEND | Gtk.ApplicationInhibitFlags.LOGOUT, "Instalando o DaVinci Resolve")
        self.mostrar()

    def _chamar(self, args, parte, feito):
        ped = N.Pedido(args, lambda n, t: self._na_tela(self._andar, parte + (100 - parte) * n / 100, t), None)

        def fim(erro, avisos):
            if args[0] == "instalar":
                N.limpar_temporarios()
            self._na_tela(self._terminou, erro, avisos, feito, ped.registro)
        ped.ao_fim = fim
        self.pedido = ped
        ped.iniciar()

    def pedir(self, args, texto):
        if not self._ocupado:
            self._comecar(texto)
            self.b_parar.set_sensitive(False)
            self._chamar(args, 0, {"placa": "Tudo conferido", "voltar": "A versão anterior voltou", "apagar-anterior": "Versão anterior apagada",
                                   "remover": "O DaVinci Resolve foi removido"}[args[0]])

    def _andar(self, p, texto):
        self.barra.set_fraction(max(0, min(p / 100, 1)))
        self.l_pct.set_text(f"{int(p)}%")
        self.l_anda.set_text(texto)
        if p >= 96:
            self.b_parar.set_sensitive(False)

    def _terminou(self, erro, avisos, feito, registro=""):
        self._ocupado, self.pedido, self.registro = False, None, registro
        if self._inibido:
            self.get_application().uninhibit(self._inibido)
            self._inibido = 0
        self.est = N.estado()
        if self._fechar_depois:
            self.destroy()
            return
        self.i_fim.set_from_icon_name("dialog-warning-symbolic" if erro else "object-select-symbolic", Gtk.IconSize.MENU)
        self.i_fim.set_pixel_size(18)
        so(self.i_fim, ("ok", "aviso", "erro"), "erro" if erro else "aviso" if avisos else "ok")
        self.l_fim.set_text("Não terminou" if erro else feito)
        self.l_fim_s.set_text(erro or " ".join(avisos))
        self.l_fim_s.set_visible(bool(self.l_fim_s.get_text()))
        self.b_detalhes.set_visible(bool(erro and registro.strip()))
        self.b_abrir.set_visible(not erro and self.est["instalado"])
        self.c_fim.show()
        if not erro and self.est["instalado"] and self.pac:
            self.pac = None
        self._em_fundo(lambda: (lambda s: self._na_tela(lambda: (setattr(self, "sit_placa", s), self.mostrar())))(N.placa()))
        self.mostrar()
        if not self.is_active():
            n = Gio.Notification.new("Não terminou" if erro else feito)
            n.set_body(erro or " ".join(avisos) or NOME)
            self.get_application().send_notification("fim", n)

    def parar(self):
        self._cancelar.set()
        self.b_parar.set_sensitive(False)
        self.l_anda.set_text("Parando…")
        if self.pedido:
            self.pedido.parar()

    def abrir(self):
        try:
            N.abrir_resolve()
        except (N.Erro, GLib.Error) as e:
            self.avisar("O DaVinci não abriu", str(e))

    def voltar(self):
        if self.confirmar("Voltar à versão anterior?", "A versão atual será apagada. Feche o DaVinci antes.", "Voltar"):
            self.pedir(["voltar"], "Voltando à versão anterior")

    def apagar(self):
        if self.confirmar("Apagar a versão anterior?", "Depois não dá mais para voltar a ela.", "Apagar"):
            self.pedir(["apagar-anterior"], "Apagando a versão anterior")

    def remover(self):
        extra = " A versão anterior guardada também será apagada." if self.est["anterior"] else ""
        if self.confirmar("Remover o DaVinci Resolve?", "Seus projetos, LUTs, plug-ins e licença ficam." + extra, "Remover"):
            self.pedir(["remover"], "Removendo o DaVinci Resolve")

    # ------------------------------------------------ diálogos
    def _caixa(self, tipo, titulo, texto, *botoes):
        d = cl(Gtk.MessageDialog(transient_for=self, modal=True, message_type=tipo, text=titulo, secondary_text=texto), "gd")
        for t, r in botoes:
            d.add_button(t, r)
        self.dialogo = d
        r = d.run()
        d.destroy()
        self.dialogo = None
        return r

    def confirmar(self, titulo, texto, sim):
        return self._caixa(Gtk.MessageType.QUESTION, titulo, texto, ("Cancelar", Gtk.ResponseType.CANCEL), (sim, Gtk.ResponseType.OK)) == Gtk.ResponseType.OK

    def avisar(self, titulo, texto):
        self._caixa(Gtk.MessageType.INFO, titulo, texto, ("Fechar", Gtk.ResponseType.CLOSE))

    def detalhes(self):
        if self._caixa(Gtk.MessageType.INFO, "Detalhes da falha", self.registro[-1500:], ("Copiar tudo", Gtk.ResponseType.APPLY),
                       ("Fechar", Gtk.ResponseType.CLOSE)) == Gtk.ResponseType.APPLY:
            Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(self.registro, -1)

    def _fechar(self, *_):
        if not self._ocupado:
            return False
        if self.confirmar("Parar e fechar?", "A operação em andamento será desfeita. Na etapa final, ela termina antes de fechar.", "Parar e fechar"):
            if not self._ocupado:
                return False
            self._fechar_depois = True
            self.parar()
        return True


class Aplicacao(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_OPEN)
        self.janela = None

    def do_activate(self):
        if not self.janela or self.janela._morta:
            self.janela = Janela(self)
        self.janela.present()

    def do_open(self, arquivos, _n, _d):
        self.do_activate()
        if arquivos and arquivos[0].get_path():
            self.janela.usar(arquivos[0].get_path())
