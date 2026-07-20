# HA Energy Decision Engine

Universelle Home-Assistant-Integration für prognosebasiertes Energiemanagement mit PV, Hausakku, Elektrofahrzeug und dynamischen Strompreisen.

## Ziele
- Netzbezug minimieren
- Eigenverbrauch maximieren
- Tagesprognosen statt Momentaufnahmen nutzen
- Entscheidungen transparent erklären
- Sensoren und Aktoren universell konfigurierbar machen

## Dokumentation
- `01-Einleitung.md`
- `02-Zielsetzung.md`
- `03-Begriffe.md`
- `04-Anwendungsfaelle.md`
- `05-Systemuebersicht.md`
- `06-Fachliche-Anforderungen.md`
- `07-Nichtfunktionale-Anforderungen.md`
- `08-Benutzeroberflaeche.md`
- `09-Dashboard.md`
- `10-Forecast-Engine.md`
- `11-Decision-Engine.md`
- `12-Regelwerk.md`
- `13-Zustandsmodell.md`
- `14-Adapter.md`
- `15-Controller.md`
- `16-Konfiguration.md`
- `17-Entity-Modell.md`
- `18-API.md`
- `19-Erweiterbarkeit.md`
- `20-Logging.md`
- `21-Testfaelle.md`
- `22-Akzeptanzkriterien.md`
- `23-Roadmap.md`

## Hinweis
Die fachlichen Regeln sind als YAML-Regelpakete vorgesehen. Die Decision Engine berechnet ausschließlich einen Soll-Zustand; Geräteansteuerung erfolgt separat über Controller.
