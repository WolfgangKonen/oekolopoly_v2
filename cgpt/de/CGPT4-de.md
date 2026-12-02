
# Frage an CGPT 5.5
Der in der 2. Frage dieses Chats in Kap. 13 "Empfohlener Heuristik Agent als Code" gegebene Agent funktioniert nicht: Der Agent stirbt nach 5 Runden einen 
"Vermehrungsrate zu hoch" Tod. Kannst du einen besseren Heuristik-Agenten angeben, der Vermehrungsrate und Population besser kontrolliert, so dass beide nicht zu 
hoch und nicht zu niedrig werden?

# Antwort CGPT 5.5

Ja — der Fehler ist gut erklärbar: Der alte Heuristik-Agent versucht die Vermehrungsrate teilweise über `add(4, ...)` zu „senken“, aber im Environment sind Aktionen auf `POPULATION_GROWTH` nicht negativ erlaubt, sodass eine positive Aktion auf Index 4 die Vermehrungsrate **erhöht** statt senkt. [oeko_env.txt]

In deinem Environment darf nur die Produktion durch eine Aktion negativ verändert werden, weil `Amin = [0, -28, 0, 0, 0, -5]` gesetzt ist. [oeko_env.txt]

Sanierung, Aufklärung, Lebensqualität und Vermehrungsrate können durch Aktionspunkte direkt nur erhöht werden. [oeko_env.txt]

Die Vermehrungsrate kann daher sinnvoll nur indirekt kontrolliert werden, vor allem über den `extra`-Hebel bei hoher Aufklärung und über die systemischen Effekte von Lebensqualität und Aufklärung. [oeko_env.txt]

Der wichtigste Sondermechanismus ist: Wenn Aufklärung mindestens 21 erreicht, wird für `box9` nicht mehr die normale Tabelle verwendet, sondern der Extra-Wert aus `action[5]`. [oeko_env.txt]

Dieser Extra-Wert kann bei Aufklärung 21–23 auf `-3..3`, bei 24–27 auf `-4..4` und bei 28–29 auf `-5..5` begrenzt werden. [oeko_env.txt]

Außerdem kostet `action[5]` nach deinem Code keine Aktionspunkte, weil `used_points` nur die ersten fünf Aktionskomponenten aufsummiert. [oeko_env.txt]

Die korrekte Strategie lautet daher: **Vermehrungsrate niemals aktiv erhöhen, Aufklärung schnell auf 21 bringen, ab dann fast immer einen negativen Extra-Wert setzen und Bevölkerung über die Zielkorridore überwachen.** [oeko_env.txt]

---

## Besserer Ansatz: nicht rein regelbasiert, sondern mit 1-Schritt-Sicherheitsprüfung

Ich empfehle für dieses Environment keinen rein „blinden“ Heuristik-Agenten, sondern einen Heuristik-Agenten mit **lokaler Simulation**. [oeko_env.txt]

Der Agent erzeugt mehrere plausible Aktionen, simuliert jede Aktion aus dem aktuellen Zustand und wählt dann die Aktion, die nicht stirbt und Vermehrungsrate, Bevölkerung, Umwelt, Lebensqualität und Politik am besten balanciert. [oeko_env.txt]

Das ist viel robuster, weil das Environment deterministisch ist und `step_w_o_clip` explizit als Vorschau-Modus existiert. [oeko_env.txt]

---

## Zielkorridore für den verbesserten Agenten

Ich würde folgende Zielbereiche verwenden:

```text
Vermehrungsrate:  9–18, kritisch ab 22
Bevölkerung:     12–30, kritisch ab 35
Aufklärung:      schnell auf 21+, später 24–28
Lebensqualität:  mittelfristig 18–26, nicht blind früh maximieren
Umweltbelastung: 5–17, kritisch ab 20
Produktion:      eher 4–12, nur bei niedriger Umwelt höher
Sanierung:       8–18
```

Die Bevölkerung ändert sich durch `box13(Population Growth) * boxW(Population)`, wodurch hohe Vermehrungsrate bei wachsender Bevölkerung zunehmend gefährlich wird. [oeko_env.txt]

Hohe Bevölkerung senkt Lebensqualität über `box14`, und dieser negative Effekt wird bei hoher Bevölkerung immer stärker. [oeko_env.txt]

Lebensqualität beeinflusst die Vermehrungsrate über `box11`, wobei sehr niedrige Lebensqualität die Vermehrungsrate stark senken kann, mittlere Lebensqualität sie aber oft erhöht. [oeko_env.txt]

Darum sollte der Agent Lebensqualität am Anfang nicht blind maximal erhöhen, solange die Vermehrungsrate noch nicht über den Extra-Hebel kontrollierbar ist. [oeko_env.txt]

---

## Wichtige Korrektur gegenüber dem alten Agenten

Folgende Logik aus dem alten Ansatz ist falsch:

```python
if Pop > 25 and PG > 12:
    spend(4, min(3, PG - 12))
```

Diese Aktion erhöht `POPULATION_GROWTH`, weil Aktionen auf Index 4 direkt auf die Vermehrungsrate addiert werden. [oeko_env.txt]

Der verbesserte Agent setzt deshalb `PG_action` standardmäßig immer auf `0`. [oeko_env.txt]

Eine positive Aktion auf Vermehrungsrate sollte praktisch nur dann erlaubt sein, wenn die Vermehrungsrate gefährlich niedrig ist, etwa `PG <= 5`. [oeko_env.txt]

---

# Verbesserter Heuristik-Agent

Der folgende Agent generiert eine begrenzte Menge plausibler Aktionen, simuliert jede davon mit einer Kopie des Environments und wählt die beste sichere Aktion. [oeko_env.txt]

Er ist bewusst konservativ bei Vermehrungsrate und Bevölkerung. [oeko_env.txt]

```python
import numpy as np
from copy import deepcopy

# Falls OekoEnv und GetBoxes im selben Modul verfügbar sind:
# from oeko_env import OekoEnv, GetBoxes


def semantic_to_gym_action(a):
    """
    Semantische Aktion:
        [Sanierung, Produktion_delta, Aufklärung, Lebensqualität, Vermehrungsrate, extra]

    Gym-Action:
        action + Amin, wobei Amin = [0, -28, 0, 0, 0, -5].
    """
    return np.array([
        a[0],
        a[1] + 28,
        a[2],
        a[3],
        a[4],
        a[5] + 5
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


def allowed_extra_for_expected_education(A_after_action):
    """
    Der Extra-Wert wird im Environment nur wirksam, wenn Aufklärung >= 21 ist.
    Das Environment begrenzt extra zusätzlich abhängig von A.
    """
    if A_after_action >= 28:
        return -5
    elif A_after_action >= 24:
        return -4
    elif A_after_action >= 21:
        return -3
    else:
        return 0


def clone_env_from_state(env, V):
    """
    Erzeugt eine Kopie des Environments mit gegebenem V-Zustand.
    Wichtig: reset(options={"v": V}) wird vom Environment unterstützt.
    """
    new_env = OekoEnv(render_mode=None, language=env.language)
    new_env.reset(options={"v": np.array(V, dtype=int)})
    return new_env


def is_semantic_action_valid(V, a):
    """
    Prüft die wichtigsten Gültigkeitsbedingungen, bevor env.step aufgerufen wird.
    """
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V)
    dS, dPr, dA, dLQ, dPG, extra = map(int, a)

    # Aktionskosten laut Environment:
    # S + abs(Production) + Education + QualityOfLife + PopulationGrowth
    used = dS + abs(dPr) + dA + dLQ + dPG

    if used < 0 or used > AP:
        return False

    # Direkte Aktionsgrenzen nach Anwendung auf die ersten fünf Variablen.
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

    # Extra semantisch muss im erlaubten Rohbereich liegen.
    if not (-5 <= extra <= 5):
        return False

    return True


def generate_candidate_actions(V):
    """
    Erzeugt plausible, aber nicht zu viele Aktionen.

    Leitideen:
    - Vermehrungsrate direkt fast nie erhöhen.
    - Aufklärung schnell auf 21 bringen.
    - Extra negativ setzen, sobald Aufklärung voraussichtlich hoch genug ist.
    - Produktion bei hoher Umwelt eher senken.
    - Lebensqualität vor A>=21 nicht blind maximal pushen.
    """
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V)

    candidates = []

    # Mögliche Sanierungsinvestitionen.
    if U >= 20:
        s_options = [0, 2, 4, 6, 8]
    elif U >= 15:
        s_options = [0, 2, 4, 6]
    elif U >= 9:
        s_options = [0, 1, 2, 3, 4]
    else:
        s_options = [0, 1, 2]

    # Mögliche Produktionsänderungen.
    # Produktion negativ kostet Punkte, ist aber wichtig gegen Umweltbelastung.
    if U >= 18:
        pr_options = [-8, -6, -4, -2, 0]
    elif U >= 13:
        pr_options = [-5, -3, -2, 0]
    elif U <= 6 and PG < 18:
        pr_options = [-2, 0, 1, 2]
    else:
        pr_options = [-3, -1, 0, 1]

    # Mögliche Aufklärungsinvestitionen.
    # Wenn A < 21, wird A stark priorisiert.
    if A < 14:
        a_options = [0, 3, 5, 7, 9]
    elif A < 21:
        a_options = [0, 2, 4, 6, 8]
    elif A < 24:
        a_options = [0, 1, 2, 3]
    else:
        a_options = [0, 1, 2]

    # Lebensqualität nicht zu früh übertreiben, wenn PG hoch und A<21.
    if A < 21 and PG >= 20:
        lq_options = [0, 1, 2]
    elif LQ <= 8:
        lq_options = [2, 4, 6, 8]
    elif LQ < 18:
        lq_options = [0, 2, 4, 6]
    elif LQ < 24:
        lq_options = [0, 1, 2, 4]
    else:
        lq_options = [0, 1, 2]

    # Vermehrungsrate direkt fast nie erhöhen.
    # Nur bei extrem niedriger PG erlauben wir kleine Erhöhung.
    if PG <= 4 and Pop < 18:
        pg_options = [0, 1, 2]
    elif PG <= 7 and Pop < 15:
        pg_options = [0, 1]
    else:
        pg_options = [0]

    for dS in s_options:
        for dPr in pr_options:
            for dA in a_options:
                for dLQ in lq_options:
                    for dPG in pg_options:
                        A_expected = A + dA
                        extra = allowed_extra_for_expected_education(A_expected)

                        # Wenn PG sehr niedrig ist, keinen negativen Extra-Wert setzen.
                        if PG <= 8:
                            extra = 0

                        # Wenn PG sehr hoch ist, immer maximal möglichen negativen Extra-Wert setzen.
                        if PG >= 20:
                            extra = allowed_extra_for_expected_education(A_expected)

                        sem = [dS, dPr, dA, dLQ, dPG, extra]

                        if is_semantic_action_valid(V, sem):
                            candidates.append(sem)

    # Fallback: Nullaktion mit möglichem Extra.
    extra = allowed_extra_for_expected_education(A)
    if PG <= 8:
        extra = 0
    fallback = [0, 0, 0, 0, 0, extra]

    if is_semantic_action_valid(V, fallback):
        candidates.append(fallback)

    return candidates


def score_state_after_action(V_next, info, done):
    """
    Bewertungsfunktion für Folgezustände.

    Sie ist bewusst stark auf Vermehrungsrate und Bevölkerung abgesichert.
    """
    S, Pr, A, LQ, PG, U, Pop, Pol, R, AP = map(int, V_next)

    # Harte Todesfälle vermeiden.
    if done:
        # Wenn das Spiel ab Runde 10 mit guter Balance endet, darf es gut sein.
        # Frühe Tode oder schlechte Balance werden hart bestraft.
        bal = info.get("balance", 0)
        if R >= 10 and bal > 0:
            return 10000 + 1000 * bal
        return -1_000_000

    score = 0.0

    # Hauptziel: langfristig hohe Politik und hohe Lebensqualität.
    score += 10.0 * Pol
    score += 4.0 * LQ
    score += 2.5 * A

    # Aufklärung bis 21 stark belohnen, weil dann Extra-Kontrolle freigeschaltet wird.
    if A < 21:
        score -= 30.0 * (21 - A)
    else:
        score += 80.0

    # Vermehrungsrate-Zielkorridor.
    # Sehr hohe PG ist extrem gefährlich.
    if PG < 6:
        score -= 40.0 * (6 - PG)
    elif 6 <= PG <= 18:
        score += 80.0 - 2.0 * abs(PG - 12)
    elif 18 < PG <= 22:
        score -= 25.0 * (PG - 18)
    else:
        score -= 200.0 * (PG - 22)

    # Bevölkerung-Zielkorridor.
    if Pop < 8:
        score -= 60.0 * (8 - Pop)
    elif 8 <= Pop <= 30:
        score += 60.0 - 1.5 * abs(Pop - 20)
    elif 30 < Pop <= 36:
        score -= 30.0 * (Pop - 30)
    else:
        score -= 200.0 * (Pop - 36)

    # Umweltbelastung kontrollieren.
    if U <= 3:
        # Zu niedrige Umweltbelastung kann wegen weiterer Sanierungsschritte ebenfalls riskant sein.
        score -= 20.0 * (4 - U)
    elif 4 <= U <= 15:
        score += 40.0
    elif 15 < U <= 20:
        score -= 25.0 * (U - 15)
    else:
        score -= 200.0 * (U - 20)

    # Produktion nicht zu hoch, aber auch nicht völlig unnütz niedrig.
    if Pr < 4:
        score -= 10.0 * (4 - Pr)
    elif 4 <= Pr <= 12:
        score += 25.0
    elif 12 < Pr <= 16:
        score -= 10.0 * (Pr - 12)
    else:
        score -= 40.0 * (Pr - 16)

    # Sanierung im sinnvollen Bereich.
    if S < 6 and U >= 10:
        score -= 20.0 * (6 - S)
    elif 8 <= S <= 20:
        score += 20.0

    # Aktionspunkte nicht überlaufen lassen.
    if AP > 32:
        score -= 50.0 * (AP - 32)
    elif 5 <= AP <= 28:
        score += 10.0

    # Ab Runde 10 echte Balance zusätzlich berücksichtigen.
    balance_always = info.get("balance (always)", 0)
    if R >= 10:
        score += 50.0 * balance_always

    return score


def choose_action_population_safe(env):
    """
    Hauptfunktion: Wähle eine robuste Aktion für den aktuellen env.V-Zustand.

    Rückgabe ist eine Gym-kompatible Aktion.
    """
    V = env.V.copy()
    candidates = generate_candidate_actions(V)

    best_sem = None
    best_score = -float("inf")

    for sem in candidates:
        gym_action = semantic_to_gym_action(sem)

        # Simuliere in Kopie, damit echtes env nicht verändert wird.
        test_env = clone_env_from_state(env, V)

        try:
            obs, reward, terminated, truncated, info = test_env.step_w_o_clip(gym_action)
            V_next = test_env.V.copy()
        except Exception:
            continue

        sc = score_state_after_action(V_next, info, terminated)

        # Kleine Zusatzstrafe für direkte PG-Erhöhung, außer bei sehr niedriger PG.
        if sem[4] > 0 and V[4] > 6:
            sc -= 500.0 * sem[4]

        # Bonus, wenn Extra negativ genutzt wird, während PG hoch ist.
        if V[4] >= 18 and sem[5] < 0:
            sc += 40.0 * abs(sem[5])

        if sc > best_score:
            best_score = sc
            best_sem = sem

    if best_sem is None:
        # Ultimativer Fallback: nichts tun, Gym-kompatibel.
        best_sem = [0, 0, 0, 0, 0, 0]

    return semantic_to_gym_action(best_sem)
```

---

## Warum dieser Agent robuster ist

Der Agent erhöht die Vermehrungsrate normalerweise nie direkt, weil eine positive Aktion auf Index 4 die Vermehrungsrate unmittelbar erhöht. [oeko_env.txt]

Er priorisiert Aufklärung unter 21 stark, weil erst ab Aufklärung 21 der `extra`-Hebel für die Vermehrungsrate wirksam wird. [oeko_env.txt]

Er setzt den Extra-Hebel bei hoher Vermehrungsrate negativ, weil `get_box9` ab Aufklärung 21 den Extra-Wert statt der normalen `box9`-Tabelle verwendet. [oeko_env.txt]

Er pusht Lebensqualität vor Aufklärung 21 nicht blind nach oben, weil mittlere Lebensqualität über `box11` die Vermehrungsrate erhöhen kann. [oeko_env.txt]

Er simuliert jede Kandidatenaktion, bevor sie wirklich gespielt wird, sodass offensichtliche Todeszüge wie „Vermehrungsrate zu hoch“ aussortiert werden. [oeko_env.txt]

Er bestraft hohe Bevölkerung stark, weil Bevölkerung über `box14` Lebensqualität reduziert. [oeko_env.txt]

Er bestraft hohe Umweltbelastung stark, weil Umweltbelastung über `box6` Lebensqualität reduzieren kann. [oeko_env.txt]

---

## Noch stärkere Variante: Zwei-Schritt-Vorschau

Wenn der Agent weiterhin gelegentlich in Fallen läuft, solltest du nicht nur eine Runde vorausschauen, sondern zwei Runden. [oeko_env.txt]

Das hilft besonders bei Vermehrungsrate und Bevölkerung, weil Bevölkerung erst über `box13 * boxW` nach der Vermehrungsratenentwicklung reagiert. [oeko_env.txt]

Hier ist eine einfache Zwei-Schritt-Erweiterung:

```python
def choose_action_population_safe_2ply(env, second_layer_limit=40):
    V = env.V.copy()
    first_candidates = generate_candidate_actions(V)

    best_sem = None
    best_score = -float("inf")

    for sem1 in first_candidates:
        gym1 = semantic_to_gym_action(sem1)
        env1 = clone_env_from_state(env, V)

        try:
            obs1, reward1, done1, trunc1, info1 = env1.step_w_o_clip(gym1)
            V1 = env1.V.copy()
        except Exception:
            continue

        sc1 = score_state_after_action(V1, info1, done1)

        if done1:
            total_score = sc1
        else:
            second_candidates = generate_candidate_actions(V1)

            # Begrenze zweite Ebene grob, damit es schnell bleibt.
            scored_second = []
            for sem2 in second_candidates:
                # Vorfilter: keine unnötige direkte PG-Erhöhung.
                if sem2[4] > 0 and V1[4] > 6:
                    continue

                gym2 = semantic_to_gym_action(sem2)
                env2 = clone_env_from_state(env, V1)

                try:
                    obs2, reward2, done2, trunc2, info2 = env2.step_w_o_clip(gym2)
                    V2 = env2.V.copy()
                except Exception:
                    continue

                sc2 = score_state_after_action(V2, info2, done2)
                scored_second.append(sc2)

            if scored_second:
                total_score = sc1 + 0.85 * max(scored_second)
            else:
                total_score = sc1 - 10000

        if total_score > best_score:
            best_score = total_score
            best_sem = sem1

    if best_sem is None:
        best_sem = [0, 0, 0, 0, 0, 0]

    return semantic_to_gym_action(best_sem)
```

Diese Zwei-Schritt-Variante ist langsamer, aber deutlich besser gegen kurzfristig unsichtbare Kipp-Effekte. [oeko_env.txt]

---

## Minimaler Testloop

So kannst du den Agenten testen:

```python
env = OekoEnv(render_mode=None, language="de")
obs, info = env.reset()

trajectory = []

for t in range(30):
    action = choose_action_population_safe_2ply(env)
    sem = gym_to_semantic_action(action)

    obs, reward, terminated, truncated, info = env.step(action)

    trajectory.append({
        "round": int(env.V[env.ROUND]),
        "semantic_action": sem,
        "V": env.V.copy(),
        "reward": reward,
        "info": info
    })

    print(
        "Runde", env.V[env.ROUND],
        "Aktion", sem,
        "V", env.V,
        "Balance", info.get("balance"),
        "Done", terminated,
        info.get("done_reason"),
        info.get("done_reason_detail"),
    )

    if terminated:
        break
```

---

## Wenn du ihn noch konservativer machen willst

Falls der Agent immer noch zu hohe Vermehrungsrate bekommt, erhöhe diese Strafen:

```python
elif 18 < PG <= 22:
    score -= 50.0 * (PG - 18)
else:
    score -= 400.0 * (PG - 22)
```

Das macht den Agenten deutlich vorsichtiger gegenüber Vermehrungsraten über 18.

Falls die Bevölkerung zu stark steigt, erhöhe diese Strafen:

```python
elif 30 < Pop <= 36:
    score -= 60.0 * (Pop - 30)
else:
    score -= 400.0 * (Pop - 36)
```

Das macht den Agenten deutlich vorsichtiger gegenüber Bevölkerungswachstum.

Falls der Agent Lebensqualität zu früh zu stark erhöht, kannst du in `generate_candidate_actions` diese Bedingung verschärfen:

```python
if A < 21 and PG >= 18:
    lq_options = [0, 1]
```

Das verhindert, dass Lebensqualität die Vermehrungsrate über `box11` weiter antreibt, bevor der Extra-Hebel verfügbar ist. [oeko_env.txt]

---

## Kurzfassung

Der alte Agent stirbt, weil er die Vermehrungsrate durch positive Aktionen auf Index 4 versehentlich erhöht. [oeko_env.txt]

Der neue Agent setzt `PG_action` fast immer auf `0`, rushes Aufklärung auf `21+`, nutzt dann den kostenlosen negativen Extra-Hebel und wählt Aktionen nur nach simulierter Sicherheitsprüfung. [oeko_env.txt]

Für dieses Environment ist eine 1- oder 2-Schritt-Vorschau deutlich zuverlässiger als eine starre Regelstrategie. [oeko_env.txt]