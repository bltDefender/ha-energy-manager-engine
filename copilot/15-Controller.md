# 15. Controller-Architektur

## Aufgabe

Controller setzen ausschließlich den von der Decision Engine berechneten Soll-Zustand um.

Sie enthalten keinerlei Optimierungslogik.

## Verantwortlichkeiten

- Kommunikation mit Geräten
- Umsetzung des Soll-Zustands
- Wiederholversuche
- Fehlerbehandlung
- Statusrückmeldung

## Unterstützte Controller

- MQTT
- Modbus TCP
- OCPP
- REST
- Home Assistant Services

Weitere Controller können als Plugins ergänzt werden, ohne Änderungen an der Decision Engine vorzunehmen.

## Architekturregel

Sämtliche Herstellerabhängigkeiten sind ausschließlich im Controller-Layer zulässig.
