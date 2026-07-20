# 5. Systemübersicht

## Architekturprinzip

Die HA Energy Decision Engine folgt einer strikt modularen Architektur. Fachliche Entscheidungen, Datenquellen und Geräteansteuerung sind vollständig voneinander getrennt.

## Kernmodule

### 1. Adapter Layer
- Liest Home-Assistant-Entitäten.
- Normalisiert Sensorwerte.
- Kennt keine Entscheidungslogik.

### 2. Forecast Engine
- Bezieht PV-, Wetter- und Strompreisprognosen.
- Unterstützt mehrere Forecast-Provider über ein Plugin-Konzept.

### 3. Rule Engine
- Bewertet Benutzerregeln, Prioritäten und Randbedingungen.
- Ermittelt die aktuell gültigen fachlichen Vorgaben.

### 4. Decision Engine
- Berechnet ausschließlich den optimalen Soll-Zustand des Energiesystems.
- Enthält keinerlei Hersteller- oder Protokollwissen.
- Führt niemals Geräteaktionen aus.

### 5. Controller Layer
- Übersetzt den Soll-Zustand in konkrete Gerätebefehle.
- Unterstützt MQTT, Modbus, REST, OCPP, Home-Assistant-Services und weitere Controller.

### 6. Dashboard
- Visualisiert den aktuellen Systemzustand.
- Erklärt jede Entscheidung in natürlicher Sprache.
- Zeigt Kennzahlen und den Energy Score an.

## Architekturregel

Abhängigkeiten sind ausschließlich in diese Richtung zulässig:

Adapter → Forecast/Rule → Decision Engine → Controller → Geräte

Ein Modul darf niemals rückwärts auf ein höheres Modul zugreifen.


## Regelbasierte Decision Engine

Die Decision Engine ist als generische Regel-Engine zu entwickeln.

Sie enthält möglichst keine fest verdrahteten if/else-Entscheidungen. Stattdessen werden Entscheidungen durch Regeln mit Bedingungen, Prioritäten und Ergebnissen beschrieben.

Die Engine wertet alle aktiven Regeln aus, löst Konflikte anhand definierter Prioritäten und berechnet daraus den Soll-Zustand.

Dadurch bleibt die fachliche Logik erweiterbar, nachvollziehbar und testbar.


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
