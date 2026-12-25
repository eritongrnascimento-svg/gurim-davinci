#!/bin/bash
# Testa a janela real num monitor falso, com ajudante de mentira. Uso: tela.sh [claro|escuro]
cd "$(dirname "$0")" || exit 1
A="$PWD"; T="$(mktemp -d)"; mkdir -p "$T/cfg" "$T/Baixados" "$T/run" "$T/vindo" "$A/imagens"; chmod 700 "$T/run"
printf 'XDG_DOWNLOAD_DIR="%s"\n' "$T/Baixados" > "$T/cfg/user-dirs.dirs"
python3 -B - "$T/vindo" <<'P' || exit 1
import sys; sys.path.insert(0, "."); import fabricar
fabricar.fabricar(sys.argv[1], "3.1", zipado=True)
P
export XDG_RUNTIME_DIR="$T/run"
broadwayd -a 127.0.0.1 -p 8098 :98 >/dev/null 2>&1 & B=$!; sleep 1
R=0
for t in ${1:-escuro claro}; do
  rm -f "$T/Baixados"/*
  GIO_USE_VFS=local NO_AT_BRIDGE=1 GDK_BACKEND=broadway BROADWAY_DISPLAY=:98 XDG_CONFIG_HOME="$T/cfg" XDG_CACHE_HOME="$T/cache" GURIM_TEMA=$t GSETTINGS_BACKEND=memory \
    timeout 120 dbus-run-session -- python3 -B tela.py "$A/imagens" "$T/vindo" "$T/Baixados" 2>"$T/erro.txt" || R=1
  grep -v "dconf\|^$\|Broadway" "$T/erro.txt" | tail -15
done
kill $B; rm -rf "$T"; exit $R
