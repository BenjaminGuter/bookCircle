# Übung 6 – Projektweiterentwicklung und Aspect-Oriented Programming

## Backend

Mit `PUT /editions/{edition_id}/progress` kann ein Dev-Nutzer die zuletzt gelesene Seite einer Ausgabe speichern. Der Request enthält `page` und optional `correction`. Eine normale Aktualisierung kann den Fortschritt nur erhöhen. Mit `correction: true` lässt sich eine falsch eingetragene Seite auch nach unten korrigieren.

Der Use Case [UpdateReadingProgress](../../backend/app/reading/application/update_progress.py) ermittelt das Werk und die Seitenzahl der Ausgabe, lädt den Fortschritt und wendet die Regeln des [Aggregats](../../backend/app/reading/domain/progress.py) an. Der [API-Endpunkt](../../backend/app/reading_routes.py) verbindet den Use Case mit den SQL-Adaptern und verarbeitet zwei Domain Events.

| Domain Event | Auslöser | Verarbeitung |
|---|---|---|
| `ReadingProgressChanged` | Die gespeicherte Seite ändert sich. | Die aktuelle Seite und die Seitenzahl der Ausgabe werden in `discussion.reader_progress` übernommen. Diese Daten stehen für den Spoiler-Abgleich zur Verfügung. |
| `BookFinished` | Die Aktualisierung erreicht die letzte Seite. | Die API liefert `just_finished: true`. Ein unverändert wiederholter Request löst das Event nicht erneut aus. Nach einer Korrektur unter die letzte Seite kann das Event erneut entstehen. |

Der Fortschritt und die Projektion für Discussion werden innerhalb derselben Datenbanksitzung gespeichert. Falls das Event-Handling fehlschlägt, können beide Schreibvorgänge gemeinsam zurückgerollt werden. Der Endpunkt nutzt den vorhandenen Entwicklungsmechanismus mit `X-User-Id` und prüft, ob der Nutzer existiert.

### Tests

Beim Backend-Stand `970864e` liefen **149 Tests** erfolgreich. Die [Domain-Tests](../../backend/tests/test_reading.py) prüfen unter anderem Seitenbereich, Korrekturen und Event-Auslösung. Die [API-Tests](../../backend/tests/test_reading_api.py) prüfen die Abschlussmeldung, die SQL-Aufrufe zur Speicherung und Projektion sowie die Ablehnung eines Requests ohne Dev-Nutzer. Die Datenbanksitzung wird dabei simuliert. Ein Integrationstest mit PostgreSQL steht aus.

## Frontend

Die Oberfläche für diesen Ablauf steht noch aus. Vorgesehen sind eine Seiteneingabe bei der gewählten Ausgabe, eine explizite Korrekturoption, Rückmeldung bei Validierungsfehlern und eine Abschlussmeldung anhand von `just_finished`.

## AOP-Analyse

Querschnittsbelange sind Aufgaben, die an mehreren Stellen der Anwendung auftreten. In BookCircle gehören dazu die Protokollierung von HTTP-Anfragen, Laufzeitmessungen, Zugriffskontrolle, die Übersetzung fachlicher Fehler in HTTP-Antworten und das Transaktionsmanagement. Einige davon sind bereits zentral umgesetzt. Die Fehlerbehandlung übersetzt beispielsweise `DomainError` einheitlich in den Status 422. Die Datenbank-Dependency steuert Commit und Rollback für Endpunkte mit SQL-Zugriff. Fachliche Regeln wie die erlaubte Seitenzahl gehören weiterhin zum Aggregat, weil sie das Verhalten des Lesefortschritts unmittelbar bestimmen.

Ein Join Point ist eine Stelle im Programmablauf, an der zusätzlicher Code ausgeführt werden kann. Für einen HTTP-Aspekt wäre das die Verarbeitung eines Requests. Ein Pointcut bestimmt, welche Join Points erfasst werden, etwa alle fachlichen API-Requests mit Ausnahme der Health-Checks. Ein Before-Advice läuft vor dem Aufruf, ein After-Advice danach. Ein Around-Advice umschließt den Aufruf und kann dadurch sowohl den Start als auch das Ergebnis erfassen. Weaving bezeichnet das Einbinden des Advice in den Programmablauf. In FastAPI lässt sich die vergleichbare Struktur über eine beim App-Start registrierte Middleware abbilden, die zur Laufzeit jeden passenden Request umschließt.

Für die Umsetzung bietet sich ein Around-Advice für Laufzeitmessung an. Sowohl Katalogabfragen als auch Fortschrittsänderungen durchlaufen dieselbe HTTP-Schicht. Die Middleware kann dort die Zeit vor und nach der Verarbeitung messen und die HTTP-Methode, den Status und die Dauer protokollieren. Dafür genügt ein gemeinsamer Einstiegspunkt. Request-Inhalte und Nutzer-IDs werden für die Messung nicht benötigt. Ein Routentemplate kann bei der Auswertung helfen, Aufrufe derselben Route zusammenzufassen, auch wenn sie verschiedene Ausgaben betreffen.

Die Transaktionssteuerung bleibt an die Datenbanksitzung gebunden. Die Event-Verarbeitung bleibt explizit im Ablauf sichtbar, weil das Aktualisieren der Discussion-Projektion eine fachliche Folge des geänderten Lesefortschritts ist. Die Middleware kann unabhängig davon geprüft werden. Ein Testfall sollte eine erfolgreiche Anfrage und ein weiterer eine Fehlerantwort abdecken, damit die Messung in beiden Fällen nachvollziehbar bleibt.

## LLM-Einsatz

Ein LLM hat die Aufgabenstellung mit dem Repository abgeglichen, die vorhandenen Events als Einstieg identifiziert und den ersten Backend-Ablauf samt API-Tests ausgearbeitet. Für die AOP-Analyse hat es bestehende Querschnittsbelange im Code identifiziert und eine HTTP-Middleware für Laufzeitmessung vorgeschlagen. Die Implementierung des Aspekts, seine Überprüfung und die abschließende Reflexion über den LLM-Einsatz stehen noch aus.
