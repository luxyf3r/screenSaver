#!/bin/sh
# Lanzador de Enjambre. Sin argumentos abre los ajustes; «./enjambre.sh ver» lo muestra ya.
cd "$(dirname "$(readlink -f "$0")")" && exec /usr/bin/python3 -m enjambre "$@"
