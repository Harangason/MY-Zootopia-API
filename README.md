# Zootopia API

Dieses Projekt sucht Tiere ueber die API von API Ninjas, speichert die Ergebnisse lokal in SQLite und generiert daraus eine HTML-Seite mit Tierkarten.

## Was das Projekt macht

- nimmt einen Tiernamen als Eingabe entgegen
- ruft passende Daten ueber die API von API Ninjas ab
- speichert gefundene Tiere in einer lokalen Datenbank unter `data/`
- nutzt bei fehlender API-Antwort einen lokalen JSON-Fallback
- erzeugt daraus `html/animals.html`

## Voraussetzungen

- Python 3.10 oder neuer
- ein API-Ninjas-Schluessel

## Installation

1. In das Projektverzeichnis wechseln:

```bash
cd My-Zootopia-API
```

2. Abhaengigkeiten installieren:

```bash
pip install -r requirements.txt
```

3. Eine lokale Umgebungsdatei mit dem API-Key anlegen:

```env
NINJAS_API_KEY=your_api_key_here
```

Das Skript liest den Key aus `.env` und auch aus `nijas.env`, falls diese Datei vorhanden ist.

## Starten

Die Anwendung direkt ausfuehren:

```bash
python animals_web_generator.py
```

Danach den Namen eines Tieres eingeben, zum Beispiel:

```text
elephant
```

Anschliessend wird die Datei `html/animals.html` aktualisiert.

## Dateistruktur

- `animals_web_generator.py` erzeugt die HTML-Ausgabe
- `data_fetcher.py` laedt Daten aus API, Cache oder JSON-Fallback
- `html/animals_template.html` ist die HTML-Vorlage
- `html/animals.html` ist die generierte Ausgabe
- `data/animals_data.json` ist der lokale Datenbestand
- `data/animal_search_history.sqlite3` speichert Suchverlauf und Cache

## Verhalten bei Fehlern

- Wenn kein API-Key gesetzt ist, bricht der API-Aufruf ab.
- Wenn die API nicht erreichbar ist, verwendet das Projekt den lokalen JSON-Fallback.
- Wenn keine Tiere gefunden werden, wird eine Hinweis-Karte in der HTML-Seite angezeigt.

## Hinweis

Die Datei `html/animals.html` wird bei jedem Lauf neu geschrieben. Wenn du eine frische Ausgabe moechtest, fuehre das Skript einfach erneut aus.
