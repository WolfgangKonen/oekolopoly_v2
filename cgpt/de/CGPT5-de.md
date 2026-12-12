
# Frage an CGPT 5.5
Der in der 4. Frage dieses Chats gegebene Agent "Verbesserter Heuristik-Agent" ist schon etwas besser, 
er überlebt immerhin 10 Runden und erreicht eine positive Bilanz von 11.5 - aber er ist immer noch 
weit entfernt von einer optimalen Bilanz (die läge bei 30). Er stirbt zu früh (schon in Runde 10) 
einen Tod durch "Lebensqualität zu hoch". Kannst du einen besseren Agenten liefern, der weder mit 
Bevölkerung noch mit Vermehrungsrate noch mit Lebensqualität aus den jeweils erlaubten Bereichen 
läuft und dadurch einen zu frühen Tod stirbt? Wünschenswert wäre ein Tod durch "Politik zu hoch".

# Antwort CGPT 5.5

Ja. Der bisherige Agent stirbt an „Lebensqualität zu hoch“, weil er Lebensqualität zu aggressiv als Score-Treiber behandelt, obwohl `QUALITY_OF_LIFE` nur im Bereich `1..29` liegen darf und zusätzlich durch mehrere Boxen nach der Aktion weiter verändert wird. [oeko_env.txt]

Die wichtige Korrektur ist: **Lebensqualität darf nicht auf 28–29 „gepusht“ werden, sondern sollte mit Sicherheitsabstand etwa im Korridor 20–25 gehalten werden.** [oeko_env.txt]

Außerdem muss der Agent nicht nur den Zustand nach einer Aktion bewerten, sondern „tödliche“ Zustände durch Lebensqualität, Vermehrungsrate, Bevölkerung, Umwelt, Aktionspunkte usw. hart verwerfen. [oeko_env.txt]

Wenn ein Tod erwünscht ist, dann erst ab Runde 10 und bevorzugt durch `Politics too high`, weil Politik direkt in die Balanceformel eingeht. [oeko_env.txt]

Unten ist deshalb ein konservativerer, aber stärkerer Agent mit **Safe Model Predictive Control**: Er generiert viele plausible Aktionen, simuliert sie, verwirft gefährliche Aktionen und bewertet nur sichere Folgezustände hoch. [oeko_env.txt]

---

## Kernidee des neuen Agenten

Der Agent hält diese Zielkorridore:

```text
Sanierung:          8–18
Produktion:         4–11
Aufklärung:         21–27
Lebensqualität:     20–25, niemals absichtlich 27+
Vermehrungsrate:    7–16
Umweltbelastung:    5–15
Bevölkerung:        12–28
Politik:            möglichst hoch, gerne bis zum Überlauf
Aktionspunkte:      4–30
```

Lebensqualität wird absichtlich nicht maximal gehalten, weil `box8`, `box10` und `box14` die Lebensqualität nach der Aktion nochmals verändern können. [oeko_env.txt]

Aufklärung wird trotzdem schnell auf mindestens 21 gebracht, weil ab dann `box9` statt der normalen Tabelle den Extra-Wert zur Steuerung der Vermehrungsrate verwendet. [oeko_env.txt]

Der Extra-Wert kostet im Code keine Aktionspunkte, weil `used_points` nur Sanierung, Produktion, Aufklärung, Lebensqualität und Vermehrungsrate berücksichtigt. [oeko_env.txt]

---

# Neuer Agent: `choose_action_safe_politics`

Der folgende Code ersetzt den vorherigen Agenten.

```python
import numpy as np

# Erwartet, dass OekoEnv im Scope ist.
# from oeko_env import OekoEnv


def semantic_to_gym_action(a):
    """
    Semantische Aktion:
        [dS, dPr, dA, dLQ, dPG, extra]

    Gym-Action:
        action + Amin, wobei Amin = [0, -28, 0, 0, 0, -5].
    """
    return np.array([
        int(a[0]),
        int(a[1]) + 28,
        int(a[2]),
        int(a[3]),
        int(a[4]),
        int(a[5]) + 5
    ], dtype=np.int64)


def gym_to_semantic_action(g):
    return [
        int(g[0]),
        int(g[1]) - 28,
        int(g[2]),
        int(g[3]),
        int(g[4]),
        int(g[5]) - 5
    ]


def clone_env_from_state(env, V):
    new_env = OekoEnv(render_mode=None, language=env.language)
    new_env.reset(options={"v": np.array(V, dtype=int)})
    return new_env


def extra_limit_for_education(A):
    """
    Liefert den maximal sinnvollen negativen Extra-Wert nach Aufklärungsstand.
    """
    if A >= 28:
        return -5
    if A >= 24:
        return -4
    if A >= 21:
        return -3
    return 0


def used_points_of_semantic_action(a):
    dS, dPr, dA, dLQ, dPG, extra = map(int, a)
    return dS + abs(dPr) + dA + dLQ + dPG


def is_valid_semantic_action(V, a):
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V)
    dS, dPr, dA, dLQ, dPG, extra = map(int, a)

    used = used_points_of_semantic_action(a)
    if used < 0 or used > AP:
        return False

    if not (1 <= S + dS <= 29):
        return False
    if not (1 <= Pr + dPr <= 29):
        return False
    if not (1 <= A + dA <= 29):
        return False
    if not (1 <= LQ + dLQ <= 29):
        return False
    if not (1 <= PG + dPG <= 29):
        return False
    if not (-5 <= extra <= 5):
        return False

    # Direkte PG-Erhöhung fast nie erlauben.
    if dPG > 0 and not (PG <= 5 and Pop <= 18):
        return False

    # Lebensqualität nicht direkt in gefährliche Nähe zur Obergrenze schieben.
    if LQ + dLQ >= 27:
        return False

    # Aufklärung nicht blind auf 29 pushen, weil sie LQ weiter hochtreiben kann.
    if A + dA >= 29 and LQ >= 23:
        return False

    return True
```

---

## Kandidatengenerator mit LQ-Sicherheitsabstand

Der Generator vermeidet aggressive Lebensqualitätsaktionen und nutzt stattdessen Aufklärung, Sanierung, Produktionsdrosselung und Extra-Steuerung.

```python
def choose_extra(PG, Pop, A_after):
    """
    Extra steuert ab A>=21 die Vermehrungsrate.
    Bei hoher PG/Pop negativ, bei niedriger PG neutral.
    """
    neg = extra_limit_for_education(A_after)

    if A_after < 21:
        return 0

    if PG >= 19:
        return neg
    if PG >= 16 and Pop >= 22:
        return neg
    if PG >= 14 and Pop >= 28:
        return neg

    # Wenn PG schon niedrig ist, nicht weiter drücken.
    if PG <= 8:
        return 0

    # Leichte Dämpfung im Normalfall.
    if PG >= 13:
        return max(neg, -2)

    return 0


def generate_safe_candidate_actions(V):
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V)

    # Sanierung: bei hoher Umwelt mehr Optionen.
    if U >= 20:
        s_opts = [0, 3, 5, 7, 9]
    elif U >= 16:
        s_opts = [0, 2, 4, 6]
    elif U >= 10:
        s_opts = [0, 1, 2, 3, 4]
    elif U <= 4:
        s_opts = [0]
    else:
        s_opts = [0, 1, 2]

    # Produktion: eher niedrig halten, um Umwelt nicht hochzutreiben.
    if U >= 18:
        pr_opts = [-8, -6, -4, -2, 0]
    elif U >= 14:
        pr_opts = [-6, -4, -2, 0]
    elif U >= 10:
        pr_opts = [-4, -2, -1, 0]
    elif U <= 5 and Pr <= 8 and AP >= 8:
        pr_opts = [-1, 0, 1, 2]
    else:
        pr_opts = [-2, -1, 0]

    # Aufklärung: schnell auf 21, danach vorsichtig.
    if A < 10:
        a_opts = [0, 4, 6, 8, 10]
    elif A < 17:
        a_opts = [0, 3, 5, 7, 9]
    elif A < 21:
        a_opts = [0, 2, 4, 6]
    elif A < 24:
        a_opts = [0, 1, 2, 3]
    elif A < 27:
        a_opts = [0, 1, 2]
    else:
        a_opts = [0]

    # Lebensqualität: Ziel 20–25, aber mit Sicherheitsabstand.
    if LQ <= 8:
        lq_opts = [2, 4, 6]
    elif LQ <= 14:
        lq_opts = [0, 2, 4]
    elif LQ <= 19:
        lq_opts = [0, 1, 2, 3]
    elif LQ <= 23:
        lq_opts = [0, 1]
    else:
        lq_opts = [0]

    # PG direkt praktisch nie erhöhen.
    if PG <= 5 and Pop <= 18:
        pg_opts = [0, 1]
    else:
        pg_opts = [0]

    candidates = []

    for dS in s_opts:
        for dPr in pr_opts:
            for dA in a_opts:
                for dLQ in lq_opts:
                    for dPG in pg_opts:
                        A_after = A + dA
                        extra = choose_extra(PG, Pop, A_after)
                        sem = [dS, dPr, dA, dLQ, dPG, extra]

                        if is_valid_semantic_action(V, sem):
                            candidates.append(sem)

    # Zusätzliche „AP abbauen“-Kandidaten, falls Aktionspunkte gefährlich hoch sind.
    if AP >= 28:
        for dS in [0, 2, 4, 6]:
            for dA in [0, 1, 2, 3]:
                for dPr in [-4, -2, 0]:
                    dLQ = 0 if LQ >= 22 else 1
                    dPG = 0
                    A_after = A + dA
                    extra = choose_extra(PG, Pop, A_after)
                    sem = [dS, dPr, dA, dLQ, dPG, extra]
                    if is_valid_semantic_action(V, sem):
                        candidates.append(sem)

    # Fallback.
    extra = choose_extra(PG, Pop, A)
    fallback = [0, 0, 0, 0, 0, extra]
    if is_valid_semantic_action(V, fallback):
        candidates.append(fallback)

    # Duplikate entfernen.
    unique = []
    seen = set()
    for c in candidates:
        t = tuple(c)
        if t not in seen:
            unique.append(c)
            seen.add(t)

    return unique
```

---

## Harte Sicherheitsbewertung

Diese Funktion bestraft Lebensqualität nahe 29 extrem stark und akzeptiert Endzustände nur dann positiv, wenn sie durch Politik-Überlauf oder sehr gute Balance entstehen.

```python
def classify_done_reason(info):
    reason = str(info.get("done_reason", ""))
    detail = str(info.get("done_reason_detail", ""))
    text = (reason + " " + detail).lower()

    if "polit" in text:
        return "politics"
    if "quality" in text or "life" in text or "lebens" in text:
        return "quality"
    if "repro" in text or "vermehr" in text:
        return "pg"
    if "population" in text or "bev" in text:
        return "population"
    if "envir" in text or "umwelt" in text:
        return "environment"
    if "points" in text or "aktions" in text:
        return "points"
    if "max" in text or "round" in text or "runde" in text:
        return "round"
    return "other"


def safe_score(V_next, info, done):
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V_next)

    # Endzustände getrennt bewerten.
    if done:
        kind = classify_done_reason(info)
        bal = float(info.get("balance", 0.0))
        bal_always = float(info.get("balance (always)", 0.0))

        # Gewünschtes Ende: Politik zu hoch ab Runde 10.
        if kind == "politics" and R >= 10:
            return 10_000_000 + 100_000 * bal_always + 10_000 * Pol

        # Runde 30 ist akzeptabel, aber nicht so gut wie Politik-Überlauf.
        if kind == "round" and R >= 10:
            return 1_000_000 + 100_000 * bal

        # Andere positive Enden sind nur mäßig akzeptabel.
        if R >= 10 and bal > 20:
            return 100_000 + 10_000 * bal

        # Frühe oder falsche Tode hart bestrafen.
        return -10_000_000

    score = 0.0

    # Politik ist Hauptziel.
    score += 220.0 * Pol

    # Ab Runde 10 die echte Balance stark berücksichtigen.
    if R >= 10:
        score += 700.0 * float(info.get("balance (always)", 0.0))

    # Lebensqualität: Ziel 21–25, aber 27+ extrem gefährlich.
    if LQ < 10:
        score -= 800.0 * (10 - LQ)
    elif 10 <= LQ < 18:
        score += 40.0 * LQ
    elif 18 <= LQ <= 25:
        score += 1500.0 - 40.0 * abs(LQ - 23)
    elif LQ == 26:
        score -= 500.0
    elif LQ == 27:
        score -= 3000.0
    elif LQ == 28:
        score -= 12000.0
    else:  # LQ >= 29
        score -= 100000.0

    # Vermehrungsrate: stabiler Korridor.
    if PG < 5:
        score -= 1000.0 * (5 - PG)
    elif 5 <= PG <= 16:
        score += 1200.0 - 50.0 * abs(PG - 10)
    elif 16 < PG <= 20:
        score -= 700.0 * (PG - 16)
    else:
        score -= 8000.0 * (PG - 20)

    # Bevölkerung: stabiler Korridor.
    if Pop < 8:
        score -= 1500.0 * (8 - Pop)
    elif 8 <= Pop <= 28:
        score += 1000.0 - 30.0 * abs(Pop - 18)
    elif 28 < Pop <= 34:
        score -= 800.0 * (Pop - 28)
    else:
        score -= 10000.0 * (Pop - 34)

    # Umwelt: nicht zu hoch und nicht gefährlich niedrig.
    if U < 3:
        score -= 1000.0 * (3 - U)
    elif 3 <= U <= 15:
        score += 900.0 - 20.0 * abs(U - 8)
    elif 15 < U <= 20:
        score -= 900.0 * (U - 15)
    else:
        score -= 12000.0 * (U - 20)

    # Aufklärung: 21–27 ist gut, 28–29 nur vorsichtig.
    if A < 21:
        score -= 600.0 * (21 - A)
    elif 21 <= A <= 27:
        score += 1000.0 + 50.0 * (A - 21)
    else:
        score -= 400.0 * (A - 27)

    # Produktion: niedrig-mittel, nicht hoch.
    if Pr < 3:
        score -= 300.0 * (3 - Pr)
    elif 3 <= Pr <= 11:
        score += 500.0 - 20.0 * abs(Pr - 7)
    elif 11 < Pr <= 15:
        score -= 400.0 * (Pr - 11)
    else:
        score -= 3000.0 * (Pr - 15)

    # Sanierung: hilfreich, aber extreme Sanierung kann Umwelt zu stark drücken.
    if S < 6 and U >= 10:
        score -= 500.0 * (6 - S)
    elif 6 <= S <= 18:
        score += 400.0
    elif S > 22:
        score -= 300.0 * (S - 22)

    # Aktionspunkte: Overflow vermeiden.
    if AP < 0:
        score -= 100000.0
    elif AP <= 30:
        score += 200.0
    elif AP <= 34:
        score -= 600.0 * (AP - 30)
    else:
        score -= 6000.0 * (AP - 34)

    # Nähe zum Politik-Überlauf ist erwünscht, wenn der Rest sicher ist.
    if R >= 8 and Pol >= 25 and 18 <= LQ <= 25 and 5 <= PG <= 18 and 8 <= Pop <= 32:
        score += 5000.0 + 500.0 * Pol

    return score
```

---

## 2-Ply-Agent mit Sicherheitsfilter

Dieser Agent schaut zwei Halbzüge voraus und vermeidet dadurch typische „sieht jetzt gut aus, stirbt nächste Runde“-Fehler.

```python
def simulate_semantic_action(env, V, sem):
    test_env = clone_env_from_state(env, V)
    gym_action = semantic_to_gym_action(sem)
    obs, reward, done, truncated, info = test_env.step_w_o_clip(gym_action)
    return test_env.V.copy(), reward, done, info


def choose_action_safe_politics(env, second_layer_limit=120):
    """
    Wählt eine sichere Aktion mit 2-Ply-Vorschau.

    Ziel:
    - keine frühen Tode durch LQ, PG, Population, Umwelt oder AP
    - Politik möglichst hoch treiben
    - gewünschtes Ende: Politik zu hoch ab Runde 10
    """
    V0 = env.V.copy()
    first_candidates = generate_safe_candidate_actions(V0)

    best_sem = None
    best_total = -float("inf")

    for sem1 in first_candidates:
        try:
            V1, reward1, done1, info1 = simulate_semantic_action(env, V0, sem1)
        except Exception:
            continue

        score1 = safe_score(V1, info1, done1)

        # Falsche Tode sofort stark aussortieren.
        if done1:
            total = score1
        else:
            second_candidates = generate_safe_candidate_actions(V1)

            # Vorbewertung der zweiten Ebene, um Aufwand zu begrenzen.
            scored_second = []
            for sem2 in second_candidates:
                # Keine direkte PG-Erhöhung, außer bei echter Untergrenze.
                if sem2[4] > 0 and V1[4] > 5:
                    continue

                # Keine direkte LQ-Erhöhung, wenn LQ bereits hoch ist.
                if sem2[3] > 0 and V1[3] >= 24:
                    continue

                try:
                    V2, reward2, done2, info2 = simulate_semantic_action(env, V1, sem2)
                except Exception:
                    continue

                sc2 = safe_score(V2, info2, done2)
                scored_second.append(sc2)

            if scored_second:
                scored_second.sort(reverse=True)
                # Nimm den besten Folgescore.
                total = score1 + 0.75 * scored_second[0]
            else:
                total = score1 - 1_000_000

        # Leichte Kostenstrafe, damit der Agent nicht unnötig wild agiert.
        total -= 5.0 * used_points_of_semantic_action(sem1)

        # Direktes LQ-Pushen bei hoher LQ zusätzlich bestrafen.
        if V0[3] >= 22 and sem1[3] > 0:
            total -= 1000.0 * sem1[3]

        # Direkte PG-Erhöhung stark bestrafen.
        if sem1[4] > 0:
            total -= 5000.0 * sem1[4]

        if total > best_total:
            best_total = total
            best_sem = sem1

    if best_sem is None:
        # Absoluter Fallback: sichere Nullaktion mit Extra-Steuerung.
        S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V0)
        best_sem = [0, 0, 0, 0, 0, choose_extra(PG, Pop, A)]

    return semantic_to_gym_action(best_sem)
```

---

## Testloop

```python
def run_agent(render_mode=None, language="de", max_rounds=30):
    env = OekoEnv(render_mode=render_mode, language=language)
    obs, info = env.reset()

    history = []

    for _ in range(max_rounds):
        action = choose_action_safe_politics(env)
        sem = gym_to_semantic_action(action)

        obs, reward, done, truncated, info = env.step(action)

        row = {
            "round": int(env.V[env.ROUND]),
            "semantic_action": sem,
            "V": env.V.copy(),
            "reward": reward,
            "balance": info.get("balance"),
            "balance_always": info.get("balance (always)"),
            "done": done,
            "done_reason": info.get("done_reason"),
            "done_reason_detail": info.get("done_reason_detail"),
        }
        history.append(row)

        print(
            "Runde:", row["round"],
            "Aktion:", sem,
            "V:", env.V.tolist(),
            "Balance:", row["balance"],
            "BalanceAlways:", row["balance_always"],
            "Done:", done,
            "Reason:", row["done_reason"],
            row["done_reason_detail"],
        )

        if done:
            break

    return env, history
```

---

## Warum dieser Agent den LQ-Tod vermeiden sollte

Der Agent verbietet direkte Lebensqualitätsaktionen, die `LQ + dLQ >= 27` erzeugen. [oeko_env.txt]

Der Agent bewertet bereits `LQ == 26` negativ, `LQ == 27` stark negativ und `LQ == 28` extrem negativ. [oeko_env.txt]

Der Agent vermeidet hohe Aufklärung bei bereits hoher Lebensqualität, weil Aufklärung über `box8` die Lebensqualität weiter erhöhen kann. [oeko_env.txt]

Der Agent verwirft Endzustände durch Lebensqualität fast immer mit sehr hoher negativer Bewertung. [oeko_env.txt]

---

## Warum dieser Agent Bevölkerung und Vermehrungsrate besser kontrolliert

Der Agent erhöht `POPULATION_GROWTH` direkt praktisch nie, weil eine positive Aktion auf Index 4 die Vermehrungsrate unmittelbar erhöht. [oeko_env.txt]

Der Agent priorisiert Aufklärung bis mindestens 21, weil ab `EDUCATION >= 21` der Extra-Hebel statt der normalen `box9`-Tabelle verwendet wird. [oeko_env.txt]

Der Agent setzt den Extra-Wert negativ, wenn Vermehrungsrate oder Bevölkerung zu hoch werden. [oeko_env.txt]

Der Agent bewertet Vermehrungsraten über 20 extrem schlecht und Bevölkerungswerte über 34 extrem schlecht. [oeko_env.txt]

---

## Warum ein Tod durch „Politik zu hoch“ wahrscheinlicher wird

Der Agent belohnt Politik sehr stark, weil Politik direkt im Balance-Zähler steht. [oeko_env.txt]

Der Agent bewertet einen Endzustand durch Politik-Überlauf ab Runde 10 extrem positiv. [oeko_env.txt]

Der Agent hält Lebensqualität im Bereich 20–25, weil dort Politik über `box12` positiv wachsen kann, ohne dass Lebensqualität sofort in die Obergrenze läuft. [oeko_env.txt]

Damit soll das System eher in Richtung `Politics > 37` laufen als in Richtung `Quality of Life > 29`. [oeko_env.txt]

---

## Wenn er immer noch zu früh an LQ stirbt

Dann verschärfe diese drei Stellen:

```python
# In is_valid_semantic_action:
if LQ + dLQ >= 26:
    return False
```

```python
# In generate_safe_candidate_actions:
elif LQ <= 21:
    lq_opts = [0, 1]
else:
    lq_opts = [0]
```

```python
# In safe_score:
elif LQ == 25:
    score -= 500.0
elif LQ == 26:
    score -= 3000.0
elif LQ == 27:
    score -= 12000.0
```

Diese Verschärfung opfert etwas Tempo beim Politikaufbau, reduziert aber Todesfälle durch zu hohe Lebensqualität deutlich. [oeko_env.txt]

---

## Wenn er zu passiv wird

Dann erhöhe die Politik-Belohnung:

```python
score += 300.0 * Pol
```

und erhöhe zusätzlich den Bonus für hohe Politik ab Runde 8:

```python
if R >= 8 and Pol >= 25 and 18 <= LQ <= 25 and 5 <= PG <= 18 and 8 <= Pop <= 32:
    score += 10000.0 + 1000.0 * Pol
```

Dadurch wird der Agent aggressiver in Richtung Politik-Überlauf. [oeko_env.txt]