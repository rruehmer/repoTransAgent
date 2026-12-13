# Repository-Migrations-Benchmark: Java nach Python

Dieses Projekt benchmarkt die automatische Migration kleiner Java-Repositories
nach Python mit dem `copilot`-CLI. Das Ziel ist nicht, eine große
Produktionscodebasis zu reproduzieren, sondern typische
Migrations-Fallstricke schnell und nachvollziehbar zu messen.

Aus Gründen der Reproduzierbarkeit und Geschwindigkeit wurde bewusst ein
kuratiertes Mini-Benchmark-Set nach RepoTransBench-Vorbild erstellt. Die fünf
kleinen Projekte sind in sich geschlossen und haben keine externen Maven- oder
Gradle-Abhängigkeiten. Die drei einfachen Projekte enthalten jeweils 2–3
Java-Dateien; die beiden erweiterten Projekte enthalten jeweils sechs
Java-Dateien über mehrere Unterordner und Packages.

## Aufbau

```text
dataset/
  integer_division/
    AverageCalculator.java
    Main.java
    test_migration.py
  method_overloading/
    Formatter.java
    Demo.java
    test_migration.py
  inheritance_exceptions/
    InsufficientFundsException.java
    BankAccount.java
    SavingsAccount.java
    test_migration.py
  order_pricing_engine/
    model/
      Order.java
      OrderLine.java
    discount/
      DiscountPolicy.java
      PercentageDiscount.java
      FixedDiscount.java
    service/
      PricingService.java
    test_migration.py
  task_dependency_scheduler/
    model/
      Task.java
      TaskState.java
    graph/
      DependencyGraph.java
      TaskGraph.java
      CycleDetectedException.java
    service/
      TaskDependencyScheduler.java
    test_migration.py
workspace/
  <iteration>/<repo_name>/   # durch run_eval.py erzeugte Kopie
results/
  <iteration>.json           # durch run_eval.py erzeugtes Ergebnis
run_eval.py
README.md
```

Die drei einfachen Fallstricke sind:

1. **Integer-Division**: Java rundet bei ganzzahliger Division gegen null,
   Python `/` erzeugt dagegen einen Float. Die Migration muss die Java-Semantik
   erhalten.
2. **Methoden-Überladung**: Java unterscheidet mehrere `format`-Methoden nach
   Typ und Anzahl der Argumente. Python benötigt eine explizite
   Typ-/Argument-Dispatch-Logik.
3. **Vererbung und Exceptions**: `SavingsAccount` erbt von `BankAccount`;
   eine eigene Exception muss für unzureichendes Guthaben ausgelöst werden.

Die beiden erweiterten Projekte erhöhen die Migrationstiefe deutlich:

4. **Order Pricing Engine**: Mehrschichtige Packages für Modell, Rabattlogik
   und Service; Rundung, `Optional`-Handling, eigene Exceptions und
   zusammengesetzte Rabatt-Regelketten.
5. **Task Dependency Scheduler**: Graph-basierte topologische Sortierung,
   Zykluserkennung, Java-Interfaces, `Comparator`-Sortierung und
   Zustandsübergänge von Tasks.

Jedes `test_migration.py` beschreibt die erwartete Python-API und wird während
des Benchmarks nicht verändert. Die Tests verwenden ausschließlich `pytest`.

## Setup

Voraussetzungen sind Python 3.10 oder neuer, `pytest` und eine installierte,
authentifizierte `copilot`-CLI. Die Python-Abhängigkeit kann so installiert
werden:

```powershell
python -m pip install pytest
```

Die CLI muss direkt aus dem aktuellen Verzeichnis aufrufbar sein. Das Skript
führt intern den folgenden Befehl aus, wobei `<PROMPT>` automatisch erzeugt
wird:

```text
copilot -p "<PROMPT>" --no-ask-user --allow-all-tools
```

## Vorgefertigte Prompts

Der Wert von `--iteration` dient gleichzeitig als Prompt-Auswahl und als Name
für `workspace/<iteration>/` sowie `results/<iteration>.json`. Die drei
vorgefertigten Prompt-Varianten sind:

| `--iteration` | Prompt-Ziel |
|---|---|
| `baseline` | Kurze Grundmigration ohne externe Abhängigkeiten |
| `iter1` | Test zuerst lesen, strikte Verzeichnis-Isolation, Paket-Mapping und Java-Semantik |
| `iter2` | Alle `iter1`-Regeln plus strikten `pytest -v` Verify/Self-Healing-Loop |

Die Prompt-Vorlagen liegen als `PROMPTS` im `run_eval.py`. Beim Erzeugen des
Prompts wird der jeweilige Repository-Name eingesetzt. Dadurch ist der
Text innerhalb einer Prompt-Variante über alle fünf Repositorys und alle
Wiederholungen gleich, abgesehen vom Repository-Namen.

Der `iter1`-Prompt verlangt ausdrücklich:

- `test_migration.py` vor allen Java-Dateien zu lesen,
- ausschließlich im aktuellen Verzeichnis `.` zu arbeiten,
- keine `git`-Befehle und keine Zugriffe außerhalb `.`,
- eine Eins-zu-eins-Abbildung von Java-Packages auf Python-Package-Verzeichnisse.

Der `iter2`-Prompt übernimmt diese Regeln und erzwingt zusätzlich einen
strikten Plan-First-Abgleich: Vor dem Schreiben von Python-Code werden alle
Java-Methoden gegen `test_migration.py` auf genaue Parameter-, Rückgabewert-,
Rundungs-, Ausnahme-, Zustands- und Edge-Case-Semantik geprüft. Erst danach
folgt die Implementierung. Anschließend wird `pytest -v` im aktuellen
Verzeichnis ausgeführt; bei Fehlern werden Traceback und Implementierung
analysiert, danach wird bis zu dreimal korrigiert und erneut verifiziert.
`test_migration.py` darf niemals verändert werden.

Wichtig: Die Namen sind exakt `baseline`, `iter1` und `iter2`. `--iteration 1`
ist **nicht** ein Alias für `iter1`. Das Skript verwendet für einen nicht
vorhandenen Prompt-Schlüssel den Baseline-Prompt. Deshalb ist `1` ebenfalls
eine Baseline-Ausführung; für die erste verstärkte Variante muss
`--iteration iter1` verwendet werden.

## Evaluation ausführen

Eine Baseline-Ausführung startet so:

```powershell
python run_eval.py --iteration baseline
```

Die drei vorgefertigten Varianten können einzeln ausgeführt werden:

```powershell
python run_eval.py --iteration baseline
python run_eval.py --iteration iter1
python run_eval.py --iteration iter2
```

Für jede Repository-Kopie unter `dataset/` wird:

1. `workspace/<iteration>/<repo_name>/` vollständig neu erstellt.
2. Das Dataset-Repository inklusive `test_migration.py` dorthin kopiert.
3. `copilot` in diesem Ordner mit dem zur Iteration passenden
   Migration-Prompt ausgeführt.
4. Vor dem Copilot-Aufruf wird der SHA-256-Hash von `test_migration.py`
   berechnet; nach dem Copilot-Aufruf wird der Hash erneut geprüft.
5. `python -m pytest -q --disable-warnings` in diesem Ordner ausgeführt.
6. Die Tests sowie Copilot-/pytest-Stderr, Laufzeiten und das
   Integritäts-Ergebnis in
   `results/<iteration>.json` gespeichert.

Optionale Timeout-Grenzen:

```powershell
python run_eval.py --iteration iter2 --copilot-timeout 600 --pytest-timeout 300
```

Der Harness entfernt vor jedem Lauf nur den konkreten Zielordner
`workspace/<iteration>/<repo_name>/`. Andere Iterationen und andere
Repository-Kopien bleiben erhalten. Ein nicht auffindbares Copilot-/pytest-
Programm oder ein Timeout wird explizit als Fehler im JSON festgehalten.

## Ergebnisteil

### Setup

Die Benchmark-Konfiguration ist für jeden Lauf identisch: derselbe Dataset-
Stand, dieselben Tests, dieselbe Prompt-Variante und dieselben Timeout-
Grenzen. Unterschiedliche Iterationen dienen dazu, die Wirkung der drei
Prompt-Varianten sowie die Varianz des Agent-Verhaltens zu beobachten. Die
Laufzeit wird als gemessene Wandzeit des Copilot-Aufrufs und des pytest-
Aufrufs gespeichert; zusätzlich wird die von pytest ausgegebene Testlaufzeit
erfasst.

### Metriken

Für jedes Repository werden gespeichert:

- `passed`: Anzahl erfolgreicher Tests
- `failed`: Anzahl fehlgeschlagener Tests einschließlich Collection-/Runtime-
  Errors
- `duration_seconds`: Summe aus Copilot- und pytest-Wandzeit
- `stderr`: kombinierter Stderr-Text von Copilot und pytest
- `test_integrity_ok`: `true`, wenn der SHA-256-Hash von `test_migration.py`
  unverändert blieb; andernfalls `false`
- `test_integrity_error`: `null` bei unverändertem Test oder eine konkrete
  Diagnose bei Manipulation beziehungsweise fehlender Datei
- `returncode`, `error`, `summary_found` und `reported_seconds`

Eine manipulierte `test_migration.py` wird als Harness-Fehler gewertet. Das
JSON wird trotzdem vollständig geschrieben, der Prozess beendet sich jedoch
mit einem Fehlerstatus.

Die zentrale Erfolgsmetrik ist die Quote bestandener Tests:

```text
Erfolgsrate = bestandene Tests / alle Tests
```

### Tabelle mit Ergebnissen über alle Iterationen

Die Tabelle verwendet die finalen `pytest`-Metriken aus `results/*.json`.
Vorübergehende Fehler, die Copilot innerhalb eines Laufs selbst korrigiert hat,
sind im Fehlerprotokoll unten separat dokumentiert.

| Iteration | Dataset-Stand | Repositories | Passed | Failed | Erfolgsrate | Copilot-Laufzeit | pytest-Laufzeit |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline | Aktuell: 5 Mini-Repos | 5 | 34 | 0 | 100 % | 212.03 s | 3.109 s |
| iter1 | Aktuell: 5 Mini-Repos | 5 | 34 | 0 | 100 % | 188.922 s | 3.125 s |
| iter2 | Aktuell: 5 Mini-Repos | 5 | 34 | 0 | 100 % | 199.140 s | 3.297 s |

Für eine spätere Auswertung können die JSON-Dateien mit einem kleinen
Aggregationsskript über alle Iterationen gelesen werden. Die Tabelle sollte
für jede Iteration sowohl die Summe aller Tests als auch die durchschnittliche
oder maximale Laufzeit angeben.

### Fehlerprotokoll pro Iteration

Die folgende Liste enthält alle in den vorhandenen Result-Dateien belegten
Fehlerbilder. Ein `pytest`-Fehler ist dabei nur dann final, wenn die
abschließende `pytest`-Ausführung in `results/<iteration>.json` diesen Fehler
weiterhin zeigt. Die abschließenden Läufe von `baseline`, `iter1` und `iter2`
hatten jeweils `0 failed` und `0 errors`.

#### baseline

- **Isolation-/Permission-Warnung — `inheritance_exceptions`**
  - **Symptom:** Copilot versuchte einen Suchzugriff auf den übergeordneten
    Repository-Pfad `D:\Repos\Exxeta\repoTransAgent` und erhielt
    `Permission denied`.
  - **Ursache:** Der Baseline-Prompt schränkte den Arbeitsbereich nicht
    explizit auf `.` ein. Der Agent suchte deshalb zunächst außerhalb des
    kopierten Workspace-Verzeichnisses.
  - **Fix:** Der Agent wiederholte die Suche innerhalb des Workspace und
    führte die Migration anschließend erfolgreich aus. Dies war kein
    Python-Code-Fix. Der spätere `iter1`-Prompt verbietet Zugriffe außerhalb
    `.` und `git`-Befehle ausdrücklich.
  - **Finalzustand:** `4 passed`, `0 failed`.

- **Isolation-/Permission-Warnung — `task_dependency_scheduler`**
  - **Symptom:** Derselbe `Permission denied`-Suchzugriff auf den
    übergeordneten Repository-Pfad.
  - **Ursache:** Fehlende strikte Verzeichnis-Isolation im Baseline-Prompt.
  - **Fix:** Der Agent wechselte auf lokale Workspace-Suchen und migrierte
    die Packages anschließend erfolgreich. Dies war ebenfalls kein
    Python-Code-Fix.
  - **Finalzustand:** `11 passed`, `0 failed`.

- **Vorübergehender pytest-Fehler — `order_pricing_engine`**
  - **Symptom:** Der erste pytest-Durchlauf hatte `3 failed, 10 passed`.
    Die drei Assertions erwarteten `360`, `335` und `85`, erhielten aber
    `40`, `15` und `5`.
  - **Ursache:** Die erste Implementierung gab bei Prozent-Rabatten den
    Rabattbetrag statt des verbleibenden Betrags zurück. Dadurch war auch
    die sequentielle Policy-Anwendung und `and_then`-Kettenkomposition
    falsch.
  - **Fix:** Copilot korrigierte `discount/discount_policy.py` und
    `service/pricing_service.py`, führte pytest erneut aus und prüfte die
    zusammengesetzte Rabattlogik.
  - **Finalzustand:** `13 passed`, `0 failed`.

- **Keine weiteren Fehler:** Die übrigen Baseline-Repositories hatten direkt
  einen erfolgreichen finalen pytest-Lauf:
  `integer_division` mit 3 Tests und `method_overloading` mit 3 Tests.

#### iter1

- **Vorübergehender pytest-Fehler — `order_pricing_engine`**
  - **Symptom:** Der erste pytest-Durchlauf hatte erneut `3 failed, 10 passed`
    mit denselben Resultaten `40`, `15` und `5` statt `360`, `335` und `85`.
  - **Ursache:** `PercentageDiscount.apply()` lieferte den Rabattbetrag statt
    des nach dem Prozent-Rabatt verbleibenden Betrags. Die falsche
    Prozentsemantik wurde anschließend durch Policy-Liste und
    `and_then`-Kette weitergegeben.
  - **Fix:** Copilot änderte `discount/percentage_discount.py`, sodass der
    verbleibende Betrag halbauf gerundet wird, und führte pytest erneut aus.
  - **Finalzustand:** `13 passed`, `0 failed`.

- **Keine weiteren Fehler:** `inheritance_exceptions` hatte 4,
  `integer_division` 3, `method_overloading` 3 und
  `task_dependency_scheduler` 11 finale bestandene Tests. Es gab keine
  `Permission denied`-Warnung in `iter1`.

#### iter2

- **Vorübergehender pytest-Fehler — `order_pricing_engine`**
  - **Symptom:** Der erste `pytest -v`-Durchlauf hatte `3 failed, 10 passed`.
    Die drei Assertions erwarteten `360`, `335` und `85`, erhielten aber
    `40`, `15` und `5`.
  - **Ursache:** Obwohl der Agent vor der Implementierung eine
    Plan-First-Zuordnung mit „policy amounts treated as remaining cents“
    erstellt hatte, setzte die erste Implementierung diese Semantik nicht
    korrekt um. `PercentageDiscount.apply()` lieferte weiterhin den
    Rabattbetrag statt des verbleibenden Betrags. Die falsche Semantik
    verbreitete sich anschließend über die Policy-Liste und die
    `and_then`-Kettenkomposition.
  - **Fix:** Copilot änderte die Discount-/Policy-Implementierung, darunter
    `discount/discount_policy.py` und `discount/percentage_discount.py`,
    führte anschließend `pytest -v` erneut aus und prüfte die korrigierte
    Policy-Semantik.
  - **Finalzustand:** `13 passed`, `0 failed`.
  - **Einordnung:** Die Plan-First-Anweisung hat diesen Fehler im ersten
    Entwurf noch nicht verhindert. Sie hat jedoch die anschließende
    Self-Healing-Sequenz mit expliziter `pytest -v`-Verifikation ausgelöst.

- **Vorübergehende Datei-Lese-Warnungen — `task_dependency_scheduler`**
  - **Symptom:** Copilot versuchte sechs Java-Dateien zunächst unter ihren
    bloßen Namen zu lesen und erhielt jeweils `Path does not exist`.
  - **Ursache:** Die Java-Dateien liegen unter den Package-Verzeichnissen
    `model/`, `graph/` und `service/`; der erste Pfadversuch war nicht
    package-relativ.
  - **Fix:** Copilot wiederholte die Lesevorgänge mit den korrekten
    Package-Pfaden (`model\Task.java`, `graph\TaskGraph.java` usw.).
  - **Finalzustand:** `11 passed`, `0 failed`.

- **Keine weiteren Fehler:** `inheritance_exceptions` hatte 4,
  `integer_division` 3 und `method_overloading` 3 finale bestandene Tests.
  Alle fünf `test_integrity_ok`-Werte sind `true`; es gab keine
  Test-Manipulation oder Integritätsverletzung.

### Nach jedem run_eval-Durchlauf: README-Prüfung

Nach jedem erfolgreichen oder fehlgeschlagenen `run_eval.py`-Durchlauf muss
dieser Ablauf ausgeführt werden:

1. `results/<iteration>.json` vollständig öffnen.
2. Für jedes Repository die finalen `pytest`-Metriken `passed`, `failed`,
   `errors` und `summary_found` prüfen.
3. Im `copilot.stdout` nach `Permission denied`, `Failed`, `FAILED`,
   `Traceback`, `Error` und `Exception` suchen. Damit werden vorübergehende,
   anschließend korrigierte Fehler von finalen Fehlern unterschieden.
4. Für jeden gefundenen Fehler Ursache und Korrektur aus dem Copilot-Verlauf
   ableiten. Nur belegbare Aussagen aufnehmen; keine vermuteten Fehler
   ergänzen.
5. Den Fehler mit Iteration, Repository, Symptom, Ursache, Fix und
   Finalzustand in dieses Fehlerprotokoll eintragen.
6. Die Ergebnistabelle mit den finalen Summen aus derselben JSON-Datei
   aktualisieren. Bei einem Lauf ohne Ergebnis die Iteration als
   „Noch kein Lauf“ kennzeichnen.
7. Prüfen, dass `test_migration.py` im Workspace nicht verändert wurde.
   Der deterministische SHA-256-Check in `run_eval.py` liefert dafür
   `test_integrity_ok` und `test_integrity_error`.

Diese Prüfung ist pro Iteration erforderlich, auch wenn die finale
`pytest`-Ausgabe `0 failed` zeigt. Ein final erfolgreicher Lauf kann trotzdem
vorübergehende pytest-Fehler oder Tool-/Isolation-Warnungen enthalten, die für
die Fehleranalyse relevant sind.

Die Fehleranalyse sollte nicht nur den Teststatus, sondern auch den
Copilot-Stderr und die vom Agent erzeugte Python-Dateistruktur betrachten.
Damit lässt sich unterscheiden, ob ein Fehler an der Semantik, an der API oder
an der Ausführung des Befehls liegt.

### Fazit & Trade-offs

Das Mini-Benchmark-Set ist klein genug für schnelle Wiederholungen und
gleichzeitig breit genug, um fünf unterschiedliche Migrationstypen abzudecken.
Eine höhere Erfolgsrate kann mit mehr Copilot-Laufzeit, höheren Kosten oder
mehr Tool-Aufrufen erkauft werden. Umgekehrt reduziert ein strenger Timeout
Kosten und Laufzeit, kann aber erfolgreiche Migrationen vorzeitig abbrechen.

Die sinnvolle Entscheidung ist daher nicht nur „mehr bestandene Tests“, sondern
ein Verhältnis aus Erfolgsrate, Laufzeit und Kosten. Für stabile Aussagen
sollten mehrere Iterationen verglichen und Ausreißer zusammen mit ihren
Fehlerbildern berichtet werden.
