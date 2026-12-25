"""Cria um pacote de mentira com o mesmo formato do instalador do DaVinci Resolve, para testar sem o programa verdadeiro.
Uso: fabricar.py PASTA VERSAO [normal|absoluto|fora|especial|incompleto|setuid]"""
import io
import os
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile

ATALHOS = ("DaVinciResolve", "DaVinciControlPanelsSetup", "DaVinciResolveCaptureLogs", "blackmagicraw-player", "blackmagicraw-speedtest")


def arvore(d, versao, defeito):
    def por(c, t="x\n", m=0o644):
        os.makedirs(os.path.dirname(f"{d}/{c}"), exist_ok=True)
        with open(f"{d}/{c}", "w") as f:
            f.write(t)
        os.chmod(f"{d}/{c}", m)
    por("bin/resolve", f"#!/bin/sh\necho falso {versao}\nsleep ${{1:-0}}\n", 0o4777 if defeito == "setuid" else 0o777)
    por("AppRun", "#!/bin/sh\ntouch /tmp/EXECUTOU-O-PACOTE\n", 0o755)
    por("docs/License.html", "<html><style>p{}</style><p>Contrato de teste.</p>" + "<p>Cláusula de teste, sem valor.</p>" * 60 + "</html>")
    por("docs/ReadMe.html", f"<p>About DaVinci Resolve {versao}</p>")
    por("LUT/Fabrica/base.cube", f"lut {versao}\n")
    por("libs/libexemplo.so.1")
    os.symlink("libexemplo.so.1", f"{d}/libs/libexemplo.so")
    if versao == "2.0":
        por("libs/so-na-antiga.so")
    for a in ATALHOS:
        por(f"share/{a}.desktop", "[Desktop Entry]\nVersion=1.0\nType=Application\nName=x\nName[de]=y\nExec=RESOLVE_INSTALL_LOCATION/bin/resolve %u\n"
                                  "Icon=RESOLVE_INSTALL_LOCATION/graphics/DV_Resolve.png\nStartupNotify=true\n")
    for x in ("resolve", "blackmagicraw"):
        por(f"share/{x}.xml", '<?xml version="1.0"?>\n<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">'
                              f'<mime-type type="application/x-{x}teste"><glob pattern="*.{x}teste"/></mime-type></mime-info>\n')
    for g in ("DV_ResolveBin.png", "DV_ResolveProj.png", "blackmagicraw-player_48x48_apps.png"):
        por(f"graphics/{g}")
    os.makedirs(f"{d}/share/panels")
    with tarfile.open(f"{d}/share/panels/dvpanel-framework-linux-x86_64.tgz", "w:gz") as t:
        for n in ("libDaVinciPanelAPI.so", "lib/libusb-1.0.so.0", "../../etc/fora"):
            i = tarfile.TarInfo(n)
            i.size = 3
            t.addfile(i, io.BytesIO(b"abc"))
    if defeito == "absoluto":
        os.symlink("/etc/passwd", f"{d}/libs/mal.so")
    if defeito == "fora":
        os.symlink("../../../etc/passwd", f"{d}/libs/mal.so")
    if defeito == "especial":
        os.mkfifo(f"{d}/libs/mal")
    if defeito == "incompleto":
        os.unlink(f"{d}/docs/License.html")
    with open(f"{d}/peso", "wb") as f:
        f.write(os.urandom(40 << 20 if defeito == "normal" else 1 << 20))
    nomes = [os.path.relpath(os.path.join(r, n), d) for r, ds, fs in os.walk(d) for n in ds + fs]
    por("filelist.txt", "\n".join("./" + n for n in sorted(nomes) + ["filelist.txt"]) + "\n")


def fabricar(pasta, versao, defeito="normal", zipado=False):
    nome = f"DaVinci_Resolve_{versao}_Linux"
    with tempfile.TemporaryDirectory(dir=pasta) as t:
        os.mkdir(t + "/a")
        arvore(t + "/a", versao, defeito)
        subprocess.run(["mksquashfs", t + "/a", t + "/s", "-quiet", "-no-progress", "-comp", "gzip", "-all-root"], check=True)
        cab = bytearray(4096)
        cab[:8] = b"\x7fELF\x02\x01\x01\x00"
        struct.pack_into("<HH", cab, 16, 2, 62)
        struct.pack_into("<Q", cab, 40, 4096 - 64)
        struct.pack_into("<HHH", cab, 58, 64, 1, 0)
        run = f"{pasta}/{nome}.run"
        with open(run, "wb") as f, open(t + "/s", "rb") as s:
            f.write(cab + s.read())
    if zipado:
        with zipfile.ZipFile(f"{pasta}/{nome}.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            z.write(run, nome + ".run")
        return f"{pasta}/{nome}.zip"
    return run


if __name__ == "__main__":
    print(fabricar(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "normal"))
