#!/bin/sh
# Startet einen kleinen lokalen Webserver, der Live und Dev auf DERSELBEN Adresse
# unter getrennten Pfaden ausliefert (genau wie GitHub Pages):
#   http://localhost:8765/bautagebuch/      (Live-Stand)
#   http://localhost:8765/bautagebuch-dev/  (Dev-Stand)
# Aufruf: serve.sh <Ordner-Live> <Ordner-Dev>
set -e
S=$(mktemp -d); ln -s "$(cd "$1" && pwd)" "$S/bautagebuch"; ln -s "$(cd "$2" && pwd)" "$S/bautagebuch-dev"
cd "$S" && exec python3 -m http.server 8765 --bind 127.0.0.1
