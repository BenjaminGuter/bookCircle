# BookCircle

Plattform für Lesekreise mit kapitelbezogenen Diskussionen und Spoiler-Schutz.

Die Übungsnachweise liegen im Repository. Die Übungsdokumente enthalten auch
Messungen und Entwürfe aus dem jeweiligen Bearbeitungsstand.

| Blatt | Nachweis |
| --- | --- |
| 2 | [CI, Tests und Deployment-Konzept](#cicd-in-bookcircle) |
| 3 | [DDD, Diagramme und Event Storming](docs/ddd/BookCircle_DDD_Abgabe.md) |
| 4 | [TDD, Domänenimplementierung und LLM-Reflexion](docs/tdd/Übung%204.md) |
| 5 | [Metriken, Technical Debt und Frontend](docs/metrics/metrics.md) |
| 6 | [Geschäftsprozess Lesefortschritt und AOP](docs/aop/uebung-6.md) |
| 7 | [Funktionale Programmierung und Collection Processing](docs/fpr/uebung-7.md) |

## Entwickeln

Die Datenbank läuft in Docker, Backend und Frontend laufen lokal mit Hot Reload.

**Voraussetzungen:** Docker Desktop (läuft), Git, Python 3.14 und eine aktuelle Node.js-22-LTS-Version (mindestens 22.13).

1. Repo holen:
   ```
   git clone <repo-url>
   cd bookCircle
   ```
2. Konfiguration anlegen: `.env.example` nach `.env` kopieren
   (`copy .env.example .env`, macOS/Linux: `cp .env.example .env`) und ein eigenes Passwort eintragen.
   Das Passwort muss in `POSTGRES_PASSWORD` und in `DATABASE_URL` identisch sein, nur Buchstaben und Zahlen.
   Die `.env` wird nicht eingecheckt.
3. Datenbank starten (im Repo-Root):
   ```
   docker compose up -d
   docker compose ps
   ```
   `db` muss `healthy` anzeigen. Bei einem leeren Volume richtet Docker die
   Basisstruktur und die Testdaten aus `db/init/` ein.
4. Backend (neues Terminal):
   ```
   cd backend
   python -m venv .venv                   (nur beim ersten Mal) -> Mac: python3 -m venv .venv
   .venv\Scripts\activate                 (macOS/Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   python -m app.shared.migrate
   uvicorn app.main:app --reload
   ```
   Die Datenbankverbindung liest das Backend automatisch aus der `.env`.
   Prüfen: http://localhost:8000/health/db muss `{"db":"ok"}` liefern.
   API-Doku zum Ausprobieren: http://localhost:8000/docs
5. Frontend (weiteres Terminal):
   ```
   cd frontend
   npm install                            (beim ersten Mal und nach Änderungen an package.json)
   npm run dev
   ```
   Dann http://localhost:5173 öffnen. Der Buchkatalog sollte geladen werden.
   Das Frontend ruft das Backend über den Proxy unter `/api` auf.
6. Tests im Ordner `backend` mit aktivierter `.venv`:
   ```
   python -m pytest
   ```
   Für den vollständigen Lauf mit Coverage setze `BOOKCIRCLE_TEST_DATABASE_URL` auf eine
   separate PostgreSQL-Datenbank mit dem Schema und den Seed-Daten aus `db/init/`.
   Setze `BOOKCIRCLE_MIGRATION_DATABASE_URL` für den Migrationsbefehl auf dieselbe
   Testdatenbank und führe anschließend `python -m pytest --cov` aus. Die CI richtet
   die Testdatenbank und das aktuelle Schema automatisch ein.

Beenden: `Strg+C` in den beiden Terminals, Datenbank mit `docker compose stop`.

## Ports

| Dienst                 | Port | Adresse                    |
| ---------------------- | ---- | -------------------------- |
| Frontend (Vite)        | 5173 | http://localhost:5173      |
| Backend (FastAPI)      | 8000 | http://localhost:8000/docs |
| Datenbank (PostgreSQL) | 5432 | `localhost:5432`           |

## Registrierung und Anmeldung

Über „Login“ und „Konto erstellen“ lassen sich Konten mit Anzeigename, E-Mail-Adresse
und Passwort registrieren. Die Registrierung vergibt die Rolle `reader`. Die Rolle
`admin` wird serverseitig geprüft. Lesefortschritt, Lesekreise und Diskussionen nutzen
die angemeldete Identität. Kreisleitung und Mitgliedschaft werden pro Lesekreis geprüft.

| Anfrage | Ergebnis |
| --- | --- |
| `POST /auth/register` | Konto mit `email`, `display_name` und `password` anlegen |
| `POST /auth/login` | Mit `email` und `password` anmelden und Sitzungscookie setzen |
| `GET /auth/me` | Aktuelles Konto und Status des Dev-Zugangs abfragen |
| `POST /auth/logout` | Sitzung serverseitig widerrufen und Cookie löschen |

Passwörter werden mit PBKDF2-HMAC-SHA256 und individuellem Salt gespeichert.
Sitzungen laufen nach zwölf Stunden ab. Das Cookie ist `HttpOnly` und `SameSite=Strict`.
Bei HTTPS und außerhalb von Loopback wird es mit `Secure` gesetzt. Schreibzugriffe
mit Sitzungscookie erfordern den Header `X-BookCircle-Request: 1`. Das Frontend sendet ihn automatisch.

Die Sitzungstabelle wird über den Migrationsbefehl beim Backend-Setup eingerichtet.

## Testnutzer für die lokale Entwicklung

Mit `BOOKCIRCLE_DEV_AUTH=1` in der Projekt-`.env` und einem Backend-Neustart erscheint
die Auswahl „Dev-Nutzer“. In diesem Modus akzeptiert die API auch `X-User-Id`.
Frische lokale Seed-Daten legen alle drei Konten als Admins an. Der reguläre
Login funktioniert auch bei deaktiviertem Dev-Modus.

| Nutzer | E-Mail | Lokales Testpasswort | Rolle |
| --- | --- | --- | --- |
| Jana | `jana@example.com` | `adminTest123!` | Admin |
| Ben | `benjamin@example.com` | `adminTest123!` | Admin |
| Maxi | `maximilian@example.com` | `adminTest123!` | Admin |

Für ein bestehendes lokales Volume wende nach Einrichtung der Sitzungstabelle
das Seed-Update vom Projektstamm aus an. Es ersetzt nur Platzhalter-Passwörter.

```powershell
Get-Content -Raw db/init/04_seed_admin_passwords.sql |
    docker compose exec -T db psql -U bookcircle -d bookcircle -v ON_ERROR_STOP=1
```

Das gemeinsame Passwort ist für lokale Projekt- und Testdatenbanken gedacht.
Individuelle Passwörter lassen sich weiterhin im Ordner `backend` mit
`python -m app.identity.setup_dev_accounts` hinterlegen.

Nur Admins können Buchcover hinzufügen, ändern und löschen (JPEG, PNG oder WebP, maximal 2 MB).
Die Cover-Dateien liegen lokal in `backend/data/covers` (nicht im Repo), in der Datenbank stehen nur die Metadaten.

## Diskussionen im Lesekreis

Die API-Dokumentation listet die Diskussions-Endpunkte unter `discussion`.
Verwende eine angemeldete Sitzung oder im aktivierten Entwicklungsmodus den Header
`X-User-Id` eines Dev-Nutzers.

| Anfrage | Ergebnis |
| --- | --- |
| `GET /circles/{circle_id}/threads` | Sichtbare Threads des Lesekreises |
| `POST /circles/{circle_id}/threads` | Thread mit `title` und `page` aus der aktuell gelesenen Ausgabe anlegen |
| `GET /circles/{circle_id}/threads/{thread_id}` | Sichtbaren Thread mit Beiträgen laden |
| `POST /circles/{circle_id}/threads/{thread_id}/posts` | Beitrag mit `text` verfassen |
| `PUT /circles/{circle_id}/threads/{thread_id}/closure` | Eigene Diskussion für neue Beiträge schließen |
| `DELETE /circles/{circle_id}/threads/{thread_id}` | Diskussion mit Beiträgen als Kreisleitung löschen |

Die Liste sowie das Lesen und Beantworten einzelner Threads setzen eine Mitgliedschaft
und den nötigen Lesestand voraus. Die Abfrage vergleicht Seitenanteile ohne Rundung.
Threads hinter der Spoilergrenze fehlen in der Liste und liefern beim Lesen oder Antworten
`404`. Geschlossene Threads bleiben entsprechend dem Lesestand lesbar und liefern beim
Antworten `409`. Die Kreisleitung kann per API auch Threads hinter der eigenen Spoilergrenze
löschen, sofern die Thread-ID bekannt ist. In der Oberfläche erscheint die Löschoption bei sichtbaren Threads.
Bei älteren Threads ohne gespeicherte Autor-ID erscheint „Unbekannt“.

## Katalogpflege und persönliche Regale

In der React-Oberfläche öffnen die Navigationseinträge „Bücher“, „Meine Regale“ und
„Lesekreise“ jeweils eine eigene Seite. Im Katalog sind Suche und Formatfilter
direkt sichtbar. Admins können das Formular „Katalog bearbeiten“ öffnen.
Die Regalseite zeigt eigene Listen und deren Lesestatus. Die Lesekreisseite
unterstützt Gründung, Beitritt per Kreis-ID oder Suche nach Kreisname und Buchtitel,
Leseplan und Diskussionen im Kreis. Die Suche zeigt offene Kreise. Geschlossene
Kreise bleiben per Kreis-ID beitretbar. Im zweiten Schritt stehen die Ausgaben
des Kreis-Buchs zur Auswahl. Die Kreisleitung kann die Sichtbarkeit ändern und
Mitglieder entfernen. Entfernte Mitglieder können mit der Kreis-ID erneut beitreten.
Die drei Seiten sind direkt unter `/buecher`, `/regale` und `/lesekreise` erreichbar.

| Anfrage | Funktion |
| --- | --- |
| `GET /circles/discover?q=baskerville` | Offene Kreise nach Buch- oder Kreisname suchen |
| `GET /circles/{circle_id}/join-options` | Buch und auswählbare Ausgaben zum Kreis laden |
| `POST /circles/{circle_id}/memberships` | Mit einer passenden `edition_id` beitreten |
| `PUT /circles/{circle_id}/visibility` | Als Kreisleitung `is_open` setzen |
| `DELETE /circles/{circle_id}/memberships/{member_id}` | Als Kreisleitung ein anderes Mitglied entfernen |

Für einen kurzen Test zunächst als Ben anmelden, ein Buch in ein Regal legen
und einen Lesekreis zu „Der Hund von Baskerville“ gründen. Als Ben lässt sich
an einer bereits gelesenen Seite ein Thread eröffnen. Die Kreis-ID steht im
Detail des Kreises. Maxi kann mit dieser ID und eigener Ausgabe beitreten.
Ob der Thread sichtbar ist, richtet sich nach Maxis Lesefortschritt.

Unter `catalog` und `library` in Swagger stehen die folgenden Endpunkte.
Für Schreibzugriffe mit Sitzungscookie gilt der Header aus dem Abschnitt zur Anmeldung.

| Anfrage | Funktion |
| --- | --- |
| `GET /books?q=doyle&format=hardcover` | Im Titel und in Autorennamen suchen und Werke mit einem passenden Ausgabeformat filtern |
| `POST /books` | Als Admin ein Werk mit `title`, `authors` und erster `edition` anlegen |
| `PUT /books/{book_id}` | Als Admin Titel und Autoren bearbeiten |
| `POST /books/{book_id}/editions` | Als Admin eine weitere Ausgabe hinzufügen |
| `PUT /books/{book_id}/editions/{edition_id}` | Als Admin die Metadaten einer Ausgabe bearbeiten |
| `GET /shelves` und `POST /shelves` | Eigene Regale auflisten und ein Regal mit `name` anlegen |
| `GET /shelves/{shelf_id}` | Eigenes Regal mit Einträgen laden |
| `PUT /shelves/{shelf_id}/books/{book_id}` | Ein Werk ins eigene Regal legen oder seinen Status aktualisieren |
| `DELETE /shelves/{shelf_id}/books/{book_id}` | Ein Werk aus dem eigenen Regal entfernen |

Der Formatfilter prüft, ob das Werk eine entsprechende Ausgabe besitzt. Die Antwort
enthält weiterhin alle Ausgaben des gefundenen Werks. Regal-Einträge unterstützen
`want_to_read`, `reading` und `read`. Beim Abschluss eines Buchs setzt das Backend
dessen vorhandene Einträge in den Regalen der angemeldeten Person auf `read`.

## Datenbank

### Schema aktualisieren

Führe nach einem Pull mit Schemaänderungen im Ordner `backend` bei laufender
Datenbank `python -m app.shared.migrate` aus. Das Kommando nutzt standardmäßig
`DATABASE_URL` aus der Projekt-`.env`. Mit `BOOKCIRCLE_MIGRATION_DATABASE_URL`
kannst du eine separate Testdatenbank angeben.

Die nummerierten SQL-Dateien unter `db/migrations/` laufen in Dateinamenreihenfolge.
`public.bookcircle_migrations` speichert die ausgeführten Versionen. Das Kommando
führt offene Migrationen und ihre Einträge in einer gemeinsamen Transaktion aus.
Die erste Migration legt die Sitzungstabelle auch auf bestehenden Volumes an.

### Katalog-Testdaten ergänzen

Für mehr Auswahl im Katalog kann `db/init/05_catalog_examples.sql` auch auf ein
bestehendes lokales Volume angewendet werden. Die Datei enthält zwanzig zusätzliche
Werke mit Beispielausgaben. Ein erneuter Lauf erzeugt keine Duplikate.

```powershell
Get-Content -Raw db/init/05_catalog_examples.sql |
    docker compose exec -T db psql -U bookcircle -d bookcircle -v ON_ERROR_STOP=1 --single-transaction
```

### Testdaten zurücksetzen

Die Skripte in `db/init/` laufen nur bei einem leeren Volume. Für einen bewusst
gewählten Reset der lokalen Testdatenbank:

```
docker compose down -v
docker compose up -d
```

Achtung: Das löscht alle lokalen Datenbankdaten. Hochgeladene Cover-Dateien in `backend/data/covers`
bleiben liegen, gehören danach aber zu keinem Buch mehr und können gelöscht werden.
Führe nach dem Reset die Migrationen erneut aus.

Direkter Zugriff:

```
docker compose exec db psql -U bookcircle -d bookcircle
```

Oder mit einem Tool wie DBeaver: Host `localhost`, Port `5432`, Datenbank und Benutzer `bookcircle`,
Passwort aus der `.env`. Die Tabellen liegen in Schemas (`catalog.books`, `reading.progress`, ...),
Abfragen brauchen also immer das Schema.

## Häufige Probleme

| Problem                                             | Lösung                                                                                                                  |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `error during connect ... dockerDesktopLinuxEngine` | Docker Desktop starten und warten, bis die Engine läuft                                                                 |
| `port is already allocated` (5432)                  | Programm auf dem Port beenden oder in der `.env` `POSTGRES_PORT` ändern, dabei auch den Port in `DATABASE_URL` anpassen |
| Frontend zeigt "Backend nicht erreichbar"           | Läuft das Backend auf Port 8000?                                                                                        |
| Backend: Verbindungsfehler zur DB                   | Passwort in `DATABASE_URL` der `.env` prüfen, Host muss `localhost` sein; `docker compose ps` prüfen                    |
| `relation "books" does not exist`                   | Tabellen immer mit Schema schreiben: `catalog.books`                                                                    |
| Backend startet nicht nach `git pull`               | `pip install -r requirements.txt` bzw. `npm install`                                                                    |
| Lesekreise liefern HTTP 500 nach einem Update des Schemas | Bei laufender Datenbank in `backend` den Befehl `python -m app.shared.migrate` ausführen und die Seite neu laden |

---

# Git-Handout

Dieses Handout erklärt die Grundlagen von Git und den Umgang mit einem
gemeinsamen Repository im Team. Es wurde im Team über Branches und
Pull Requests erstellt.

## Inhalt

1. [Was ist Git und warum sollte man es verwenden?](#1-was-ist-git-und-warum-sollte-man-es-verwenden)
2. [Grundlegende Git-Befehle](#2-grundlegende-git-befehle)
3. [Branches und Merge-Konflikte](#3-branches-und-merge-konflikte)
4. [Git mit IntelliJ / PyCharm](#4-git-mit-intellij--pycharm)
5. [Nützliche Git-Tools und Plattformen](#5-nützliche-git-tools-und-plattformen)
6. [Beiträge der Teammitglieder](#6-beiträge-der-teammitglieder)

---

## 1. Was ist Git und warum sollte man es verwenden?

Git ist ein verteiltes Versionskontrollsystem. Es speichert Änderungen an Dateien (hier meist Quellcode) als Versionen, bei denen die Abfolge nachvollzogen werden kann. Weil das System verteilt ist, besitzt jede beteiligte Person eine vollständige Kopie des Projekts. Arbeiten ist dadurch auch offline möglich.

### Gründe für den Einsatz von Git

1. **Nachvollziehbarkeit:** Jede Änderung wird genau dokumentiert. Frühere Stände lassen sich jederzeit einsehen oder wiederherstellen.
2. **Sicheres Experimentieren:** Mit _Branches_ lassen sich neue Funktionen oder Ideen unabhängig voneinander entwickeln, ohne den stabilen Hauptstand zu gefährden.
3. **Zusammenarbeit:** Mehrere Personen können parallel am selben Projekt arbeiten. Git führt ihre Änderungen zusammen (Merge) und macht Konflikte sichtbar.
4. **Datensicherheit:** Durch die verteilte Struktur und die Synchronisation mit Repositories (hier GitHub) gehen Arbeitsstände kaum verloren.
5. **Etablierter Standard:** Git ist das am weitesten verbreitete Versionskontrollsystem. Viele Werkzeuge und Arbeitsabläufe, etwa Code-Reviews oder automatisierte Tests (CI/CD), bauen darauf auf.

---

## 2. Grundlegende Git-Befehle

### Die vier Orte, an denen sich Änderungen befinden

```
Arbeitsverzeichnis --git add--> Staging-Bereich --git commit--> Lokales Repository --git push--> Remote-Repository
```

- **Arbeitsverzeichnis:** die Dateien, an denen man gerade arbeitet.
- **Staging-Bereich:** Sammelstelle für Änderungen, die in den nächsten
  Commit aufgenommen werden sollen.
- **Lokales Repository:** die Historie auf dem eigenen Rechner.
- **Remote-Repository:** die gemeinsame Kopie auf einer Plattform wie GitHub.

### Einmalige Einrichtung

```
git config --global user.name "Vorname Nachname"
git config --global user.email "name@example.com"
```

Name und E-Mail-Adresse werden in jedem Commit gespeichert.

### Befehlsübersicht

| Befehl                   | Wirkung                                                                                                               | Beispiel                                        |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| `git init`               | Legt in einem Ordner ein neues, leeres lokales Repository an.                                                         | `git init`                                      |
| `git clone <url>`        | Kopiert ein bestehendes Remote-Repository samt Historie in einen neuen Ordner und richtet `origin` automatisch ein.   | `git clone https://github.com/user/projekt.git` |
| `git status`             | Zeigt, welche Dateien geändert, vorgemerkt oder noch nicht versioniert sind.                                          | `git status`                                    |
| `git add <datei>`        | Merkt Änderungen für den nächsten Commit vor (Staging).                                                               | `git add README.md`                             |
| `git commit -m "<text>"` | Speichert die vorgemerkten Änderungen als Commit im lokalen Repository.                                               | `git commit -m "docs: add section on branches"` |
| `git push`               | Überträgt lokale Commits ins Remote-Repository. Beim ersten Push eines neuen Branches: `git push -u origin <branch>`. | `git push -u origin docs/handout-branches`      |
| `git pull`               | (Maxi ausfüllen per commit)                                                                                           |                                                 |
| `git log`                | (Jana ausfüllen per commit)                                                                                           |                                                 |
| `git diff`               | Zeigt Änderungen im Arbeitsverzeichnis, die noch nicht gestaged sind. Mit `--staged` die vorgemerkten Änderungen.     | `git diff --staged`                             |

### Typischer Ablauf

```
git status                       # Was hat sich geändert?
git add datei.md                 # Änderung vormerken
git diff --staged                # Vorgemerkte Änderung prüfen
git commit -m "docs: add intro"  # Festhalten
git push                         # Ins Remote-Repository übertragen
```

### Gute Commits

- Ein Commit sollte **eine zusammengehörende Änderung** enthalten.
- Die Nachricht beschreibt, **was und warum** geändert wurde, und steht
  im Imperativ (z. B. `add`, `fix`, nicht `added`).
- Dateien, die nicht ins Repository gehören (Passwörter, `.env`-Dateien,
  Build-Ordner, IDE-Einstellungen), werden über eine `.gitignore`
  ausgeschlossen. Wichtig: Was einmal committet wurde, bleibt in der
  Historie, auch wenn es später gelöscht wird.

---

## 3. Branches und Merge-Konflikte

### Was ist ein Branch?

Ein Branch ist eine **eigene Entwicklungslinie**. Man arbeitet darin an
einer Aufgabe, ohne den stabilen Hauptstand (`main`) zu verändern.
Ist die Arbeit fertig, wird der Branch in `main` zusammengeführt
(**Merge**).

**Warum Branches?**

- Jede Person kann parallel an etwas anderem arbeiten.
- `main` bleibt stabil und lauffähig.
- Änderungen lassen sich vor dem Zusammenführen prüfen (Review).

### Wichtige Befehle

| Befehl                 | Wirkung                                                     |
| ---------------------- | ----------------------------------------------------------- |
| `git branch`           | Listet lokale Branches, der aktive ist markiert.            |
| `git switch -c <name>` | Legt einen neuen Branch an und wechselt direkt hinein.      |
| `git switch <name>`    | Wechselt auf einen bestehenden Branch.                      |
| `git merge <name>`     | Führt den genannten Branch in den aktuell aktiven zusammen. |
| `git branch -d <name>` | Löscht einen Branch, der bereits gemerged wurde.            |

Ältere Git-Versionen kennen `git switch` noch nicht. Dort entspricht
`git checkout -b <name>` bzw. `git checkout <name>` dem gleichen Zweck.

### Arbeitsablauf mit Pull Requests

1. Neuen Branch von `main` anlegen: `git switch -c docs/mein-thema`
2. Änderungen vornehmen und in mehreren kleinen Commits festhalten.
3. Branch pushen: `git push -u origin docs/mein-thema`
4. Auf der Plattform einen **Pull Request (PR)** von diesem Branch nach
   `main` eröffnen.
5. Teammitglieder prüfen die Änderungen (**Review**), kommentieren und
   genehmigen sie.
6. Nach der Freigabe wird der PR in `main` gemerged.

Branch-Namen sollten sprechend sein und einer Konvention folgen,
z. B. `docs/handout-branches` oder `feature/book-search`.

### Merge-Konflikte

Ein Konflikt entsteht, wenn zwei Branches **dieselbe Stelle einer Datei**
unterschiedlich verändert haben und Git nicht entscheiden kann, welche
Version gelten soll. Das ist normal und kein Fehler.

Git markiert die betroffene Stelle in der Datei:

```
Version aus dem aktuellen Branch
```

**So wird ein Konflikt gelöst:**

1. `git status` zeigt, welche Dateien betroffen sind (`both modified`).
2. Datei öffnen und entscheiden: eine Version behalten, die andere
   behalten oder beide sinnvoll kombinieren.
3. Die Markierungen `<<<<<<<`, `=======` und `>>>>>>>` vollständig
   entfernen.
4. Datei mit `git add <datei>` als gelöst markieren.
5. Den Merge mit `git commit` abschließen.

Wer den Merge lieber abbrechen möchte, kann mit `git merge --abort`
zum Stand vor dem Merge zurückkehren.

**Konflikte vermeiden:**

- Kleine Änderungen und regelmäßig in `main` integrieren.
- Im Team absprechen, wer an welcher Datei oder welchem Abschnitt
  arbeitet.
- Vor Beginn neuer Arbeit den aktuellen Stand von `main` holen.

---

## 4. Git mit IntelliJ / PyCharm

IntelliJ IDEA und PyCharm haben Git-Unterstützung eingebaut, man muss
nicht zwingend die Kommandozeile verwenden. Die Menüs unterscheiden sich
je nach Version leicht (ältere Versionen zeigen das Menü als **VCS**,
neuere als **Git**).

### Local Repository und Remote Repository

- Das **Local Repository** liegt auf dem eigenen Rechner im Projektordner
  (versteckter Ordner `.git`). Commits landen zunächst nur dort.
- Das **Remote Repository** liegt auf einer Plattform wie GitHub und wird
  über einen Namen angesprochen, standardmäßig `origin`.
- Zwischen beiden wird per **Push** (lokal nach remote) und **Pull** bzw.
  **Update** (remote nach lokal) synchronisiert.

### Wichtige Funktionen

| Aufgabe                                             | Vorgehen in der IDE                                                                                                                           |
| --------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Projekt aus Remote holen                            | Beim Start bzw. im Menü _Get from Version Control_ bzw. _Clone_ wählen und die Repository-URL eingeben.                                       |
| Bestehendes Projekt unter Versionskontrolle stellen | Im Menü _Git_ bzw. _VCS_ die Option zum Anlegen eines Git-Repositorys wählen.                                                                 |
| Änderungen committen                                | Fenster **Commit** öffnen (Standard-Tastenkürzel `Strg+K`), Dateien auswählen, Nachricht schreiben, _Commit_.                                 |
| Änderungen pushen                                   | Menü _Git → Push_ (Standard-Tastenkürzel `Strg+Shift+K`).                                                                                     |
| Änderungen vom Remote holen                         | Menü _Git → Pull_ bzw. _Update Project_.                                                                                                      |
| Branch wechseln oder anlegen                        | Branch-Anzeige in der Titel- bzw. Statusleiste anklicken, dann _New Branch_ oder einen Branch auswählen.                                      |
| Konflikte lösen                                     | Bei einem Konflikt öffnet die IDE einen Merge-Dialog mit drei Ansichten (links eigene Version, rechts die andere, in der Mitte das Ergebnis). |
| Historie ansehen                                    | Fenster **Git** bzw. **Version Control** mit dem Reiter _Log_.                                                                                |
| Remote verwalten                                    | Menü _Git → Manage Remotes_.                                                                                                                  |

Dateien, die nicht versioniert werden sollen, trägt man in die
`.gitignore` ein. Die IDE zeigt ignorierte Dateien in der Projektansicht
farblich abgesetzt an.

Ein Konto der Plattform (z. B. GitHub) lässt sich in den Einstellungen
unter _Version Control_ hinterlegen, damit Push und Clone ohne manuelle
Zugangsdaten funktionieren.

---

## 5. Nützliche Git-Tools und Plattformen

Wenn man mit Git arbeitet gibt es viele nützliche Tools. Diese können in zwei Zwecke eingeordnet werden:

### 5.1 Plattformen für Git Repositories

- GitHub: Weit verbreitete Plattform, welche öffentliches Hosting von Repositories erlaubt und organisationsübergreifende Zusammenarbeit ermöglichen kann.
- GitLab: Eine weitere weit verbreitete Plattform zum hosten eigener Repositories und Unternehmensinterner Plattformen.
- Bitbucket: Proprietäre Lösung der Firma Atlassian, welche insbesondere in Zusammenarbeit mit anderen Atlassian-Systemen interessant ist. ein Beispiel wäre hier Jira, oder Confluence.

### 5.2 Programme zum Arbeiten mit Git

- GitHub Desktop: Eine lokale Gui für die Verwendung von Git.
- Sourcetree: Eine Atlassian Anwendung zur Visualisierung von Git Repositories.
- Visual Studio Code: Eine mächtige Entwicklungsumgebung mit bereits verbauten Git-Features.

#### 5.2.2 Tools und deren Verwendung

| Verwendung        | Tool                                  |
| ----------------- | ------------------------------------- |
| Code-Hosting      | GitHub, GitLab                        |
| Code-Editor       | VS Code, IntelliJ IDEA, Vim           |
| Git-GUI           | GitHub Desktop, GitKraken, Sourcetree |
| CI/CD             | GitHub Actions, GitLab CI/CD, Jenkins |
| Projektmanagement | Jira, GitHub Issues, GitLab Issues    |

---

## 6. Beiträge der Teammitglieder

| Teammitglied | Beitrag           |
| ------------ | ----------------- |
| Ben          | Kapitel 2 / 3 / 4 |
| Maxi         | Kapitel 5         |
| Jana         | Kapitel 1         |

---

# CI/CD in BookCircle

## Grundbegriffe

- **Continuous Integration (CI):** Jede Änderung wird automatisch gebaut und getestet.
- **Continuous Delivery:** Jede grüne Änderung ist jederzeit auslieferbar, das Release erfolgt manuell.
- **Continuous Deployment:** Jede grüne Änderung wird automatisch ausgeliefert.

Aktuell setzen wir CI um. Ein automatisches Deployment gibt es noch nicht.

## Entscheidung: GitHub Actions

Wir nutzen **GitHub Actions** als CI-Plattform.

**Begründung:**

- Das Repository liegt bereits auf GitHub, es ist keine zusätzliche Plattform oder Anmeldung nötig.
- Für öffentliche Repositories ist es kostenlos.
- Pull Requests und Branch-Schutz sind direkt integriert, Pipeline-Ergebnisse erscheinen im PR.
- Die Konfiguration liegt als YAML im Repo und wird damit versioniert und im PR nachvollziehbar.

**Verworfene Alternativen:** GitLab CI (würde einen Plattformwechsel erfordern), Jenkins (benötigt einen eigenen Server, für den Projektumfang zu aufwendig), Travis CI (wird kaum noch genutzt).

## Aufbau der Pipeline

Datei: `.github/workflows/ci.yml`

- **Trigger:** Push auf jeden Branch und Pull Requests. Ein Push mit offenem Pull Request kann beide Läufe auslösen.
- **Job `backend`:** Python 3.14 einrichten, Abhängigkeiten installieren, Build-Check (App importierbar), Tests mit `pytest` und Coverage ausführen. Der Check schlägt fehl, wenn ein Test rot ist oder die Coverage unter 80 % liegt.
- Die Python-Version in der Pipeline entspricht der lokal genutzten, damit CI und Entwicklung dasselbe testen.
- **Job `frontend`:** Node.js 22 einrichten, Abhängigkeiten aus dem Lockfile installieren, Lint ausführen und das Vite-Produktionsbundle bauen.

## Tests (`backend/tests/`)

Die regulären Tests verwenden In-Memory-Fakes für Repositories und Dateispeicher (`tests/fakes.py`).
Die PostgreSQL-Integrationstests verwenden eine separate Testdatenbank. Die
API- und Migrationstests setzen ihre Änderungen per Rollback zurück. Der Test für
parallele Beitritte nutzt zwei echte Transaktionen und räumt seine Testdatensätze
anschließend auf.

| Datei                  | Prüft                                                                  |
| ---------------------- | ---------------------------------------------------------------------- |
| `test_main.py`         | Health-Endpunkt, unbekannte Route liefert 404                          |
| `test_api.py`          | alle Endpunkte des Catalog-Routers, Admin-Prüfung, Fehlerformat        |
| `test_catalog.py`      | Buch und Ausgaben, Cover-Upload (Typ, Größe), Dateispeicher            |
| `test_reading.py`      | Lesefortschritt, Ausgabenwechsel, Events                               |
| `test_circles.py`      | Lesekreise, Leseplan, Gruppenfortschritt, Beitritt mit eigener Ausgabe |
| `test_discussion.py`   | Threads, Beiträge, Spoiler-Schutz                                      |
| `test_book_position.py`| Umrechnung Seite ↔ Promille                                            |
| `test_architecture.py` | keine Import-Zyklen, Contexts unabhängig, Domain ohne Frameworks       |
| `test_circle_api_postgres.py` | Lesekreise, parallele Beitritte, Spoiler-Schutz, Anmeldung, Migrationen, Katalogpflege und Regale gegen PostgreSQL |

Die Coverage wird mit `pytest-cov` gemessen (Einstellungen in `backend/.coveragerc`). Liegt sie unter 80 %, schlägt der Testlauf fehl.

## Branching und Pull Requests

Änderungen werden per Pull Request nach `main` übernommen. Vor dem Merge sollen
die Checks `backend` und `frontend` erfolgreich sein. Ob GitHub das technisch
erzwingt, hängt von den Branch-Regeln des Repositories ab.

## Deployment-Überlegungen (nicht umgesetzt)

**Wie ein Deployment aussehen könnte:** Nach dem Merge in `main` könnte die Pipeline ein Docker-Image bauen und es automatisch auf einer Hosting-Plattform ausrollen.

**Wo und mit welcher Plattform das möglich wäre:**

| Option                                           | Vorteil                                         | Nachteil                                                |
| ------------------------------------------------ | ----------------------------------------------- | ------------------------------------------------------- |
| Managed Hosting (z. B. Render, Railway)          | wenig Aufwand, Deploy direkt aus GitHub möglich | Kostenlimits, Kaltstarts im Gratis-Tarif                |
| Eigener Server (VPS mit Docker)                  | volle Kontrolle                                 | Wartung und Sicherheit müssten selbst übernommen werden |
| Statisches Hosting fürs Frontend (z. B. Netlify) | kostenlos, einfach                              | nur für das Frontend geeignet                           |
