# Übung 7 – Funktionale Programmierkonzepte

## 1 und 2 – Analyse und Umsetzung

### Gruppenfortschritt pro Mitglied

Vorher enthielt die Dictionary-Comprehension sowohl die Zuordnung als auch die Berechnung.

```python
uid: (100 * by_user[uid].page // by_user[uid].total_pages) if uid in by_user else 0
```

Jetzt stellt der unveränderliche Snapshot die reine Berechnung über `percentage()` bereit. Die Zuordnung liest jeden Snapshot einmal aus dem Index.

```python
uid: progress.percentage() if (progress := by_user.get(uid)) is not None else 0
```

Die Berechnung erhält einen fachlichen Namen. Die Comprehension beschreibt die Abbildung von Mitglieds-IDs auf Prozentwerte. Die Abrundung und der Standardwert 0 bleiben erhalten. [Domain-Service](../../backend/app/circles/domain/service.py)

### Mitglieder hinter dem Leseplan

Vorher sammelte eine Schleife Treffer in einer Ergebnisliste.

```python
behind = []
for uid in circle.memberships:
    p = by_user.get(uid)
    page, total = (p.page, p.total_pages) if p else (0, 1)
    if page * 100 < target * total:
        behind.append(uid)
return behind
```

Jetzt beschreibt eine List-Comprehension die Auswahl. Das Prädikat `_is_behind` übernimmt die fachliche Entscheidung einschließlich des Falls ohne Lesestand.

```python
return [
    uid for uid in circle.memberships
    if _is_behind(by_user.get(uid), target)
]
```

Dadurch ist die Auswahlregel unabhängig von der Ergebnissammlung lesbar. Die Reihenfolge der Mitglieder bleibt erhalten. Der Ganzzahlvergleich bleibt exakt.

### Ausgaben in der Katalogantwort

Vorher projizierte der Router jede Ausgabe direkt in einer verschachtelten Comprehension. Gekürzter Auszug.

```python
"editions": [
    {
        "id": e["id"], "format": e["format"], "page_count": e["page_count"],
        # weitere Felder
    }
    for e in b["editions"]
],
```

Jetzt wendet `map()` die benannte, seiteneffektfreie Funktion `_edition_response` auf jede Ausgabe an.

```python
"editions": list(map(_edition_response, b["editions"])),
```

Das reduziert die Verschachtelung im Router. Felder, Reihenfolge und die Regel für optionale Cover-URLs bleiben erhalten. [Katalog-Router](../../backend/app/catalog/api/router.py)

## 3 – Collection Processing

| Operation | Umsetzung | Prüfung |
|---|---|---|
| Transformation / Mapping | Mitglieds-IDs werden auf Prozentwerte und Ausgaben auf API-Antwortobjekte abgebildet. | Unterschiedliche Seitenzahlen, fehlende Lesestände, Reihenfolge, doppelte Snapshots und Ausgaben mit und ohne Cover. |
| Filterung nach mehreren Kriterien | Die Person muss Mitglied des Lesekreises sein und ihr aktueller Stand muss unter dem Soll liegen. Fehlender Fortschritt zählt als 0 %. | Exakter Sollwert, knapp verfehltes Soll, fehlender Lesestand, Nichtmitglieder und ein Soll von 0 %. |

Zum damaligen Übungsstand ergab der Backend-Testlauf mit `python -m pytest --cov -q` **156 bestandene Tests und 88,63 % Gesamt-Coverage** bei aktivierter Zweigabdeckung. [Lesekreis-Tests](../../backend/tests/test_circles.py) · [Katalog-API-Tests](../../backend/tests/test_api.py)

## 4 – Reflexion

Funktionale Ausdrücke haben sich dort angeboten, wo BookCircle vorhandene Daten in ein Ergebnis überführt. Beim Leseplan zeigt die List-Comprehension direkt, welche Mitglieder in der Ergebnisliste landen. Das Prädikat beantwortet separat, ob der Stand unter dem Soll liegt. Dadurch lässt sich die fachliche Bedingung lesen, ohne die Verarbeitung einer veränderlichen Ergebnisliste mitverfolgen zu müssen. Die getrennte Funktion kostet einen zusätzlichen Sprung beim Lesen des Codes. Hier bleibt sie kurz genug, und ihr Name beschreibt die Entscheidung im fachlichen Kontext.

Beim Gruppenfortschritt war bereits eine Dictionary-Comprehension vorhanden. Die Überarbeitung konzentrierte sich deshalb auf die Berechnung im unveränderlichen Snapshot und auf einen einzelnen Zugriff pro Mitglied. Der Umgang mit fehlenden Leseständen ist im Mapping sichtbar. Bei der Katalogantwort verbindet `map()` einen Namen mit der Transformation einer Ausgabe. Die Ergebnisliste muss für die bestehende HTTP-Antwort materialisiert werden. Der Einsatz von `map()` dient hier der Lesbarkeit. Ein Laufzeitgewinn wurde nicht gemessen. Beide Lesekreis-Operationen indexieren ihre Snapshots weiterhin einmal und gehen anschließend einmal über die Mitglieder. Auch ein Iterator als Eingabe genügt.

Ein LLM hat die Kandidaten im Repository identifiziert, die Überarbeitungen vorgeschlagen und bei den Regressionstests und den Codeausschnitten geholfen. Eine fachliche Herausforderung war die Unterscheidung zwischen Anzeige und Entscheidung. Für die Anzeige genügt der abgerundete Prozentwert. Für den Leseplan bleibt der Vergleich der ganzzahligen Produkte passend, weil die Ausgaben unterschiedliche Seitenzahlen haben. Tests sichern die Grenze ab. 99 von 500 Seiten liegen unter 20 Prozent, 50 von 250 Seiten liegen exakt beim Soll. Ebenso blieb die Regel erhalten, dass bei mehreren Snapshots derselben Person der letzte Eintrag zählt.

Für weitere Überarbeitungen ergibt sich daraus ein Vorgehen. Zuerst wird anhand der bestehenden Tests festgehalten, welche Regeln und welche Reihenfolge erhalten bleiben müssen. Dann lässt sich entscheiden, ob eine Comprehension oder eine benannte Funktion die Transformation verständlicher macht. Seiteneffekte wie Speichern, Transaktionen oder Event-Verarbeitung bleiben weiterhin explizit in den zuständigen Schichten. In diesem Umfang lagen die Änderungen in den bestehenden Domänen- und API-Schichten. Die DDD-Architekturtests liefen zusammen mit den fachlichen Tests.
