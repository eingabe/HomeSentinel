# HomeSentinel · Stand 0.12.1

## Lokal umgesetzt

- Bluetooth-Empfang mit HA-Scannern, Ausschlüssen, individuellen Grenzen, Signalglättung, Ausfallbehandlung und Betriebsmodi
- Besuchskompression, Geräteprofile, Lernphase, Ereignisse und Tagesstatistik
- Karten, Maßstab, Empfangsringe, Heatmap und zeitliche Wiedergabe
- HA-Sensoren, optionale Gerätesensoren, Modusauswahl und Lovelace-Karte
- Lokale Datenspeicherung, Übernahme von Schema 2, Aufbewahrung, Export, Import und Diagnose
- Deutsche und englische Oberfläche und Handbücher, lokales Git-Repository und CI-Konfiguration

## Abnahme auf echter Hardware

- Durchgängiger Betrieb mit zwölf gemischten Scannern, Ausfall und Wiederanmeldung eines Proxys
- Vergleich der gemeldeten Signalwerte mit Kalibrierung an bekannten Positionen
- Neustart, Profilpflege, Berechtigungen, Speicherbedarf über mehrere Tage, HA-App und Dashboard-Ressourcen
- HACS-Validierung und Lizenzentscheidung

## Später

Optionales WLAN-Modul erst nach Abnahme des Bluetooth-Betriebs.

## Kartenupdate 0.9.2
- Geräteetiketten, Kategorie- und Ansichtsfilter, klickbare Liste, Live-Ansicht und Wiedergabe
- Optionale Positionsschätzung für eigene Geräte. Geometrie und Rückfall auf Empfangsanzeige lokal geprüft.

## 0.10.0
- Lernphasen mit Pausen, Vergleich, Empfangszeiten und Mehrfachzuordnung
- Nachladbare Historie, Stundenstatistik über gespeicherte Besuche und getrennte Aufbewahrungsfristen
- Schema 5 und Übernahme alter Lernzähler aus 0.9.2 lokal getestet.

## 0.11.0
- Scanner direkt im Panel verwalten, Schwellwerte und Kalibrierung gesammelt speichern. HA-Optionsdialog wieder separat erreichbar.

## 0.12.0
- Zeitraumabfrage für vollständige Aufenthalte mit Geräteübersicht, Einzelzeiten und Export.

## 0.12.1
- Kurze Empfangslücken bei eintägigen Lernphasen nachholen und Pausen vollständig aus der Beobachtungszeit ausnehmen ([#1](https://github.com/eingabe/HomeSentinel/issues/1)).
