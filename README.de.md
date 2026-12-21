# HomeSentinel 0.12.1 · Bluetooth

[English guide](README.en.md) · [Teststand](ROADMAP.md)

HomeSentinel bündelt BLE-Sichtungen aus Home Assistant. Die Daten bleiben lokal. Die Integration benötigt weder einen Cloud-Zugang noch eine neue ESPHome-Firmware. Wechselnde Adressen, Empfangslücken und Reflexionen begrenzen die Aussagekraft. Ein Funksignal belegt weder die Identität noch den genauen Aufenthaltsort einer Person.

## Schnellinstallation

1. **HomeSentinel herunterladen.** Den ersten Button anklicken, die eigene Home-Assistant-Adresse bei Bedarf bestätigen und im Marketplace oder in HACS den Download starten.
2. **Home Assistant neu starten.** Warten, bis die Oberfläche wieder erreichbar ist.
3. **HomeSentinel einrichten.** Den zweiten Button anklicken und den Dialog bestätigen. Bei einem Update entfällt dieser Schritt.

[![HomeSentinel im Marketplace öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=eingabe&repository=HomeSentinel&category=integration) [![HomeSentinel in Home Assistant einrichten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=homesentinel)

**Repository nicht gefunden?** Als benutzerdefiniertes Repository `https://github.com/eingabe/HomeSentinel` mit dem Typ **Integration** hinzufügen. Alternativ die [ZIP-Datei herunterladen](https://github.com/eingabe/HomeSentinel/releases/download/v0.12.1/HomeSentinel-0.12.1.zip) und manuell installieren.

## Installation und Update ab 0.2.2

1. **Vor dem Update Home Assistant sichern.** Die Datei `/config/homesentinel.sqlite3` muss in der Sicherung enthalten sein. Für eine separate Dateikopie Home Assistant vorher stoppen. Bei Verwendung der HA-Backup-Funktion die Sicherung außerhalb der VM aufbewahren.
2. ZIP entpacken. Nur den enthaltenen Ordner `custom_components/homesentinel` mit allen Dateien und Unterordnern nach `/config/custom_components/homesentinel` kopieren. Der Pfad zur Datei muss `/config/custom_components/homesentinel/manifest.json` lauten. Keine weiteren Integrationen ersetzen. Die Datenbank im übergeordneten Konfigurationsverzeichnis bleibt liegen.
3. Home Assistant vollständig neu starten. Browser mit Strg + F5 neu laden. In der App gegebenenfalls den Frontend-Cache leeren. Die vorhandene Integration eingerichtet lassen. Es ist kein Zwischenupdate nötig.
4. Bestehende Profile und Besuche werden weiterverwendet. Das Datenbankschema wird auf Version 5 erweitert. Signale und Ereignisse aus der Zeit vor dem Update lassen sich nicht nachträglich rekonstruieren.
5. Als Administrator `/homesentinel` öffnen. Bei einem Fehler in den HA-Protokollen nach homesentinel suchen. Für eine Rückkehr zu 0.2.2 das Backup einschließlich Datenbank und Integrationsdateien gemeinsam wiederherstellen.

Bei Neuinstallation nach dem Neustart unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** HomeSentinel wählen. Zielstand ist Home Assistant Core 2026.12.2 mit eingerichteter Bluetooth-Integration. Die ZIP ist zur manuellen Installation bestimmt.

## Erster Rundgang

- **Übersicht** zeigt die letzten 500 Besuche. Standardmäßig ist nur der jüngste Besuch pro Adresse sichtbar. Zum Vergleichen den Haken entfernen. Nach Text, Zustand, Kategorie, Scanner und gemeldetem Adresstyp filtern. Historische Besuche zeigen die letzte Quelle. Das Live-Signal kann gleichzeitig von mehreren Scannern kommen.
- **Geräte** enthält auch ältere Adressen mit Besuch oder Profil. Details zeigt ersten und letzten Empfang, Ende des vorherigen Besuchs, Dauer, bestätigten Scanner, letzte Wechsel und zunächst 1.000 Besuche mit der Möglichkeit, ältere nachzuladen. Ein Profil gilt für genau eine Empfangsadresse. Eigener Name und Beschreibung lassen sich leeren. Mit Kategorie Unbekannt löscht das die Zuordnung.
- **Ereignisse** zeigt zunächst 500 Einträge. Ältere Einträge lassen sich nachladen. Das Protokoll kann auch stumm erfasste Ereignisse enthalten. JSON exportiert die gefilterte Auswahl. Beim Teilen eines Exports auf private Daten achten.
- **Statistik** enthält Besuchszeiten, Scannerstatus, Adresszahlen, Tageswerte und Export. Die Tageswerte zählen Meldungen je Scanner, auch wenn mehrere dasselbe Gerät hören.
- **Lernphase** zeigt Meldungen, Besuche, Empfangsdauer und Vergleichswerte. Siehe die Anleitung unten.
- **Daten** zeigt Dateigröße, Export, Import und Komprimierung. Exportiert werden Profile, Optionen und Karten. Der Import führt Profile nach Adresse zusammen und ersetzt die Karten. Die Optionen sind separat wählbar. Kürzere Aufbewahrung kann sofort Daten löschen. Für die vollständige Historie ist ein HA-Backup erforderlich.

## Einstellungen und Kalibrierung

Unter **Geräte & Dienste → HomeSentinel → Konfigurieren** sind die allgemeinen Einstellungen, Scanner und erweiterten Werte getrennt. Das Ausblenden des Seitenleisteneintrags gilt für die Installation. Das Panel bleibt für Administratoren über den Optionsdialog und den direkten Pfad erreichbar.

| Einstellung | Vorgabe | Wirkung |
|---|---:|---|
| Erfassungsgrenze | −90 dBm | Schwächere Signale werden verworfen |
| Meldeschwelle | −70 dBm | Beim Erreichen und Unterschreiten entstehen getrennte Ereignisse |
| Adapter verlassen | 60 s | Zeit seit dem letzten Empfang am Scanner, begrenzt auf die globale Offline-Zeit |
| Gerät offline | 120 s | Seit der letzten Sichtung an allen eingeschlossenen Scannern |
| Neuer Besuch | 1.800 s | Kürzere Lücken werden in der Besuchsspanne zusammengefasst |
| Wechsel | 5 dB / 15 s | Vorsprung und Bestätigungszeit des neuen Scanners |
| Mindestanwesenheit | 300 s | Erfordert entsprechend lange Folgesichtungen |
| Wiederkehr | 24 h | Benötigt einen noch gespeicherten vorherigen Besuch |
| Ausfallverzögerung | 30 s | Fehlender Scanner vor Ausfallmeldung |
| Wiederholungssperre | 300 s | Je Adresse, Quelle und Ereignistyp bei Geräteereignissen |
| Glättung | 10 s | Größere Werte dämpfen kurze Schwankungen |
| Lernphase | 7 Tage | Automatische Rückkehr zu Normal nach Ablauf |

Einzelne Scanner können Erfassungsgrenze und Meldeschwelle unabhängig übernehmen oder überschreiben. Für ein abweichendes Limit den jeweiligen Standardschalter deaktivieren. Signaländerungen in Nacht und Abwesend werden zur Meldeschwelle addiert. Beide Änderungen stehen anfangs auf 0 dB. Die Meldeschwelle sollte oberhalb der Erfassungsgrenze liegen.

Für die Kalibrierung ein eigenes Gerät in einem Meter Entfernung messen. Pro Scanner lassen sich Referenzsignal, Korrektur, Glättung und Dämpfungsfaktor setzen. Vorgaben sind −59 dBm, 0 dB Korrektur und Faktor 2. Die Schätzung folgt dem logarithmischen Ausbreitungsmodell. Abweichende Sendeleistungen können den angezeigten Abstand stark verfälschen.

## Grundstückskarten

1. Unter Karten eine lokale PNG-, JPG-, WebP- oder SVG-Datei auswählen. Das Bild wird im Browser als Rastergrafik gespeichert. Name und Gesamtbreite in Metern eingeben. Bis zu zwölf Karten, zusammen maximal 6 MB kodierte Kartendaten.
2. Für den Maßstab zwei bekannte Punkte anklicken und den Abstand in Metern angeben. Bearbeiten aktivieren. Scanner auswählen, auf die Karte tippen oder einen vorhandenen Punkt verschieben. Danach **Speichern**. Nur gespeicherte Karten sind auf anderen Geräten sichtbar.
3. Live, Status, Heatmap oder Wiedergabe auswählen. Für Distanzringe eine Adresse auswählen. Gestrichelte Ringe veranschaulichen eine Änderung um ±6 dB. Das ist kein statistisches Vertrauensintervall. Die Heatmap zeigt Empfangsaktivität am Scanner. Die Richtung lässt sich aus einem RSSI-Wert nicht ableiten.
4. Für den Rückblick eine Zeitspanne laden und den Regler oder die Wiedergabe mit 1×, 5×, 10× oder 60× nutzen. Bei mehr als 20.000 Messintervallen einen kürzeren Zeitraum oder eine einzelne Adresse wählen. Die Wiedergabe verwendet die aktuelle Kalibrierung und Zeitauflösung.

## Betriebsmodi und Automatisierungen

Die Modusauswahl ist auch eine HA-Select-Entität. Die internen Werte sind `normal`, `away`, `night`, `learning`, `maintenance` und `disabled`. Wartung und Lernphase erfassen weiter. Reguläre Meldungen pausieren während der Wartung und bis zum geplanten Ende der Lernphase. Deaktiviert stoppt die Erfassung. Ignorierte Profile erzeugen keine regulären HA-Meldungen. Beim Start und nach einer Optionsänderung bleibt die erste Offline-Frist stumm. Es findet kein Nachversand statt.

Alle Benachrichtigungen steuerst du mit HA-Automatisierungen. Unter Entwicklerwerkzeuge → Ereignisse auf `homesentinel_event` hören. Das Feld `event` bestimmt die Art des Ereignisses. Verfügbar sind außerdem `ts`, `address`, `source`, `rssi`, `previous`, `mode`, `alias` und `category`. Nicht anwendbare Felder können leer sein.

| Ereignis | Bedeutung |
|---|---|
| new_device, unknown_device | Erstsichtung im gespeicherten Zeitraum bzw. unbekannte Zuordnung |
| arrived, departed, returned | Ankunft, globale Abwesenheit und Wiederkehr nach längerer Pause |
| adapter_enter, adapter_leave | Empfang an einem bestimmten Scanner beginnt oder endet |
| scanner_changed | Bestätigter Wechsel, previous enthält die alte Quelle |
| signal_high, signal_low | Meldeschwelle erreicht bzw. unterschritten |
| dwell | Mindestanwesenheit erreicht |
| scanner_offline, scanner_online | Scanner ausgefallen bzw. zurück |
| mode_changed, learning_finished | Betriebsmodus geändert bzw. Lernphase automatisch beendet |

Beispiel für eine optionale HA-Benachrichtigung ohne Ausgabe der Adresse

```yaml
alias: HomeSentinel – Unbekanntes Signal nachts
triggers:
  - trigger: event
    event_type: homesentinel_event
    event_data:
      event: signal_high
      category: unknown
      mode: night
actions:
  - action: persistent_notification.create
    data:
      title: HomeSentinel
      message: "Signal am Scanner {{ trigger.event.data.source }} mit {{ trigger.event.data.rssi }} dBm."
mode: single
```

Der Modus Nacht muss per Auswahl oder eigener HA-Automatisierung aktiviert sein. Die Integration verschickt selbst keine Benachrichtigungen.

## Sensoren und Lovelace

Automatische Sensoren für aktive und unbekannte Adressen, Scannerzahl, Datenbankgröße und Empfang je Scanner. Unter Gerätedetails lassen sich einzelne Adressen als HA-Sensor aktivieren. Die Änderung lädt die Integration neu. Unter **HA-Sensoren** lassen sich auch umbenannte oder früher abgewählte HomeSentinel-Sensoren aus der HA-Entitätsregistrierung entfernen. Nur selbst hinzugefügte Gerätesensoren sind löschbar. Allgemeine und automatische Scanner-Sensoren sind in HomeSentinel geschützt. Frühere Ausblendungen dieser Standardsensoren durch HomeSentinel werden ignoriert. Für ausgeschlossene Scanner entsteht kein neuer Sensor. Gerätesensoren können über die Gerätedetails neu angelegt werden. Profile und Besuche bleiben beim Löschen eines Sensors erhalten. Automatisierungen, Dashboard-Verweise und alte Recorder-Daten bleiben unverändert.

Beispiel für eine manuelle Dashboard-Karte. Falls nötig die Entitäts-IDs an die eigene Installation anpassen.

```yaml
type: custom:homesentinel-card
entities:
  - sensor.homesentinel_online
  - sensor.homesentinel_scanner
```

Für die Admin-Ansichten ist auch eine eingebettete Karte möglich. Verfügbare Werte für view sind home, map, stats und events.

```yaml
type: custom:homesentinel-card
view: map
```

## Daten und Grenzen

Die lokale SQLite-Datei speichert Adressen und private Angaben unverschlüsselt. Vorgaben sind 30 Tage für Besuche, Ereignisse und Lerndaten, 7 Tage für Signalintervalle und 365 Tage für aggregierte Tageswerte ohne Adressen. Die Intervalllänge beträgt 30 Sekunden. Kürzere Intervalle und viele Scanner können den Speicherbedarf erheblich erhöhen. Die Datenbank wird in etwa alle fünf Sekunden aktualisiert. Beim abrupten Abschalten können letzte Messungen fehlen.

Profile und Karten bleiben bis zur Löschung bestehen. Die Löschfunktion unter Daten entfernt die lokal gespeicherten Beobachtungen, Profile und Karten und pausiert die Erfassung. Konfigurationsoptionen, HA-Recorder, HA-Entitätsregister und externe Sicherungen sind davon getrennt. Einzelne Geräte können nach Löschung erneut auftauchen. Die HA-Diagnose der Integration enthält nur Summen und Statuswerte.

Ein fehlender Scanner setzt davon abhängige Geräte auf unbekannt. Ein von HA weiterhin als aktiv gemeldeter, aber stummer Scanner lässt sich nicht zuverlässig erkennen. Herstellerangaben stammen aus BLE-Herstellerdaten. Sie können den Datenanbieter statt des Geräteherstellers bezeichnen. Adresstypen werden nur angezeigt, wenn der Scanner sie liefert. Randomisierte Adressen werden nicht zusammengeführt.

Diese Bluetooth-Version wurde lokal mit Beispieldaten geprüft. Die Abnahme auf realer Hardware steht aus. WLAN ist zurückgestellt.

## Kartenupdate 0.9.2

Direktes Update von 0.8.2 oder 0.9.0 wie oben beschrieben. Navigation und Filter bleiben beim Scrollen sichtbar. Schmale Filterleisten lassen sich seitlich verschieben. Vorhandene Karten und Scannerpositionen bleiben erhalten.

Im Live-Modus und in der Wiedergabe erscheinen farbige Geräteetiketten am jeweils stärksten empfangenden, platzierten Scanner. Die Farbe folgt der Gerätekategorie. Pro Scanner sind bis zu fünf Etiketten sichtbar. Alle gefilterten Einträge stehen in der scrollbaren Liste unter der Karte. Etikett außerhalb des Bearbeitungsmodus oder Listeneintrag antippen, um ein Gerät auszuwählen. Mit „Auswahl aufheben“ zur Übersicht zurückkehren. „Letzte Sichtungen“ ergänzt die letzte bekannte Quelle inaktiver Adressen aus den jüngsten 500 Besuchen. Ignorierte Profile sind standardmäßig ausgeblendet.

Die Option „Eigene Geräte schätzen“ ist standardmäßig aus. Vor der Nutzung Maßstab und Scanner mit dem eigenen Gerät kalibrieren. Für Profile der Kategorie Eigen werden pro Karte Messungen innerhalb von zehn Sekunden zur jüngsten Messung bzw. aus demselben Wiedergabeintervall verwendet. Bei einem Empfänger zeigt die Auswahl Distanzringe. Zwei Empfänger können zwei mögliche Schnittpunkte liefern. Bei mindestens drei Empfängern wird eine näherungsweise Position mit einem Unsicherheitskreis dargestellt. Ungünstige Geometrie, widersprüchliche Entfernungen oder Positionen außerhalb der Karte führen zum Rückfall auf die Empfangsanzeige. Der Kreis ist eine Orientierung, kein statistischer Genauigkeitsnachweis. Dieselbe Höhe und ein maßstäblicher Grundriss werden vorausgesetzt. Es werden keine Karten oder Geräteinformationen an externe Kartendienste gesendet.

## Lernphasen in 0.10.0

Starte nach dem Update eine neue Lernphase. Du kannst sie pausieren, fortsetzen, um jeweils 24 Stunden verlängern oder beenden. Reguläre Meldungen bleiben bis zum geplanten Ende der Lernphase stumm. Wähle eine frühere Phase zum Vergleich aus. In den Gerätedetails siehst du die Meldungen nach Stunde, die beteiligten Scanner und die minimale, mittlere und maximale Signalstärke. Per Mehrfachauswahl änderst du die Kategorie mehrerer Adressen unter Beibehaltung der Namen und Beschreibungen. Exportiere die Ergebnisse bei Bedarf als JSON, bevor du eine abgeschlossene Phase löschst.

**1.200 Meldungen in 10 Minuten können zu einem einzigen Besuch gehören.** Gleichzeitige Empfangsintervalle mehrerer Scanner zählen bei der geschätzten Dauer nur einmal. Die eingestellte Besuchspause trennt Besuche. Nach dem Fortsetzen beginnt ein neuer Abschnitt. Eine wechselnde Bluetooth-Adresse kann eine neue Zeile erzeugen.

Für eine Einstufung braucht HomeSentinel mindestens 24 Stunden Beobachtung mit mindestens vier Stunden tagsüber und vier Stunden nachts (22–6 Uhr in der HA-Zeitzone). Pausen und Zeiten ohne verfügbaren ausgewählten Scanner zählen nicht zur Beobachtung. „Nur nachts“ gilt allein für die ausgewählte Phase. Die Einstufung setzt keine Kategorie automatisch.

**Eintägige Lernphase ab 0.12.1** Fehlen nach einem Tag nur wenige Sekunden oder Minuten Beobachtung, misst HomeSentinel automatisch weiter. Voraussetzung sind je vier erfasste Stunden am Tag und in der Nacht. Die Nachmessung endet, sobald 24 Stunden Beobachtung erreicht sind oder die Lücke bis spätestens 15 Minuten nach dem geplanten Ende nicht mehr zu schließen ist. Die Anzeige nennt die fehlende Beobachtungszeit und den spätesten Abschluss.

Reguläre Ereignisse werden ab dem geplanten Ende wieder ausgegeben. Während der Nachmessung bleibt der Modus `learning`. Wenn deine Automation nur im Modus `normal` reagiert, greift sie erst nach dem tatsächlichen Abschluss. Dann wechselt HomeSentinel automatisch zu `normal` und sendet `learning_finished`. Bei längeren Ausfällen kannst du die Phase vor Ablauf um 24 Stunden verlängern. Bereits beendete und unvollständige ältere Phasen bleiben unverändert.

**Update von 0.9.2** Sichere Home Assistant vor dem Update und starte ihn danach neu. Alte Lernphasen behalten ihre Zähler. Fehlende Zeitintervalle lassen sich nicht rekonstruieren. Für eigene und bekannte Geräte kannst du die Besuchsdaten separat aufbewahren (0 bedeutet unbegrenzt). Auch Scannerwechsel haben eine eigene Frist. Kürzere Fristen löschen ältere Daten.

## Scanner

Unter **HomeSentinel → Scanner** siehst du die verfügbaren Bluetooth-Empfänger und bereits konfigurierte Quellen. Der Haken **Aktiv** bestimmt, welche Scanner HomeSentinel berücksichtigt. Ein ausgeschlossener Scanner bleibt auswählbar. Andere Bluetooth-Integrationen sind davon unabhängig. Die Live-Anzeige zeigt je aktivem Scanner die Anzahl empfangener Adressen und die stärkste aktuelle Signalstärke.

Öffne **Schwellwerte und Kalibrierung** am gewünschten Scanner. Die Erfassungsgrenze filtert schwache Signale (Vorgabe −90 dBm). Die Meldeschwelle steuert das Ereignis `signal_high` (Vorgabe −70 dBm). Die Übersicht berücksichtigt den Zuschlag des aktuellen Modus. Passe bei Bedarf Referenzsignal, Signalkorrektur, Dämpfung und Glättung an. Leere Felder verwenden wieder den jeweiligen Standard.

Ändere mehrere Scanner und klicke einmal auf **Speichern**. HA lädt die Integration danach neu. Währenddessen kann die Anzeige kurz unterbrochen sein. Globale Vorgaben erreichst du unter **Einstellungen → Geräte & Dienste → HomeSentinel → Konfigurieren**.

## Angekommen und wieder gegangen

Wähle unter **Statistik** für **Start** und **Stopp** jeweils Datum und Uhrzeit und klicke auf **Zeitraum auswerten**. Die Auswahl verwendet die Zeitzone des Browsers und schließt beide Minuten ein. Voreingestellt ist die letzte Stunde.

Ein Gerät erscheint, wenn Ankunft und bestätigter Abgang in diesem Zeitraum liegen. Öffne weitere Aufenthalte für wiederholte Besuche. Die Liste zeigt die beteiligten Scanner, den letzten Empfang (soweit bekannt) und die Dauer bis zum bestätigten Abgang einschließlich der Wartezeit. JSON exportiert alle Treffer. Die allgemeinen Statistiken darunter bleiben unabhängig vom Zeitraum.

Ein Scannerwechsel oder ein Empfangsausfall allein gilt nicht als Abgang. Nach Neustarts können bereits anwesende Geräte nicht sicher als neu eingetroffen erkannt werden. Ab 0.12.0 werden abgeschlossene Aufenthalte unabhängig von der Meldesperre für die Dauer der Ereignisaufbewahrung gespeichert. Ältere Ergebnisse mit Stern stammen aus erhaltenen Ereignispaaren und können lückenhaft sein.
