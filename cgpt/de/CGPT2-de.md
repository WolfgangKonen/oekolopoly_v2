# Frage an CGPT 5.5
Anbei sende ich eine Datei oeko_env.txt, die das genaue Environment und damit das konkrete Spiel 
Ökolopoly enthält. Kannst du mir darauf bezogen eine deutlich konkretere Rundenstrategie und / oder Entscheidungslogik bauen? Die Datei ist in Python geschrieben.

(oeko_env.txt ist in oekolopoly/oekolopoly/env und aus get_boxes2.py und oeko_env.py zusammenkopiert, 
da CGPT-Interface nur 1 Datei im Anhang und nur .txt oder .tex erlaubt)

# Antwort CGPT 5.5
Ja. Auf Basis deiner Datei kann man eine deutlich konkretere Strategie ableiten. Das Environment ist deterministisch, hat 30 Runden, startet mit

```text
Sanierung S          = 1
Produktion Pr        = 12
Aufklärung A         = 4
Lebensqualität LQ    = 10
Vermehrungsrate V    = 20
Umweltbelastung U    = 13
Bevölkerung B        = 21
Politik P            = 0
Runde                = 0
Aktionspunkte        = 8
```

und beendet das Spiel bei Wertebereichsverletzungen oder spätestens nach Runde 30. [oeko_env.txt]

Die Belohnung am Spielende bzw. bei Ende ab Runde 10 ist die sogenannte Balance, berechnet als `((boxD(Lebensqualität) * 3 + Politik) * 10) / (Runde + 3)`. [oeko_env.txt]

Daher ist das konkrete Ziel nicht einfach „alle Balken schön mittig halten“, sondern vor allem:

> **Ab Runde 10 mit möglichst hoher Politik und möglichst hoher Lebensqualität abschließen, ohne vorher oder dabei irgendeinen Grenzwert zu sprengen.**

Denn `boxD` hängt von Lebensqualität ab und gibt bei hoher Lebensqualität bis zu `+5` Aktionspunktebeitrag bzw. in der Balanceformel einen Bonus von bis zu `15` im Zähler. [oeko_env.txt]

---

## 1. Wichtigste Erkenntnis aus dem Code

Die Balanceformel lautet sinngemäß:

```python
balance = ((boxD(Quality_of_Life) * 3 + Politics) * 10) / (Round + 3)
```

und wird als Reward nur gezählt, wenn das Spiel in Runde 10 bis 30 endet. [oeko_env.txt]

Das bedeutet strategisch:

1. **Politik ist direkt wertvoll.** [oeko_env.txt]  
2. **Lebensqualität ist doppelt wertvoll**, weil sie einerseits über `boxD` direkt in die Balance eingeht und andererseits über `box12` Politik erhöht. [oeko_env.txt]  
3. **Ein früheres Ende nach Runde 10 kann besser sein als Runde 30**, weil der Nenner `Runde + 3` mit jeder Runde wächst. [oeko_env.txt]  
4. Wenn du hohe Politik und hohe Lebensqualität schon in Runde 10–15 erreichst, kann ein kontrolliertes Spielende eventuell mehr Reward bringen als ein langes Durchhalten bis Runde 30. [oeko_env.txt]

---

## 2. Die zentrale Hebelkette

Die wichtigste positive Kette ist:

```text
Aufklärung hoch → Lebensqualität steigt → Politik steigt → Balance steigt
```

Aufklärung beeinflusst Lebensqualität über `box8`, wobei niedrige Aufklärung negative Beiträge erzeugt und hohe Aufklärung positive Beiträge bis `+6` erzeugen kann. [oeko_env.txt]

Lebensqualität beeinflusst Politik über `box12`, wobei sehr niedrige Lebensqualität Politik massiv senkt und hohe Lebensqualität Politik um bis zu `+5` pro Runde erhöhen kann. [oeko_env.txt]

Lebensqualität beeinflusst außerdem die Aktionspunkte über `boxD`, von negativ bei sehr niedriger LQ bis `+5` bei hoher LQ. [oeko_env.txt]

Die strategische Folgerung ist:

> **Aufklärung früh stark erhöhen, Lebensqualität in den hohen Bereich bringen, Politik dann automatisch wachsen lassen.**

---

## 3. Größte Gefahren

### Gefahr 1: Produktion erzeugt Umweltbelastung

Produktion erhöht Umweltbelastung über `box4`, und zwar bei hohen Produktionswerten sehr stark, bis zu `+22`. [oeko_env.txt]

Schon der Startwert Produktion `12` verursacht über `box4(12)` einen Umweltanstieg von `+2`. [oeko_env.txt]

Hohe Umweltbelastung senkt Lebensqualität über `box6`, bei sehr hoher Umweltbelastung extrem stark bis `-25`. [oeko_env.txt]

Daher ist Produktion ein gefährlicher Hebel: Sie bringt Aktionspunkte über `boxC`, aber sie verschlechtert Umwelt und dadurch Lebensqualität. [oeko_env.txt]

---

### Gefahr 2: Sanierung ist am Anfang niedrig

Sanierung senkt Umweltbelastung über `box1`, wobei höhere Sanierung zunehmend stärker entlastet. [oeko_env.txt]

Bei Sanierung `1` ist der Beitrag noch `0`, also findet am Start faktisch keine Umweltsanierung statt. [oeko_env.txt]

Sanierung kann sich selbst bei hohen Werten über `box2` wieder senken. [oeko_env.txt]

Folgerung:

> **Sanierung muss früh genug aufgebaut werden, aber nicht blind maximiert werden.**

---

### Gefahr 3: Bevölkerung belastet Lebensqualität

Bevölkerung senkt Lebensqualität über `box14`, besonders ab höheren Bevölkerungswerten. [oeko_env.txt]

Bei Bevölkerung `21` ist der Effekt noch moderat, aber mit wachsender Bevölkerung wird er stärker negativ. [oeko_env.txt]

Die Bevölkerung verändert sich über `box13(Population Growth) * boxW(Population)`. [oeko_env.txt]

Die Vermehrungsrate startet bei `20`, was über `box13` tendenziell Bevölkerungswachstum erzeugt. [oeko_env.txt]

Folgerung:

> **Die Vermehrungsrate sollte mittelfristig eher gesenkt werden, damit Bevölkerung und Lebensqualität nicht langfristig kippen.**

---

## 4. Konkrete Zielbereiche

Ich würde die Zielbereiche ungefähr so setzen:

| Variable | Zielbereich | Begründung |
|---|---:|---|
| Sanierung | 12–20 | genug Umweltentlastung ohne extreme Selbstabsenkung |
| Produktion | 6–14 | genug Aktionspunkte, aber Umweltbelastung begrenzen |
| Aufklärung | 18–26 | starke LQ- und Vermehrungsraten-Effekte |
| Lebensqualität | 21–29 | hoher Politikzuwachs und hoher Balance-Bonus |
| Vermehrungsrate | 10–18 | Bevölkerung stabilisieren, nicht kollabieren |
| Umweltbelastung | 5–15 | nicht zu niedrig riskieren, aber LQ-Schäden vermeiden |
| Bevölkerung | 15–30 | handhabbar halten |
| Politik | möglichst hoch | direkt im Score |

Achte darauf: Alle Hauptwerte außer Bevölkerung und Politik müssen im Bereich `1..29` bleiben, Bevölkerung in `1..48`, Politik in `-10..37`. [oeko_env.txt]

---

## 5. Konkrete Eröffnungsstrategie

Du startest mit nur 8 Aktionspunkten. [oeko_env.txt]

Meine Empfehlung für die ersten Runden:

### Runde 1: Aufklärung und Sanierung priorisieren

```text
S  +3
Pr -1 oder -2
A  +3
LQ +0 oder +1
V  +0
```

Ziel: Sanierung von `1` auf etwa `4`, Produktion leicht senken, Aufklärung von `4` auf etwa `7`, eventuell LQ leicht stützen. [oeko_env.txt]

Warum: Produktion bei 12 erzeugt Umweltbelastung, während Sanierung bei 1 noch kaum gegenwirkt. [oeko_env.txt]

---

### Runde 2–4: Aufklärung schnell in den positiven Bereich bringen

Priorität:

```text
A erhöhen bis mindestens 15
S erhöhen bis mindestens 8–12
Pr eher senken oder stabil halten
LQ nur stützen, wenn sie fällt
V noch nicht massiv anfassen
```

Aufklärung unter etwa 10 bringt bei `box8` noch keine starken positiven Lebensqualitätseffekte, während höhere Aufklärung zunehmend positive LQ-Beiträge bringt. [oeko_env.txt]

Bei Aufklärung ab etwa 14–18 kommen nennenswerte positive Beiträge zu Lebensqualität und Vermehrungsrate hinzu. [oeko_env.txt]

---

### Runde 5–8: Lebensqualität hochziehen und Politikmaschine starten

Sobald Aufklärung ordentlich hoch ist, solltest du Lebensqualität aktiv auf mindestens 18–22 bringen.

Empfohlene Verteilung pro Runde, grob:

```text
S  +1 bis +3
Pr -1 bis +1
A  +1 bis +3
LQ +2 bis +5
V  -1 bis -3
```

Der Sinn ist, Lebensqualität in den Bereich zu bringen, in dem `box12` positive Politikzuwächse liefert. [oeko_env.txt]

Ab hoher Lebensqualität steigt Politik pro Runde positiv, was direkt den Endscore verbessert. [oeko_env.txt]

---

### Runde 9–12: Score-Fenster prüfen

Ab Runde 10 zählt die Balance offiziell für Reward. [oeko_env.txt]

Ab hier solltest du pro Runde prüfen:

```text
Score-Numerator = boxD(LQ) * 3 + Politik
Balance = Score-Numerator * 10 / (Runde + 3)
```

Wenn Lebensqualität hoch und Politik bereits gut ist, kann ein früher Abschluss attraktiv sein. [oeko_env.txt]

Wenn Politik noch niedrig ist, spiele weiter, aber vermeide riskante Übersteuerung. [oeko_env.txt]

---

## 6. Entscheidungslogik pro Runde

Hier ist eine praktische Prioritätenlogik, die du direkt als menschliche Strategie oder als Heuristik-Agent verwenden kannst.

### Schritt 1: Notfallprüfung

Wenn Umweltbelastung `U >= 20`:

```text
S stark erhöhen
Pr senken
LQ stützen
keine Produktionssteigerung
```

Denn hohe Umweltbelastung senkt Lebensqualität über `box6` sehr stark. [oeko_env.txt]

Wenn Lebensqualität `LQ <= 8`:

```text
LQ stark erhöhen
A erhöhen
Pr senken, falls Umwelt hoch ist
S erhöhen
```

Sehr niedrige Lebensqualität senkt Politik über `box12` stark und kann auch Aktionspunkte über `boxD` negativ beeinflussen. [oeko_env.txt]

Wenn Vermehrungsrate `V >= 22` und Bevölkerung hoch ist:

```text
V senken
A erhöhen
LQ stabilisieren
```

Hohe Vermehrungsrate erhöht Bevölkerung über `box13`, und Bevölkerung senkt später Lebensqualität über `box14`. [oeko_env.txt]

---

### Schritt 2: Aufbaupriorität

Wenn Aufklärung `A < 18`:

```text
A bevorzugt erhöhen
```

Denn Aufklärung treibt Lebensqualität über `box8` und beeinflusst Vermehrungsrate über `box9`. [oeko_env.txt]

Wenn Sanierung `S < 10` und Umwelt nicht niedrig ist:

```text
S erhöhen
```

Sanierung reduziert Umweltbelastung über `box1`. [oeko_env.txt]

Wenn Lebensqualität `LQ < 22`:

```text
LQ erhöhen
```

Lebensqualität steigert Politik über `box12` und verbessert den Balance-Zähler über `boxD`. [oeko_env.txt]

---

### Schritt 3: Produktionsregel

Produktion ist erlaubt, aber nur kontrolliert.

Gute Faustregel:

```text
Wenn U > 15: Pr senken.
Wenn U 8–15: Pr halten oder leicht senken.
Wenn U < 8 und Aktionspunkte fehlen: Pr leicht erhöhen.
```

Produktion bringt Aktionspunkte über `boxC`, verursacht aber Umweltbelastung über `box4`. [oeko_env.txt]

Besonders gefährlich ist Produktion über etwa 17, weil `box4` dann schnell große Umweltzuwächse erzeugt. [oeko_env.txt]

---

### Schritt 4: Vermehrungsrate-Regel

```text
Wenn Bevölkerung > 25: V senken.
Wenn Bevölkerung 15–25: V Richtung 12–17 steuern.
Wenn Bevölkerung < 12: V nicht zu stark senken.
```

Bevölkerung verändert sich durch `box13(Population Growth) * boxW(Population)`. [oeko_env.txt]

Hohe Bevölkerung reduziert Lebensqualität über `box14`. [oeko_env.txt]

---

## 7. Pseudocode für eine Heuristik

Hier ist eine konkrete Entscheidungslogik, die du als Grundlage für einen Agenten nehmen kannst.

```python
def heuristic_action(V):
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = V
    act = [0, 0, 0, 0, 0, 0]
    remaining = AP

    def spend(i, delta):
        nonlocal remaining
        cost = abs(delta) if i == 1 else max(delta, 0)
        if cost <= remaining:
            act[i] += delta
            remaining -= cost

    # 1. Notfälle
    if U >= 20:
        spend(0, min(5, 29 - S))       # Sanierung hoch
        spend(1, -min(4, Pr - 1))      # Produktion runter
        spend(3, min(3, 29 - LQ))      # LQ stützen

    elif LQ <= 8:
        spend(3, min(5, 29 - LQ))
        spend(2, min(3, 29 - A))
        if U >= 14:
            spend(0, min(3, 29 - S))
            spend(1, -min(2, Pr - 1))

    # 2. Aufbau
    if A < 18:
        spend(2, min(4, 18 - A))

    if S < 12 and U >= 10:
        spend(0, min(3, 12 - S))

    if LQ < 22:
        spend(3, min(4, 22 - LQ))

    # 3. Umwelt-/Produktionssteuerung
    if U > 15 and Pr > 6:
        spend(1, -min(3, Pr - 6))
    elif U < 8 and Pr < 14 and remaining >= 2:
        spend(1, min(2, 14 - Pr))

    # 4. Bevölkerung stabilisieren
    if Pop > 25 and PG > 12:
        spend(4, min(3, PG - 12))  # Achtung: im Environment positive Aktion erhöht PG.
                                   # Wenn du PG senken willst, geht das laut Amin/Amax nicht direkt negativ.
```

Wichtiger Punkt: In deinem Environment sind Aktionen für Sanierung, Aufklärung, Lebensqualität und Vermehrungsrate nicht negativ erlaubt; nur Produktion darf negativ sein. [oeko_env.txt]

Das heißt: Du kannst die Vermehrungsrate nicht direkt per Aktion senken, sondern nur über Systemeffekte beeinflussen. [oeko_env.txt]

---

## 8. Sehr wichtiger Sonderfall: Aufklärung über 21

In `get_box9` passiert etwas Besonderes: Wenn Aufklärung unter 21 liegt, wird `box9[education]` verwendet, aber ab Aufklärung 21 wird der sechste Action-Eintrag `extra_points` als Beitrag zur Vermehrungsrate benutzt. [oeko_env.txt]

Der Code begrenzt diesen Extra-Wert abhängig von der Aufklärung: bei Aufklärung 21–23 auf `-3..3`, bei 24–27 auf `-4..4`, bei 28–29 auf `-5..5`. [oeko_env.txt]

Das ist strategisch extrem wichtig:

> **Ab Aufklärung 21 kannst du die Vermehrungsrate über den Extra-Hebel aktiv steuern.**

Daher ist ein sehr starkes Zwischenziel:

```text
Aufklärung auf mindestens 21 bringen.
```

Dann kannst du beim Extra-Feld negative Werte wählen, um die Vermehrungsrate zu senken. [oeko_env.txt]

Technischer Hinweis: Im rohen Gym-Action-Space ist `action[5]` ein Wert von 0 bis 10, der intern durch `Amin[5] = -5` zu `-5..5` verschoben wird. [oeko_env.txt]

---

## 9. Verbesserte Strategie wegen Extra-Hebel

Sobald Aufklärung `A >= 21`:

```text
extra = -3 bis -5
```

verwenden, wenn die Vermehrungsrate oder Bevölkerung zu hoch ist. [oeko_env.txt]

Das kostet nach aktuellem Code keine Aktionspunkte, weil `used_points` nur die ersten fünf Action-Komponenten aufsummiert und `action[5]` nicht einberechnet wird. [oeko_env.txt]

Damit ist Aufklärung über 21 besonders stark, weil sie kostenlose Kontrolle über die Vermehrungsrate gibt. [oeko_env.txt]

---

## 10. Konkrete rundenbasierte Strategie

Eine robuste Strategie könnte so aussehen:

### Runden 1–3: Grundlagen legen

Ziele:

```text
A Richtung 10–14
S Richtung 6–10
Pr leicht runter auf 8–10
LQ nicht unter 8 fallen lassen
```

Nutze fast alle Punkte für Aufklärung und Sanierung, senke Produktion vorsichtig. [oeko_env.txt]

---

### Runden 4–7: Aufklärung pushen

Ziele:

```text
A Richtung 18–21
S Richtung 10–14
LQ Richtung 15–20
Pr bei 6–10 stabilisieren
```

Der größte Durchbruch kommt, wenn Aufklärung hoch genug ist, um Lebensqualität positiv zu treiben und später den Extra-Hebel für Vermehrungsrate freizuschalten. [oeko_env.txt]

---

### Runden 8–12: Politikmaschine aktivieren

Ziele:

```text
A >= 21
LQ >= 22
extra negativ setzen, falls PG/Bevölkerung hoch
U unter ca. 16 halten
```

Ab hier sollte Lebensqualität pro Runde Politik erhöhen. [oeko_env.txt]

Wenn die Politik positiv wächst und die Balance hoch ist, kannst du prüfen, ob ein früher Spielabschluss günstiger ist als Weiterlaufen. [oeko_env.txt]

---

### Runden 13–20: Optimierung

Ziele:

```text
LQ 24–29
Politik hoch
A 24–28
S so einstellen, dass U nicht kippt
Pr niedrig bis mittel
extra meist -3 bis -5
```

Wenn du stabil bist, investiere primär in Lebensqualität und Aufklärung. [oeko_env.txt]

Wenn die Umweltbelastung steigt, investiere sofort in Sanierung und senke Produktion. [oeko_env.txt]

---

### Runden 21–30: Kein Risiko mehr

Ziele:

```text
Keine Grenzwertverletzung
LQ hoch halten
Politik weiter wachsen lassen
Aktionspunkte nicht über 36 treiben
```

Das Environment beendet das Spiel auch, wenn die Aktionspunkte unter 0 oder über 36 gehen. [oeko_env.txt]

Da hohe Produktion, Bevölkerung, Politik und Lebensqualität Aktionspunkte erzeugen können, ist auch ein Überlaufen über 36 möglich. [oeko_env.txt]

Wenn Aktionspunkte nahe 36 sind, gib sie sinnvoll aus, damit der Wert nicht über die Grenze steigt. [oeko_env.txt]

---

## 11. Achtung: Aktionspunkte-Overflow

Die nächsten Aktionspunkte werden berechnet aus:

```text
AP_next = AP_rest
        + boxA(Population) * boxV(Production)
        + boxB(Politics)
        + boxC(Production)
        + boxD(Quality_of_Life)
```

sofern das Spiel nicht beendet ist. [oeko_env.txt]

Bei hoher Bevölkerung, hoher Produktion, hoher Politik und hoher Lebensqualität können sehr viele Aktionspunkte entstehen. [oeko_env.txt]

Da `POINTS` maximal 36 sein dürfen, kann zu viel Erfolg tatsächlich einen Abbruch durch zu hohe Aktionspunkte auslösen. [oeko_env.txt]

Darum:

> **Wenn AP > 28, verschwende nicht zu wenig Punkte; investiere aktiv, um Overflow zu vermeiden.**

---

## 12. Konkrete Aktionsregel im Gym-Format

Im Environment werden Aktionen intern transformiert durch:

```python
action = action + Amin
```

mit

```python
Amin = [0, -28, 0, 0, 0, -5]
```

Das heißt, wenn du eine semantische Aktion

```text
[S, Pr, A, LQ, PG, extra]
```

spielen willst, musst du an `env.step()` senden:

```python
gym_action = [
    S,
    Pr + 28,
    A,
    LQ,
    PG,
    extra + 5
]
```

Dabei darf Produktion semantisch von `-28` bis `+28` gehen, und Extra semantisch von `-5` bis `+5`. [oeko_env.txt]

Die Kosten sind:

```text
S + abs(Pr) + A + LQ + PG
```

und Extra kostet keine Aktionspunkte. [oeko_env.txt]

---

## 13. Empfohlener Heuristik-Agent als Code

Hier ist eine saubere Version als ausführbare Entscheidungslogik:

```python
def semantic_to_gym_action(a):
    # a = [S, Pr, A, LQ, PG, extra]
    return np.array([
        a[0],
        a[1] + 28,
        a[2],
        a[3],
        a[4],
        a[5] + 5
    ], dtype=np.int64)


def choose_action(V):
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V)
    a = [0, 0, 0, 0, 0, 0]
    rem = AP

    def can_apply(idx, delta):
        new = [S, Pr, A, LQ, PG][idx] + delta
        if idx == 1:
            return 1 <= new <= 29
        return 1 <= new <= 29

    def add(idx, delta):
        nonlocal rem
        if delta == 0:
            return
        cost = abs(delta) if idx == 1 else delta
        if cost <= 0:
            return
        if cost <= rem and can_apply(idx, delta):
            a[idx] += delta
            rem -= cost

    def dec_prod(amount):
        nonlocal rem
        delta = -min(amount, Pr + a[1] - 1)
        cost = abs(delta)
        if cost <= rem:
            a[1] += delta
            rem -= cost

    # Extra-Hebel: kostenlos, aber erst ab A >= 21 nach Update wirklich relevant.
    if A >= 28:
        a[5] = -5
    elif A >= 24:
        a[5] = -4
    elif A >= 21:
        a[5] = -3
    else:
        a[5] = 0

    # Notfall Umwelt
    if U >= 20:
        add(0, min(6, 29 - (S + a[0])))
        dec_prod(5)
        add(3, min(4, 29 - (LQ + a[3])))

    # Notfall Lebensqualität
    if LQ <= 9:
        add(3, min(6, 29 - (LQ + a[3])))
        add(2, min(4, 29 - (A + a[2])))
        if U >= 14:
            add(0, min(4, 29 - (S + a[0])))
            dec_prod(3)

    # Frühe Aufbauphase: Aufklärung zuerst
    if A + a[2] < 21:
        add(2, min(5, 21 - (A + a[2])))

    # Sanierung aufbauen, wenn Umwelt nicht schon sehr niedrig ist
    if S + a[0] < 12 and U >= 8:
        add(0, min(4, 12 - (S + a[0])))

    # Lebensqualität in Score-Zone bringen
    if LQ + a[3] < 24:
        add(3, min(5, 24 - (LQ + a[3])))

    # Produktion nach Umweltzustand steuern
    if U >= 16:
        dec_prod(4)
    elif U >= 12 and Pr + a[1] > 10:
        dec_prod(2)
    elif U <= 6 and Pr + a[1] < 12 and rem >= 2:
        add(1, min(2, 12 - (Pr + a[1])))

    # Wenn AP hoch sind, Rest in ungefährliche Kanäle geben
    while rem > 0:
        if LQ + a[3] < 28:
            add(3, 1)
        elif A + a[2] < 28:
            add(2, 1)
        elif S + a[0] < 20 and U >= 6:
            add(0, 1)
        else:
            break

    return semantic_to_gym_action(a)
```

Diese Heuristik ist nicht garantiert optimal, aber sie entspricht der Struktur des Environments deutlich besser als eine allgemeine Öko-Strategie. [oeko_env.txt]

---

## 14. Für echte Optimierung: Brute Force / Beam Search

Da das Environment deterministisch ist, kannst du bessere Strategien mit Suche finden. [oeko_env.txt]

Der Aktionsraum ist zwar groß, aber du kannst ihn mit sinnvollen Grenzen stark reduzieren. [oeko_env.txt]

Ich würde eine Beam Search verwenden:

1. Starte mit dem Initialzustand.  
2. Generiere pro Zustand nur plausible Aktionen.  
3. Simuliere mit `step_w_o_clip` oder Kopien des Environments. [oeko_env.txt]  
4. Behalte pro Runde nur die besten z. B. 1.000 bis 20.000 Zustände.  
5. Bewerte Zwischenstände mit einer Heuristik aus Politik, LQ, Umweltstabilität und Aktionspunkten.  
6. Nimm den höchsten echten Reward aus Endzuständen ab Runde 10. [oeko_env.txt]

Eine Bewertungsfunktion könnte sein:

```python
value = (
    8.0 * Pol
    + 12.0 * boxD(LQ)
    + 2.0 * LQ
    + 1.0 * A
    - 2.0 * max(0, U - 16)
    - 1.0 * max(0, Pop - 30)
    - 5.0 * risk_penalty
)
```

Die echte Endbewertung sollte aber immer die im Environment berechnete Balance sein. [oeko_env.txt]

---

## 15. Kurzfassung der Strategie

1. **Aufklärung schnell auf 21 bringen**, weil sie Lebensqualität verbessert und den kostenlosen Extra-Hebel für die Vermehrungsrate freischaltet. [oeko_env.txt]  
2. **Produktion eher senken als erhöhen**, solange Umweltbelastung nicht niedrig ist. [oeko_env.txt]  
3. **Sanierung früh aufbauen**, weil Start-Sanierung fast keine Umweltentlastung liefert. [oeko_env.txt]  
4. **Lebensqualität in den Bereich 22–29 bringen**, weil sie Politik erhöht und direkt den Score verbessert. [oeko_env.txt]  
5. **Ab Runde 10 laufend Balance prüfen**, denn ein früher starker Abschluss kann besser sein als langes Weiterspielen. [oeko_env.txt]  
6. **Aktionspunkte-Overflow vermeiden**, weil mehr als 36 Aktionspunkte das Spiel beendet. [oeko_env.txt]  
7. **Bei Aufklärung ≥ 21 den Extra-Wert meistens negativ setzen**, um Vermehrungsrate und Bevölkerungsdruck zu kontrollieren. [oeko_env.txt]