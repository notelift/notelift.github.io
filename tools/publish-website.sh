#!/bin/bash
# Veröffentlicht die Website unter https://notelift.github.io/ (GitHub Pages).
#
# Voraussetzung: Die GitHub-Organisation "notelift" und darin das leere
# Repository "notelift.github.io" (ohne README, Lizenz oder .gitignore) sind
# angelegt, und git auf diesem Mac darf dorthin pushen.
#
# Aufruf aus einem beliebigen Ordner:
#   tools/publish-website.sh           Probelauf: prüft alles, ändert nichts
#   tools/publish-website.sh --apply   setzt origin und pusht main
#
# Das Skript pusht nie mit --force. Hat das Ziel-Repository schon eine andere
# Geschichte, lehnt git den Push ab; dann zuerst nachsehen, was dort liegt.
set -euo pipefail

REMOTE_URL="https://github.com/notelift/notelift.github.io.git"
SITE="https://notelift.github.io"
BRANCH="main"

APPLY=0
case "${1:-}" in
  "") ;;
  --apply) APPLY=1 ;;
  -h|--help)
    sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
    exit 0 ;;
  *) echo "Unbekannte Option: $1 (erlaubt: --apply)" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo "Zu viele Argumente." >&2; exit 2; }

cd "$(dirname "$0")/.."
REPO="$(pwd -P)"

fail() { echo "Abbruch: $*" >&2; exit 1; }

echo "Website-Repository: $REPO"
[[ "$(git rev-parse --show-toplevel 2>/dev/null)" == "$REPO" ]] \
  || fail "$REPO ist nicht die Wurzel eines Git-Repositorys."

# 1. Branch und sauberer Stand (auch keine unversionierten Dateien).
current="$(git symbolic-ref --quiet --short HEAD || true)"
[[ "$current" == "$BRANCH" ]] || fail "aktueller Branch ist '${current:-(losgelöst)}', erwartet '$BRANCH'."
if [[ -n "$(git status --porcelain)" ]]; then
  git status --short >&2
  fail "Arbeitsbaum nicht sauber. Erst committen oder aufräumen."
fi
echo "  Branch $BRANCH, Arbeitsbaum sauber, HEAD $(git rev-parse --short HEAD)"

# 2. Inhalt, den GitHub Pages aus /docs ausliefert.
for file in docs/index.html docs/404.html docs/.nojekyll docs/datenschutz.html \
            docs/nutzungsbedingungen.html docs/impressum.html docs/kontakt.html; do
  [[ -e "$file" ]] || fail "$file fehlt."
done
# Platzhalter und Entwurfsvermerke dürfen nicht live gehen.
MARKERS='class="ph"|callout--todo|\[PRÜFEN|\[REVIEW|TT\.MM\.JJJJ|NICHT VERÖFFENTLICHEN|\(Entwurf\)'
flagged="$(grep -lE "$MARKERS" docs/*.html || true)"
if [[ -n "$flagged" ]]; then
  echo "$flagged" >&2
  fail "Seiten tragen noch Platzhalter oder Entwurfsvermerke."
fi
# Kanonische Adressen müssen auf die Organisationsseite zeigen.
canonicals="$(grep -hoE '<link rel="canonical" href="[^"]*"' docs/*.html || true)"
[[ -n "$canonicals" ]] || fail "keine canonical-Angaben in docs/*.html gefunden."
foreign="$(grep -v "href=\"$SITE/" <<<"$canonicals" || true)"
if [[ -n "$foreign" ]]; then
  echo "$foreign" >&2
  fail "canonical zeigt nicht überall auf $SITE/."
fi
echo "  docs/ vollständig, ohne Platzhalter, canonical auf $SITE/"

# 3. Remote origin.
old_url="$(git remote get-url origin 2>/dev/null || true)"
if [[ -z "$old_url" ]]; then
  remote_action="git remote add origin $REMOTE_URL"
elif [[ "$old_url" == "$REMOTE_URL" ]]; then
  remote_action=""
else
  remote_action="git remote set-url origin $REMOTE_URL   (bisher: $old_url)"
fi
echo "  origin: ${old_url:-(nicht gesetzt)} -> $REMOTE_URL"

echo
echo "Commits, die gepusht werden:"
git log --oneline "$BRANCH" | sed 's/^/  /'

echo
if [[ "$APPLY" -eq 0 ]]; then
  echo "Probelauf, nichts geändert. Mit --apply würde ausgeführt:"
  [[ -n "$remote_action" ]] && echo "  $remote_action"
  echo "  git push -u origin $BRANCH"
  echo
  echo "Danach die GitHub-Pages-Einstellungen wie unten setzen."
else
  if [[ -z "$old_url" ]]; then
    git remote add origin "$REMOTE_URL"
  elif [[ "$old_url" != "$REMOTE_URL" ]]; then
    git remote set-url origin "$REMOTE_URL"
  fi
  echo "▸ git push -u origin $BRANCH"
  git push -u origin "$BRANCH"
  echo "✔ $BRANCH nach $REMOTE_URL gepusht."
fi

cat <<EOF

GitHub Pages einstellen (github.com/notelift/notelift.github.io → Settings → Pages):
  Build and deployment → Source:  Deploy from a branch
  Branch:                          $BRANCH
  Folder:                          /docs
  → Save. Danach „Enforce HTTPS“ einschalten, sobald GitHub es anbietet.
  Den ersten Lauf unter Actions → „pages build and deployment“ abwarten.

Danach prüfen (jede Adresse lädt ohne Fehler, Seiten ohne Platzhalter):
  $SITE/
  $SITE/funktionen.html
  $SITE/datenschutz-in-der-app.html
  $SITE/faq.html
  $SITE/kontakt.html
  $SITE/datenschutz.html        und  $SITE/datenschutz.html#en
  $SITE/nutzungsbedingungen.html  und  $SITE/nutzungsbedingungen.html#en
  $SITE/impressum.html
  $SITE/sitemap.xml
  $SITE/robots.txt
  $SITE/gibt-es-nicht           (muss die eigene 404-Seite mit Stil und Bildern zeigen)
  $SITE/README.md               (muss 404 liefern: nur docs/ wird ausgeliefert)
EOF
