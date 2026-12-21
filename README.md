<p align="center"><img src="custom_components/homesentinel/icon.png" width="104" alt="HomeSentinel"></p>

# HomeSentinel · Bluetooth für Home Assistant

[Deutsch](README.de.md) · [English](README.en.md) · [Download v0.12.1](https://github.com/eingabe/HomeSentinel/releases/tag/v0.12.1)

[![HomeSentinel im Marketplace öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=eingabe&repository=HomeSentinel&category=integration) [![HomeSentinel in Home Assistant einrichten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homesentinel)

**DE** · Im Marketplace oder in HACS herunterladen → Home Assistant neu starten → Integration hinzufügen. [Anleitung](README.de.md#schnellinstallation)

**EN** · Download in Marketplace or HACS → Restart Home Assistant → Add the integration. [Instructions](README.en.md#quick-installation)

## Deutsch

**0.12.1** · Eintägige Lernphasen holen kurze Empfangslücken automatisch nach. Reguläre Meldungen starten wieder zum geplanten Zeitpunkt.

Welche Bluetooth-Geräte empfängt Home Assistant gerade? Welcher Scanner hat ein Gerät zuletzt gesehen? HomeSentinel beantwortet diese Fragen in einem eigenen Dashboard. Die Integration nutzt vorhandene Bluetooth-Low-Energy-Scanner und Proxys und speichert die Daten lokal in SQLite.

- **Live-Ansicht und Verlauf** mit eigenen Gerätenamen, Kategorien und zusammengefassten Besuchen
- **Karten** mit Scannerpositionen, Geräteetiketten, Heatmap und zeitlicher Wiedergabe
- **Automatisierungen** mit individuellen Signalgrenzen, Wiederholungssperre und Betriebsmodi
- **Datenverwaltung** mit einstellbaren Aufbewahrungsfristen und Export von Profilen und Karten

[Deutsche Anleitung für Installation, Update und Automatisierungen](README.de.md)

## English

**0.12.1** · One-day learning sessions automatically make up short gaps. Regular alerts resume on schedule.

Which Bluetooth devices can Home Assistant hear right now? Which scanner last detected a device? HomeSentinel brings those answers together in a dedicated dashboard. It uses existing Bluetooth Low Energy scanners and proxies and stores observations locally in SQLite.

- **Live view and history** with custom names, categories and grouped visits
- **Maps** with scanner locations, device labels, heatmaps and timeline playback
- **Automations** with per-scanner signal thresholds, event cooldowns and selectable modes
- **Data controls** with configurable retention and export of profiles and maps

[English installation, upgrade and automation guide](README.en.md)

## [Aktuelle Version / Latest release](https://github.com/eingabe/HomeSentinel/releases/latest)

Zielversion ist Home Assistant Core 2026.12.2. [Manueller ZIP-Download](https://github.com/eingabe/HomeSentinel/releases/download/v0.12.1/HomeSentinel-0.12.1.zip). Empfangsstärken liefern nur grobe Entfernungsschätzungen. Wechselnde Adressen können mehrere Einträge für dasselbe Gerät erzeugen.

Targets Home Assistant Core 2026.12.2. [Manual ZIP download](https://github.com/eingabe/HomeSentinel/releases/download/v0.12.1/HomeSentinel-0.12.1.zip). Signal strength provides only rough distance estimates. A single device may appear under several rotating addresses.
