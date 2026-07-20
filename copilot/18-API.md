# 18. API-Design

## Interne Schnittstellen

Die Kommunikation zwischen den Modulen erfolgt ausschließlich über definierte Datenmodelle.

### Adapter API
Liefert normalisierte Eingangsdaten.

### Forecast API
Liefert Prognosen unabhängig vom verwendeten Anbieter.

### Rule API
Liefert die aktuell aktiven Benutzerregeln und Prioritäten.

### Decision API

Eingabe:
- Sensorzustand
- Forecast
- Benutzerregeln

Ausgabe:
- Vollständiger Soll-Zustand des Energiesystems

Die Decision Engine darf keinerlei Gerätebefehle erzeugen.

### Controller API

Eingabe:
- Soll-Zustand

Aufgabe:
- Umsetzung in gerätespezifische Befehle
- Fehlerbehandlung
- Statusrückmeldung

Jeder Controller implementiert dieselbe Schnittstelle und kann dadurch beliebig ausgetauscht oder ergänzt werden.


## Rule Engine API

Die Rule Engine stellt der Decision Engine die ausgewerteten Regeln einschließlich Prioritäten und Begründungen bereit.

Die Decision Engine verarbeitet ausschließlich das Regelergebnis und erzeugt daraus den Soll-Zustand. Dadurch bleibt die fachliche Logik modular und unabhängig von der eigentlichen Berechnung.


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
