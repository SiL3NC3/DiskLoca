# DiskLoca 0.1.0
CHRIST IN CODE – KISS.
Debian 13 / Python / PySide6. Offline-Datenträgerkatalog ohne SQLite.

```bash
./scripts/install.sh
./scripts/run.sh
```
Falls Python-venv fehlt: `sudo apt install python3-venv`. lsblk wird benötigt.
Kataloge: `$XDG_DATA_HOME/diskloca/catalogs` (Standard ~/.local/share).
Nur eingehängte Partitionen werden gescannt. Keine Symlink-Verfolgung.
Suche über alle Kataloge, maximal 10.000 Treffer. Scanfehler werden gezählt.
0.1: vollständige Pfade statt deduplizierter Namen, linearer mmap-Scan, ein aktiver Job; keine Baumansicht, kein inkrementeller Scan. GUI noch nicht praktisch geprüft.
