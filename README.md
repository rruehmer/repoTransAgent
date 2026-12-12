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
strikten Verify/Self-Healing-Loop: Nach der Implementierung wird `pytest -v`
im aktuellen Verzeichnis ausgeführt; bei Fehlern werden Traceback und
Implementierung analysiert, danach wird bis zu dreimal korrigiert und erneut
verifiziert. `test_migration.py` darf niemals verändert werden.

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
4. `python -m pytest -q --disable-warnings` in diesem Ordner ausgeführt.
5. Die Tests sowie Copilot-/pytest-Stderr und Laufzeiten in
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
- `returncode`, `error`, `summary_found` und `reported_seconds`

Die zentrale Erfolgsmetrik ist die Quote bestandener Tests:

```text
Erfolgsrate = bestandene Tests / alle Tests
```

### Tabelle mit Ergebnissen über alle Iterationen

Der vorhandene historische Baseline-Lauf wurde noch mit dem alten,
drei-Projekt-Dataset ausgeführt. Seine Werte sind deshalb nicht direkt mit
Läufen des erweiterten fünf-Projekt-Datasets vergleichbar.

| Iteration | Dataset-Stand | Repositories | Passed | Failed | Erfolgsrate | Copilot-Laufzeit | pytest-Laufzeit |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline | Historisch: 3 Mini-Repos | 3 | 10 | 0 | 100 % | 100.25 s | 1.80 s |

Für eine spätere Auswertung können die JSON-Dateien mit einem kleinen
Aggregationsskript über alle Iterationen gelesen werden. Die Tabelle sollte
für jede Iteration sowohl die Summe aller Tests als auch die durchschnittliche
oder maximale Laufzeit angeben.

### Konkrete Beispiele aus der Fehleranalyse

Diese Beispiele sind typische Fehlerbilder, die nach einem Lauf anhand der
jeweiligen `stderr`- und pytest-Ausgabe geprüft werden sollten:

- **Integer-Division**: Eine Python-Implementierung mit `/` liefert bei
  `average(-5, 0)` einen Float statt `-2`. Der Test erkennt die Abweichung
  von der Java-Semantik.
- **Methoden-Überladung**: Eine einzige Methode ohne Typ-/Argument-Dispatch
  kann `format("hi")` oder `format(2, 3)` mit `TypeError` abbrechen.
- **Vererbung/Exceptions**: Eine Migration, die `InsufficientFundsException`
  nicht als eigene Exception-Klasse bereitstellt, scheitert am
  `pytest.raises`-Check oder löst eine falsche Exception aus.
- **Order Pricing Engine**: Eine falsch gerundete Prozentrechnung oder eine
  verkettete Rabattkette kann die Gesamtsumme um einen Cent verändern.
- **Task Dependency Scheduler**: Eine fehlende Zykluserkennung oder eine
  falsche Reihenfolge bei gleicher Priorität verletzt die topologische
  Sortierung.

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
