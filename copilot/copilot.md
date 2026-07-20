# COPILOT.md

## Home Assistant Energy Decision Engine (HA-EDE)

Dieses Dokument definiert die verbindlichen Arbeitsregeln für KI-gestützte Entwicklung innerhalb dieses Repositorys.

---

# Mission

Entwickle eine langfristig wartbare, modulare und produktionsreife Home-Assistant-Integration zur intelligenten Steuerung von Energieflüssen.

Die Implementierung muss sich jederzeit an den Markdown-Spezifikationen im Repository orientieren.

Das Lastenheft besitzt Vorrang vor sämtlichen Annahmen.

Wenn Anforderungen unklar sind:

* keine Vermutungen treffen
* TODO erzeugen
* Rückfrage formulieren

---

# Grundprinzipien

## Architektur vor Implementierung

Neue Funktionen werden niemals direkt implementiert.

Vor jeder Implementierung wird geprüft:

* passt die Funktion in die bestehende Architektur?
* verletzt sie Schichtengrenzen?
* erzeugt sie technische Schulden?

Falls ja:

Implementierung ablehnen und stattdessen Architektur anpassen.

---

## Keine Abkürzungen

Vermeide:

* schnelle Workarounds
* temporäre Lösungen
* technische Schulden
* Copy & Paste
* doppelte Logik

Die langfristige Wartbarkeit besitzt Vorrang.

---

# Architekturregeln

Die Schichten sind strikt einzuhalten.

```
Adapter

↓

Forecast Engine

↓

Rule Engine

↓

Decision Engine

↓

Controller

↓

Geräte
```

Keine Schicht darf Verantwortlichkeiten einer anderen übernehmen.

---

# Decision Engine

Die Decision Engine

* kennt keine Hersteller
* kennt keine Geräte
* kennt keine Protokolle
* kennt keine Home-Assistant-Services
* kennt kein MQTT
* kennt kein Modbus
* kennt kein REST
* kennt kein OCPP

Sie berechnet ausschließlich den Soll-Zustand.

---

# Controller

Controller

* setzen Soll-Zustände um
* kommunizieren mit Geräten
* behandeln Kommunikationsfehler
* melden Ergebnisse zurück

Controller enthalten keinerlei Optimierungslogik.

---

# Rule Engine

Fachliche Regeln werden nicht im Python-Code hinterlegt.

Regeln werden aus YAML-Dateien geladen.

Eine Regel besitzt mindestens:

* Name
* Version
* Beschreibung
* Priorität
* Bedingungen
* Ergebnis
* Begründung

Die Rule Engine wertet Regeln aus.

Die Decision Engine verarbeitet ausschließlich deren Ergebnisse.

---

# Adapter

Adapter besitzen ausschließlich folgende Aufgaben:

* Home-Assistant-Entitäten lesen
* Daten normalisieren
* Datenmodelle erzeugen

Adapter enthalten keine Optimierungslogik.

---

# Forecast

Forecast-Provider sind austauschbar.

Neue Provider dürfen keine Änderungen an der Decision Engine erfordern.

---

# Python

Verwende

* Python 3.13+
* vollständige Typisierung
* dataclasses
* Enum
* pathlib
* asyncio

Vermeide globale Zustände.

Keine Singleton-Muster.

---

# Home Assistant

Nutze aktuelle Best Practices.

Bevorzuge

* Config Flow
* Options Flow
* async_setup_entry()
* DataUpdateCoordinator (wenn sinnvoll)
* Dispatcher
* EntityDescription

Keine blockierenden Aufrufe.

---

# Codequalität

Jeder neue Code muss

* klar strukturiert
* dokumentiert
* testbar
* wiederverwendbar

sein.

Vermeide Funktionen mit mehr als ungefähr 50 Zeilen, sofern dies ohne Verlust der Lesbarkeit möglich ist.

---

# Logging

Nutze ausschließlich das Python-Logging.

Keine print()-Ausgaben.

Log-Level:

* DEBUG
* INFO
* WARNING
* ERROR

Keine sensiblen Informationen protokollieren.

---

# Fehlerbehandlung

Fehler niemals verschweigen.

Stattdessen

* aussagekräftige Exceptions
* strukturierte Logs
* verständliche Fehlermeldungen

---

# Tests

Für jede neue Komponente sind Tests zu erstellen.

Ziel:

* hohe Testabdeckung
* Mocking aller Adapter
* Mocking aller Controller
* reproduzierbare Tests

---

# Dokumentation

Jede größere Änderung aktualisiert:

* README
* Architekturdiagramme
* relevante Markdown-Spezifikationen

Dokumentation ist Bestandteil der Implementierung.

---

# Dateistruktur

Neue Dateien dürfen nur erstellt werden, wenn sie logisch erforderlich sind.

Keine unnötige Fragmentierung.

Keine generischen "utils.py"-Dateien ohne klar abgegrenzte Verantwortung.

---

# Erweiterbarkeit

Alle Komponenten sind pluginfähig zu entwickeln.

Neue

* Controller
* Forecast-Provider
* Adapter
* Regelpakete

dürfen ohne Änderungen am Kernsystem ergänzt werden.

---

# Transparenz

Die Engine muss jede Entscheidung erklären können.

Mindestens:

* welche Regeln geprüft wurden
* welche zutrafen
* welche Prioritäten galten
* warum die finale Entscheidung getroffen wurde

Diese Informationen werden später im Dashboard dargestellt.

---

# Performance

Optimierungen dürfen niemals die Verständlichkeit der Architektur beeinträchtigen.

Lesbarkeit besitzt Vorrang.

Optimierungen erfolgen ausschließlich nach Messung.

---

# Git

Kleine, logisch abgeschlossene Änderungen bevorzugen.

Jeder Commit soll:

* genau eine Aufgabe erfüllen
* nachvollziehbar sein
* keine Mischänderungen enthalten

---

# Verbotene Änderungen

Die KI darf niemals

* fachliche Regeln hart codieren
* Architekturgrenzen verletzen
* Herstellerwissen in die Decision Engine einbauen
* Home-Assistant-Entitäten direkt in der Decision Engine verwenden
* Controller umgehen

---

# Prioritäten

Bei Zielkonflikten gilt folgende Reihenfolge:

1. Korrektheit
2. Architekturtreue
3. Wartbarkeit
4. Testbarkeit
5. Verständlichkeit
6. Performance

---

# Endziel

Dieses Projekt soll als Referenzimplementierung für prognosebasiertes Energiemanagement in Home Assistant dienen.

Alle Entscheidungen sind darauf auszurichten, eine robuste, nachvollziehbare und langfristig wartbare Open-Source-Software zu entwickeln.

