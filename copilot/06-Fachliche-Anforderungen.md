# 6. Fachliche Anforderungen

## 6.1 Zielsetzung

Die Energy Decision Engine (EDE) ist das fachliche Herzstück der Integration. Sie entscheidet in regelmäßigen Zyklen, wie die aktuell verfügbare und zukünftig erwartete Energie optimal verteilt wird.

Grundsatz:

> Jede Entscheidung basiert auf der **Energiebilanz des restlichen Tages** und nicht ausschließlich auf aktuellen Messwerten.

Die Engine darf niemals auf eine einzelne Größe (z. B. PV-Leistung oder Strompreis) optimieren, sondern muss alle verfügbaren Informationen gemeinsam bewerten.

---

# 6.2 Optimierungsziele

Die Optimierungsziele besitzen eine konfigurierbare Priorität.

Empfohlene Standardreihenfolge:

1. Versorgung des Hauses sicherstellen
2. Netzbezug minimieren
3. Eigenverbrauch maximieren
4. Stromkosten minimieren
5. Hausakku optimal nutzen
6. Fahrzeug rechtzeitig laden
7. Einspeisung minimieren

Jedes Ziel kann vom Benutzer aktiviert, deaktiviert oder gewichtet werden.

---

# 6.3 Eingangsgrößen

## PV

- aktuelle PV-Leistung
- Restenergie heute
- Tagesprognose
- Prognoseunsicherheit
- Wolkenentwicklung
- Sonnenuntergang
- Zeitreihe der Leistung

## Netz

- Netzbezug
- Einspeisung
- aktueller Strompreis
- zukünftige Strompreise
- maximale Bezugsleistung

## Haus

- aktueller Verbrauch
- historische Lastprofile
- Grundlast
- prognostizierter Restverbrauch
- bekannte Großverbraucher

## Hausakku

- SoC
- Kapazität
- Ladeleistung
- Entladeleistung
- Wirkungsgrad
- Mindestreserve
- Maximalreserve

## Fahrzeug

- Fahrzeug verbunden
- Fahrzeug ladebereit
- SoC
- Ziel-SoC
- Akkukapazität
- Abfahrtszeit
- maximaler Strom
- minimaler Strom
- gewünschte Ladeart

---

# 6.4 Entscheidungsprozess

Jeder Zyklus besteht aus:

1. Sensordaten validieren
2. Fehlende Werte erkennen
3. Prognosen aktualisieren
4. Restenergie berechnen
5. Restbedarf berechnen
6. Benutzerregeln anwenden
7. Prioritäten berechnen
8. Optimale Energieverteilung bestimmen
9. Stellgrößen berechnen
10. Entscheidungen protokollieren

---

# 6.5 Regelkatalog

## Fahrzeug priorisieren

Voraussetzungen:

- Fahrzeug verbunden
- Ladefreigabe vorhanden
- Rest-PV ausreichend

Ergebnis:

Fahrzeug erhält Vorrang.

---

## Speicher priorisieren

Wenn

Rest-PV kleiner als

Hausbedarf + Speicherbedarf

dann

Speicher priorisieren.

---

## Günstiger Netzstrom

Wenn

aktueller Preis unter Benutzergrenze

und

später keine günstigere Phase erwartet wird,

darf Netzladung erfolgen.

---

## Abfahrtsmodus

Wenn

Ziel-SoC bis Abfahrtszeit sonst nicht erreichbar,

muss die Engine automatisch Netzladung zulassen.

---

## Unsichere Prognose

Sinkt die Prognosequalität unter einen konfigurierbaren Grenzwert, wird konservativer geplant.

---

# 6.6 Konfliktlösung

Beispiel:

Auto möchte laden.

Hausakku möchte laden.

PV reicht nur für eines.

Reihenfolge:

1. Benutzerregel
2. Abfahrtszeit
3. Mindestreserve Hausakku
4. Prioritätsgewicht
5. Strompreis
6. Eigenverbrauch

Jede Konfliktentscheidung muss protokolliert werden.

---

# 6.7 Dynamische Wallboxregelung

Die Wallbox wird kontinuierlich geregelt.

Nicht:

AN/AUS

Sondern:

6 A bis maximal zulässiger Strom.

Regelziel:

Netzbezug möglichst 0 W.

Optional:

- automatische 1-/3-Phasenumschaltung
- Hysterese gegen häufiges Umschalten
- Mindestlaufzeiten

---

# 6.8 Fehlerbehandlung

Die Engine muss auch bei Fehlern weiterarbeiten.

Beispiele:

- Forecast nicht erreichbar
- Fahrzeug offline
- Batterie liefert keine Daten
- Strompreis unbekannt

Strategien:

- letzter gültiger Wert
- konservativer Modus
- sichere Standardentscheidung
- Warnung im Dashboard

---

# 6.9 Transparenz

Jede Entscheidung erhält:

## Kurzstatus

'Auto wird geladen.'

## Begründung

'Die verbleibende PV-Erzeugung reicht voraussichtlich für Fahrzeug und Hausakku aus.'

## Detaildaten

- Rest-PV
- Restverbrauch
- Strompreis
- Prioritäten
- verwendete Regeln

---

# 6.10 Tageskennzahlen

Berechnet werden:

- PV-Erzeugung
- Hausverbrauch
- Fahrzeugverbrauch
- Batterie geladen
- Batterie entladen
- Netzbezug kWh
- Netzbezug €
- Einspeisung
- Eigenverbrauchsquote
- Autarkiegrad
- durchschnittlicher Strompreis
- eingesparte Stromkosten
- vermiedene Netzeinspeisung

---

# 6.11 Energy Score

Die Integration berechnet einen täglichen Energy Score.

Dieser basiert unter anderem auf:

- Autarkiegrad
- Eigenverbrauch
- Netzkosten
- PV-Nutzung
- Einhaltung der Benutzerziele

Zusätzlich wird eine textliche Bewertung erzeugt.

Beispiel:

> 'Sehr effizienter Tag. Der Netzbezug konnte trotz Fahrzeugladung auf 0,8 kWh begrenzt werden. Die gesamte PV-Erzeugung wurde selbst genutzt.'

Der Score dient ausschließlich der Visualisierung und darf keine Entscheidungen beeinflussen.


---

# 6.12 Architekturprinzip: Soll-Zustandsmodell

## Grundsatz

Die Decision Engine führt **keine direkten Geräteaktionen** aus.

Sie berechnet ausschließlich einen vollständigen **Soll-Zustand** des Energiesystems.

Die Umsetzung dieses Soll-Zustands erfolgt ausschließlich durch die Controller-Schicht.

Dadurch bleiben Entscheidungslogik und Geräteansteuerung vollständig voneinander getrennt.

## Beispiel eines Soll-Zustands

```text
Hausakku
- Zielmodus: Laden
- Zielladeleistung: 3,6 kW

Wallbox
- Zielmodus: Laden
- Zielstrom: 10 A
- Zielphasen: 3

Netz
- Zielbezug: 0 W

PV
- Erwartete Nutzung: 100 %
```

## Vorteile

- Herstellerunabhängige Decision Engine
- Austauschbare Controller (MQTT, Modbus, OCPP, REST, Home Assistant Services)
- Leichte Erweiterbarkeit um neue Geräte
- Einheitliche Testbarkeit der Entscheidungslogik
- Simulation und Dry-Run später ohne Architekturänderung möglich

## Controller-Verantwortung

Die Controller-Schicht übernimmt:

- Übersetzung des Soll-Zustands in gerätespezifische Befehle
- Fehlerbehandlung bei der Kommunikation
- Rückmeldung des tatsächlichen Gerätezustands
- Wiederholversuche bei temporären Kommunikationsfehlern

Die Decision Engine bleibt vollständig frei von Herstellerwissen.

## Akzeptanzkriterium

Die Decision Engine darf keine Modbus-, MQTT-, REST-, OCPP- oder Home-Assistant-Service-Aufrufe enthalten. Sämtliche Kommunikation mit externen Systemen erfolgt ausschließlich über definierte Controller-Schnittstellen.


---

# 6.13 Regel-Engine

## Ziel

Die Entscheidungslogik soll deklarativ beschrieben werden.

Regeln bestehen mindestens aus:

- Name
- Beschreibung
- Priorität
- Bedingungen
- Ergebnis
- Begründungstext

## Beispiel

```yaml
name: Priorisiere Fahrzeug

priority: 80

when:
  vehicle_connected: true
  remaining_pv_energy: "> vehicle_energy_needed"

then:
  vehicle_priority: high

reason:
  "Die verbleibende PV-Energie reicht aus, um das Fahrzeug vollständig zu laden."
```

## Konfliktlösung

Treffen mehrere Regeln gleichzeitig zu, entscheidet die Rule Engine anhand definierter Prioritäten. Gleichrangige Regeln werden über eine dokumentierte Konfliktstrategie aufgelöst.

## Nachvollziehbarkeit

Jede Entscheidung speichert:

- welche Regeln ausgewertet wurden
- welche Regeln zutrafen
- welche Regel den Ausschlag gab
- warum andere Regeln verworfen wurden

Diese Informationen werden im Diagnosebereich und zur textlichen Entscheidungsbegründung verwendet.


---

## YAML-Regeln

Die fachlichen Regeln werden nicht im Quellcode hinterlegt, sondern als versionierte YAML-Dateien ausgeliefert.

Eigenschaften:

- Standard-Regelpaket Bestandteil der Integration
- Eigene Regeldateien können ergänzt werden
- Regelpakete können unabhängig aktualisiert werden
- Community-Regeln können verteilt werden
- Regeln sind unabhängig von der Engine testbar
- Jede Regel besitzt Version, Autor, Beschreibung und Priorität

Die Decision Engine interpretiert ausschließlich diese Regeln und erzeugt daraus den Soll-Zustand.
