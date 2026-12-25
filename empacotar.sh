#!/usr/bin/env bash
# Gera dist/gurim-davinci_VERSAO_all.deb. O mesmo código gera sempre o mesmo arquivo, byte a byte.
set -euo pipefail
umask 022
cd "$(dirname "${BASH_SOURCE[0]}")"
nome=gurim-davinci
versao=$(sed -n 's/^Version: //p' empacotamento/control)
grep -q "VERSAO, APP_ID = \"Gurim DaVinci\", \"$versao\"," fonte/usr/lib/$nome/janela.py || { echo "versão da janela diferente do pacote"; exit 1; }
SOURCE_DATE_EPOCH=$(date -d "$(sed -n 's/^ -- .*>  //p' empacotamento/changelog | head -1)" +%s)
export SOURCE_DATE_EPOCH
mkdir -p dist
p=$(mktemp -d "dist/.$nome.XXXXXX")
trap 'rm -rf -- "$p"' EXIT
(cd fonte && find . -type f ! -path '*/__pycache__/*' -print0) | while IFS= read -r -d '' a; do
    case $a in ./usr/bin/*|./usr/libexec/*) m=755 ;; *) m=644 ;; esac
    install -Dm$m "fonte/$a" "$p/$a"
done
d="$p/usr/share/doc/$nome"
install -Dm644 empacotamento/copyright "$d/copyright"
gzip -9n -c empacotamento/changelog > "$d/changelog.gz"
gzip -9n -c empacotamento/$nome.1 | install -Dm644 /dev/stdin "$p/usr/share/man/man1/$nome.1.gz"
install -Dm644 empacotamento/control "$p/DEBIAN/control"
printf 'Installed-Size: %s\n' "$(find "$p/usr" -type f -printf '%s\n' | awk '{s+=int(($1+1023)/1024)} END{print s}')" > "$p/t"
sed -i "/^Architecture:/r $p/t" "$p/DEBIAN/control"
rm "$p/t"
(cd "$p" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum) > "$p/DEBIAN/md5sums"
chmod 644 "$p/DEBIAN/md5sums"
chmod 755 "$p"
find "$p" -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +
dpkg-deb --root-owner-group -Zxz --build "$p" "dist/${nome}_${versao}_all.deb" >/dev/null
sha256sum "dist/${nome}_${versao}_all.deb"
