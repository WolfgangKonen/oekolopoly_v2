
# Frage an CGPT 5.5
Was bedeutet Beam Search in diesem Kontext genau?

# Antwort CGPT 5.5

**Beam Search** bedeutet hier: Du probierst nicht nur *eine* Strategie aus, aber auch nicht *alle möglichen* Strategien, sondern behältst pro Runde nur eine begrenzte Anzahl der vielversprechendsten Spielverläufe.

In Ökolopoly ist das nützlich, weil jede Runde sehr viele mögliche Aktionen erlaubt. Wenn du alle Zugfolgen über 30 Runden vollständig durchrechnen würdest, explodiert die Anzahl der Möglichkeiten. Beam Search ist ein Kompromiss:

> **Viele Optionen testen, aber nach jeder Runde nur die besten Kandidaten weiterverfolgen.**

---

## Einfaches Beispiel

Angenommen, du willst pro Spielstand 100 mögliche Aktionen testen.

### Vollständige Suche

Nach 1 Runde:

```text
100 mögliche Zustände
```

Nach 2 Runden:

```text
100 × 100 = 10.000 mögliche Zustände
```

Nach 3 Runden:

```text
100 × 100 × 100 = 1.000.000 mögliche Zustände
```

Nach 30 Runden wäre das astronomisch groß.

---

## Beam Search

Bei Beam Search sagst du zum Beispiel:

> Ich behalte nach jeder Runde nur die besten 1.000 Zustände.

Dann läuft es so:

```text
Startzustand
→ generiere z. B. 100 mögliche Aktionen
→ bewerte die resultierenden Zustände
→ behalte die besten 1.000, praktisch hier nur max. 100

Runde 2:
→ aus jedem behaltenen Zustand wieder Aktionen generieren
→ z. B. 100 × 100 = 10.000 neue Zustände
→ bewerte alle
→ behalte wieder nur die besten 1.000

Runde 3:
→ aus 1.000 Zuständen je 100 Aktionen = 100.000 neue Zustände
→ bewerte alle
→ behalte wieder nur die besten 1.000
```

So bleibt die Suche kontrollierbar.

---

## Was ist der „Beam“?

Der **Beam** ist die Liste der aktuell besten Kandidaten.

Wenn die Beam-Breite `beam_width = 1000` ist, bedeutet das:

```text
Nach jeder Runde bleiben höchstens 1000 Spielstände übrig.
```

Diese 1000 Spielstände sind die „vielversprechendsten“ nach einer Bewertungsfunktion.

---

## Was wird in Ökolopoly gespeichert?

Ein Kandidat in der Beam Search wäre zum Beispiel:

```python
{
    "V": aktueller_zustand,
    "actions": bisherige_aktionen,
    "round": aktuelle_runde,
    "score_estimate": heuristische_bewertung
}
```

Der Zustand `V` enthält in deinem Environment:

```text
Sanierung
Produktion
Aufklärung
Lebensqualität
Vermehrungsrate
Umweltbelastung
Bevölkerung
Politik
Runde
Aktionspunkte
```

---

## Warum nicht einfach den aktuell besten Zug nehmen?

Das wäre eine **gierige Strategie**, also Greedy Search.

Beispiel:

```text
Runde 1: bester Sofortzug
Runde 2: bester Sofortzug
Runde 3: bester Sofortzug
...
```

Problem: In Ökolopoly wirken viele Dinge verzögert.

Ein Zug kann kurzfristig schlecht aussehen, aber langfristig sehr gut sein, z. B.:

- Aufklärung erhöhen,
- Sanierung erhöhen,
- Produktion senken.

Diese Maßnahmen können kurzfristig weniger Aktionspunkte oder weniger Wachstum bringen, später aber Politik, Lebensqualität und Stabilität stark verbessern.

Beam Search behält mehrere Pfade parallel und vermeidet dadurch, zu früh auf eine falsche Linie festgelegt zu sein.

---

## Wie sieht Beam Search konkret für dein Ökolopoly-Environment aus?

Der Ablauf wäre:

```text
1. Reset Environment.
2. Nimm den Startzustand.
3. Generiere eine Menge erlaubter Aktionen.
4. Simuliere jede Aktion.
5. Speichere den Folgezustand.
6. Bewerte den Folgezustand.
7. Behalte nur die besten N Zustände.
8. Wiederhole bis Runde 30 oder bis Spielende.
9. Gib die Aktionsfolge mit dem höchsten echten Reward zurück.
```

---

## Wichtig: Zwei verschiedene Bewertungen

Bei Beam Search brauchst du meist zwei Arten von Score:

### 1. Echter Endscore

Das ist die Balance aus deinem Environment:

```python
balance = ((boxD(LQ) * 3 + Politik) * 10) / (Runde + 3)
```

Dieser Wert zählt, wenn das Spiel ab Runde 10 beendet wird.

---

### 2. Zwischenbewertung

Für laufende Zustände brauchst du eine Schätzung:

```python
heuristic_score = ...
```

Denn wenn du erst am Ende bewertest, weißt du in Runde 3 noch nicht, welcher Zustand gut ist.

Eine einfache Heuristik könnte sein:

```text
+ Politik stark belohnen
+ Lebensqualität stark belohnen
+ hohe Aufklärung belohnen
+ kontrollierte Umwelt belohnen
- extreme Umweltbelastung bestrafen
- zu hohe Bevölkerung bestrafen
- Gefahr von Grenzwertverletzungen bestrafen
```

Zum Beispiel:

```python
heuristic = (
    8 * politik
    + 3 * lebensqualität
    + 2 * aufklärung
    - 3 * max(0, umwelt - 16)
    - 2 * max(0, bevölkerung - 30)
)
```

Das ist nicht der echte Score, aber hilft, gute Kandidaten weiterzuverfolgen.

---

## Mini-Beispiel

Angenommen, aus dem Startzustand erzeugst du drei mögliche Züge:

```text
A: Produktion erhöhen
B: Aufklärung erhöhen
C: Sanierung erhöhen
```

Nach einer Runde sieht es vielleicht so aus:

```text
A: viele Aktionspunkte, aber Umwelt steigt
B: weniger Sofortgewinn, aber Aufklärung steigt
C: Umwelt stabiler, aber Score noch niedrig
```

Eine gierige Strategie könnte A wählen, weil es sofort gut aussieht.

Beam Search mit Breite 2 würde vielleicht A und B behalten:

```text
Beam = [A, B]
```

In Runde 2 werden aus A und B wieder Nachfolger erzeugt.

Vielleicht zeigt sich dann:

```text
A1: Umweltproblem
A2: noch mehr Produktion, hohes Risiko
B1: Lebensqualität steigt
B2: Politik beginnt zu steigen
```

Dann wirft Beam Search A vielleicht weg und verfolgt B weiter.

---

## Warum ist Beam Search hier besonders passend?

Weil dein Environment:

- deterministisch ist,
- diskrete Zustände hat,
- diskrete Aktionen hat,
- maximal 30 Runden hat,
- aber zu viele mögliche Zugfolgen für vollständige Suche hat.

Das ist fast ein Idealprofil für Beam Search.

---

## Sehr grobes Pseudocode-Beispiel

```python
beam = [(start_state, [])]

for depth in range(30):
    candidates = []

    for state, history in beam:
        for action in generate_plausible_actions(state):
            next_state, reward, done, info = simulate(state, action)

            candidates.append({
                "state": next_state,
                "history": history + [action],
                "reward": reward,
                "done": done,
                "estimate": evaluate(next_state, info)
            })

    # echte Endzustände separat merken
    update_best_finished(candidates)

    # nur laufende Zustände weiterverfolgen
    open_candidates = [c for c in candidates if not c["done"]]

    # nach Schätzung sortieren
    open_candidates.sort(key=lambda c: c["estimate"], reverse=True)

    # nur die besten N behalten
    beam = open_candidates[:beam_width]
```

---

## Der entscheidende Parameter: Beam Width

Die Beam Width bestimmt, wie breit gesucht wird.

| Beam Width | Bedeutung |
|---:|---|
| 10 | sehr schnell, aber leicht suboptimal |
| 100 | brauchbarer Kompromiss |
| 1.000 | oft stark |
| 10.000 | deutlich besser, aber rechenintensiver |
| 100.000 | sehr gründlich, eventuell langsam |

Für dein Ökolopoly-Environment würde ich mit `beam_width = 1000` starten.

---

## Was ist der Nachteil?

Beam Search garantiert nicht immer die optimale Lösung.

Warum?

Weil ein Spielverlauf, der am Anfang schlecht aussieht, aus dem Beam fallen kann, obwohl er später optimal wäre.

Dieses Risiko sinkt, wenn:

- die Beam Width größer ist,
- die Bewertungsfunktion besser ist,
- die generierten Aktionen sinnvoll vielfältig sind.

---

## Kurz gesagt

**Beam Search ist eine kontrollierte Mehrpfad-Suche.**

Sie sagt:

> „Ich probiere viele mögliche Spielverläufe aus, aber behalte nach jeder Runde nur die besten N, damit die Suche nicht explodiert.“

Für dein Ökolopoly-Environment wäre sie eine gute Methode, um automatisch konkrete starke Rundenstrategien zu finden.