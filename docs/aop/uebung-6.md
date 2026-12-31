# Übung 6 – Projektweiterentwicklung und Aspect-Oriented Programming

Die Testergebnisse und der Browserablauf unten dokumentieren den damaligen
Übungsstand. Heute funktioniert der Lesefortschritt mit regulärer Anmeldung oder
bei aktiviertem Entwicklungsmodus mit einem Dev-Nutzer. Beim Abschluss setzt das
Backend bestehende Regal-Einträge des Werks zusätzlich auf `read`.
Die damalige UI-Prüfung verwendete den Dev-Zugang.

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

Nach Auswahl eines Dev-Nutzers lässt sich der Lesefortschritt auf der Buchkarte öffnen. Die [Oberfläche](../../frontend/src/components/ReadingProgress.jsx) lädt mit `GET /editions/{edition_id}/progress` den Stand für die gewählte Ausgabe und zeigt die gespeicherte Seite, die Gesamtseitenzahl und den Prozentwert an. Bei einem neuen Buch beginnt die Anzeige bei Seite 0. Gehört der Fortschritt zu einer anderen Ausgabe, weist die Oberfläche darauf hin, die ursprünglich verwendete Ausgabe auszuwählen.

Die Seiteneingabe akzeptiert ganze Zahlen von 0 bis zur letzten Seite. Eine frühere Seite lässt sich über die Option „Fortschritt korrigieren“ speichern. Während des Speicherns sind die Formularfelder gesperrt. Die Oberfläche zeigt Fehler am Formular an und meldet nach erfolgreichem Speichern entweder „Lesefortschritt gespeichert“ oder „Buch abgeschlossen!“. Beim Nutzer- oder Ausgabenwechsel lädt das geöffnete Formular den passenden Stand.

Zum Ausprobieren einen Dev-Nutzer wählen, auf einer Buchkarte „Lesefortschritt“ öffnen und die letzte Seite speichern. Beim erneuten Öffnen sollte der gespeicherte Stand bei 100 % liegen. Anschließend lässt sich mit aktivierter Korrekturoption eine frühere Seite speichern.

`npm run build` und `npm run lint` liefen erfolgreich. Die beiden Lint-Warnungen betreffen das bestehende Login-Formular. Der Backend-Testlauf nach der Ergänzung des Lese-Endpunkts ergab **153 bestandene Tests und 88,63 % Gesamt-Coverage**. Die API-Tests prüfen, dass ein neuer Fortschritt bei Seite 0 beginnt und ein vorhandener Fortschritt mit seiner gespeicherten Seitenzahl geladen wird.

### Browser-Test mit PostgreSQL

Der Ablauf wurde mit Vite, FastAPI und einer separaten PostgreSQL-16-Instanz mit den Testdaten aus `db/init/` geprüft. Als Dev-Nutzer Ben wurde das Taschenbuch „Die Verwandlung“ geöffnet.

| Schritt | Beobachtung |
|---|---|
| Lesefortschritt öffnen | Der gespeicherte Stand lag bei Seite 96 von 96 (100 %). |
| Seite 48 ohne Korrektur speichern | Das Formular verlangte die Korrekturoption. Der gespeicherte Stand blieb bei Seite 96. |
| Korrektur aktivieren und Seite 48 speichern | Die Oberfläche bestätigte das Speichern und zeigte 50 %. Nach Schließen und erneutem Öffnen des Formulars wurde Seite 48 wieder geladen. |
| Seite 96 speichern | Die Oberfläche zeigte 100 % und „Buch abgeschlossen!“. |
| PostgreSQL prüfen | `reading.progress` und `discussion.reader_progress` enthielten beide Seite 96 von 96. |

## AOP-Analyse

Querschnittsbelange sind Aufgaben, die an mehreren Stellen der Anwendung auftreten. In BookCircle gehören dazu die Protokollierung von HTTP-Anfragen, Laufzeitmessungen, Zugriffskontrolle, die Übersetzung fachlicher Fehler in HTTP-Antworten und das Transaktionsmanagement. Einige davon sind bereits zentral umgesetzt. Die Fehlerbehandlung übersetzt beispielsweise `DomainError` einheitlich in den Status 422. Die Datenbank-Dependency steuert Commit und Rollback für Endpunkte mit SQL-Zugriff. Fachliche Regeln wie die erlaubte Seitenzahl gehören weiterhin zum Aggregat, weil sie das Verhalten des Lesefortschritts unmittelbar bestimmen.

Ein Join Point ist eine Stelle im Programmablauf, an der zusätzlicher Code ausgeführt werden kann. Für einen HTTP-Aspekt wäre das die Verarbeitung eines Requests. Ein Pointcut bestimmt, welche Join Points erfasst werden, etwa alle fachlichen API-Requests mit Ausnahme der Health-Checks. Ein Before-Advice läuft vor dem Aufruf, ein After-Advice danach. Ein Around-Advice umschließt den Aufruf und kann dadurch sowohl den Start als auch das Ergebnis erfassen. Weaving bezeichnet das Einbinden des Advice in den Programmablauf. In FastAPI lässt sich die vergleichbare Struktur über eine beim App-Start registrierte Middleware abbilden, die zur Laufzeit jeden passenden Request umschließt.

Für die Umsetzung bietet sich ein Around-Advice für Laufzeitmessung an. Sowohl Katalogabfragen als auch Fortschrittsänderungen durchlaufen dieselbe HTTP-Schicht. Die Middleware kann dort die Zeit vor und nach der Verarbeitung messen und die HTTP-Methode, den Status und die Dauer protokollieren. Dafür genügt ein gemeinsamer Einstiegspunkt. Request-Inhalte und Nutzer-IDs werden für die Messung nicht benötigt. Ein Routentemplate kann bei der Auswertung helfen, Aufrufe derselben Route zusammenzufassen, auch wenn sie verschiedene Ausgaben betreffen.

Die Transaktionssteuerung bleibt an die Datenbanksitzung gebunden. Die Event-Verarbeitung bleibt explizit im Ablauf sichtbar, weil das Aktualisieren der Discussion-Projektion eine fachliche Folge des geänderten Lesefortschritts ist. Die Middleware kann unabhängig davon geprüft werden. Ein Testfall sollte eine erfolgreiche Anfrage und ein weiterer eine Fehlerantwort abdecken, damit die Messung in beiden Fällen nachvollziehbar bleibt.

### Umsetzung und Prüfung

Die [RequestTimingMiddleware](../../backend/app/shared/request_timing.py) umschließt HTTP-Anfragen außer `/health` und `/health/db`. Sie misst die Dauer mit `perf_counter()` und erfasst den HTTP-Status beim Start der Antwort. Im Uvicorn-Log erscheinen Methode, Routentemplate, HTTP-Status und Dauer in Millisekunden. Für unbekannte Pfade steht dort `<unmatched>`. Parameterwerte, Query-Strings, Header und Request-Inhalte werden für dieses Log nicht ausgelesen.

```text
GET /books status=200 duration_ms=2.31
PUT /editions/{edition_id}/progress status=401 duration_ms=0.82
```

Die [Middleware-Tests](../../backend/tests/test_request_timing.py) prüfen eine erfolgreiche Katalogabfrage, einen Fortschritts-Request ohne Dev-Nutzer, einen unbekannten Pfad und die Ausnahme für den Health-Check. Der Backend-Testlauf mit `python -m pytest --cov -q` ergab **151 bestandene Tests und 88,54 % Gesamt-Coverage** bei aktivierter Zweigabdeckung.

## LLM-Einsatz und Reflexion

Ein LLM hat die Übungsanforderungen mit dem Repository abgeglichen. Für die Backend-Weiterentwicklung hat es die vorhandenen Events `ReadingProgressChanged` und `BookFinished` als Einstieg identifiziert. Bei der AOP-Analyse hat es geprüft, welche Anliegen bereits zentral behandelt werden. Dazu gehören die HTTP-Fehlerübersetzung und die Datenbanktransaktion. So ließ sich eine Aufgabe auswählen, die mehrere Endpunkte betrifft und bei der ein gemeinsamer Einstiegspunkt sinnvoll ist. Die Wahl fiel auf die Laufzeitmessung in der HTTP-Schicht.

Das LLM hat den Middleware-Entwurf und die Tests ausgearbeitet. Der erste Entwurf musste sowohl erfolgreiche Antworten als auch Fehlerstatus erfassen. Dafür wird der Status aus der ASGI-Nachricht übernommen, mit der die Antwort beginnt. Für die Messung kommen eine monotone Uhr und nur ein Logeintrag pro Anfrage zum Einsatz. Bei der Überarbeitung wurde außerdem die Ausgabe auf das Routentemplate begrenzt. So lassen sich etwa alle Fortschrittsanfragen einer Route zuordnen, ohne die konkrete Ausgaben-ID oder Query-Parameter in dieses Log zu übernehmen.

Die Unterstützung war hilfreich, um die abstrakten AOP-Begriffe auf den vorhandenen FastAPI-Code zu übertragen und konkrete Testfälle abzuleiten. Dabei blieb die Trennung zwischen technischen und fachlichen Aufgaben wichtig. Der Spoiler-Abgleich hängt fachlich vom Lesefortschritt ab und bleibt ausdrücklich im Event-Ablauf sichtbar. Die Messung kann dagegen zentral registriert und separat getestet werden. Ein praktisches Hindernis war die Testumgebung unter Windows. Der FastAPI-Testclient benötigt lokale Sockets und blieb in der Sandbox beim Start hängen. Der Testlauf außerhalb der Sandbox bestätigte anschließend die erwarteten Ergebnisse.

Für weitere Aspekte bietet es sich an, zuerst den fachlichen oder technischen Zweck zu benennen und die erfassten Aufrufe einzugrenzen. Bei Logging lohnt es sich außerdem, früh festzulegen, welche Daten im Log tatsächlich gebraucht werden. Tests für Erfolgs- und Fehlerpfade zeigen anschließend, ob der Vorschlag im Projekt wie vorgesehen funktioniert. Die gemessene Coverage ergänzt diese Prüfung. Sie sagt noch nichts darüber aus, ob der Messaufwand unter Last akzeptabel ist.
