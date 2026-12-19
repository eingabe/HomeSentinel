<p align="center"><img src="custom_components/homesentinel/icon.png" width="104" alt="HomeSentinel"></p>

# HomeSentinel · Bluetooth für Home Assistant

[Deutsch](README.de.md) · [English](README.en.md) · [Download v0.9.1](../../releases/tag/v0.9.1)

## Deutsch

Welche Bluetooth-Geräte empfängt Home Assistant gerade? Welcher Scanner hat ein Gerät zuletzt gesehen? HomeSentinel beantwortet diese Fragen in einem eigenen Dashboard. Die Integration nutzt vorhandene Bluetooth-Low-Energy-Scanner und Proxys und speichert die Daten lokal in SQLite.

- **Live-Ansicht und Verlauf** mit eigenen Gerätenamen, Kategorien und zusammengefassten Besuchen
- **Karten** mit Scannerpositionen, Geräteetiketten, Heatmap und zeitlicher Wiedergabe
- **Automatisierungen** mit individuellen Signalgrenzen, Wiederholungssperre und Betriebsmodi
- **Datenverwaltung** mit einstellbaren Aufbewahrungsfristen und Export von Profilen und Karten

[Deutsche Anleitung für Installation, Update und Automatisierungen](README.de.md)

## English

Which Bluetooth devices can Home Assistant hear right now? Which scanner last detected a device? HomeSentinel brings those answers together in a dedicated dashboard. It uses existing Bluetooth Low Energy scanners and proxies and stores observations locally in SQLite.

- **Live view and history** with custom names, categories and grouped visits
- **Maps** with scanner locations, device labels, heatmaps and timeline playback
- **Automations** with per-scanner signal thresholds, event cooldowns and selectable modes
- **Data controls** with configurable retention and export of profiles and maps

[English installation, upgrade and automation guide](README.en.md)

## 0.9.1 · Vorabversion / Pre-release

Zielversion ist Home Assistant Core 2026.12.2. Die Installation erfolgt manuell. Empfangsstärken liefern nur grobe Entfernungsschätzungen. Wechselnde Adressen können mehrere Einträge für dasselbe Gerät erzeugen.

Targets Home Assistant Core 2026.12.2. Install manually. Signal strength provides only rough distance estimates. A single device may appear under several rotating addresses.
