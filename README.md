# Notelift – Website

Website zu Notelift, der iPhone-App, die Termine und Erinnerungen aus Fotos von Briefen,
Rechnungen und Aushängen vorschlägt. In den Kalender kommt nur, was du bestätigst.

- Die Seiten liegen in `docs/`: reines HTML, CSS und ein kleines Skript, ohne Build, ohne
  Abhängigkeiten, ohne Cookies und ohne Anfragen an fremde Server.
- Lokal ansehen: `python3 -m http.server 4321 --bind 127.0.0.1 --directory docs`
- `tools/build-images.py` erzeugt die Bilder in `docs/assets/img/` aus den Markenquellen.

Die Wortmarke ist aus Inter (SIL Open Font License 1.1) als Pfade gesetzt. Logo, Bilder und
Texte © 2026 Luis Mahlau.
