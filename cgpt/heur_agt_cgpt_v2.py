import time
# from copy import deepcopy
import numpy as np

from oekolopoly.oekolopoly.envs.oeko_env import OekoEnv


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

    extra = allowed_extra_for_expected_education(A)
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

                        sem = [dS, dPr, dA, dLQ, dPG - extra, extra]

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
    ORIG_CGPT = True                      # True: original code from CGPT4-de.md; False: mod WK
    if ORIG_CGPT:
        if PG < 6:                        # orig from CGPT
            score -= 40.0 * (6 - PG)
        elif 6 <= PG <= 18:
            score += 80.0 - 2.0 * abs(PG - 12)
        elif 18 < PG <= 22:
            score -= 25.0 * (PG - 18)
        else:
            score -= 200.0 * (PG - 22)
    else:
        if PG < 13:                          # mod by WK
            score -= 400.0 * (13 - PG)
        elif 13 <= PG <= 17:
            score += 80.0 - 2.0 * abs(PG - 12)
        elif 17 < PG <= 22:
            score -= 75.0 * (PG - 18)
        else:
            score -= 200.0 * (PG - 22)

    # Bevölkerung-Zielkorridor.
    if ORIG_CGPT:
        if Pop < 8:                       # orig from CGPT
            score -= 60.0 * (8 - Pop)
        elif 8 <= Pop <= 30:
            score += 60.0 - 1.5 * abs(Pop - 20)
        elif 30 < Pop <= 36:
            score -= 30.0 * (Pop - 30)
        else:
            score -= 200.0 * (Pop - 36)
    else:
        if Pop < 8:                         # mod by WK
            score -= 200.0 * (8 - Pop)
        elif 8 <= Pop <= 30:
            score -= 30.0 + 1.5 * abs(Pop - 20)
        elif 30 < Pop <= 36:
            score += 60.0 * (Pop - 30)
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


def run_epi_with_choose(env):
    start = time.perf_counter()
    obs, _ = env.reset()
    done = False
    i = 1
    np.set_printoptions(formatter={'int': lambda x: f"{x:2d}"})
    print(f" r [ S Pr  A LQ PG ex] [ S Pr  A LQ PG  U Pop P  R AP]")
    print(f" 0 [                 ] {env.V}")
    while not done:
        a = choose_action_population_safe(env)   # (obs + env.Vmin)
        obs, reward, done, truncated, info = env.step(a)
        print(f"{i:2d} {a + env.Amin} {env.V}")
        i += 1
    print(f"Died at round {info['round']}.")
    print(f"Finished with balance: {info['balance']:7.3f} and done_reason: {info['done_reason']}")
    print(f"   done_reason_detail: {info['done_reason_detail']}")
    print(f"elapsed time: {time.perf_counter() - start:7.5f} sec")
    np.set_printoptions()


if __name__ == "__main__":
    env = OekoEnv()
    # test_valid_real_acts(env)
    # test_choose_action(env)
    run_epi_with_choose(env)
    dummy =0