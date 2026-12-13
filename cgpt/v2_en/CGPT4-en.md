
# Question to CGPT 5.5
Great, it is compilable, but the agent dies after 6 actions a "Reproduction Rate too high" death. The same happens with depth=3, now it dies even after 5 actions for the same reason. Can you advise a better agent, given this info? 
And do you think that the first two action 
Round 0 action natural: [2, 0, 0, 6, 0, 0] and
Round 1 action natural: [0, -1, 4, 4, 0, 0] are good actions according your "Bottom-line Playbook"? Would you perhaps propose other actions for the first two rounds?

# Answer CGPT 5.5
Yes — based on the failure mode, the previous agent’s value function was **over-rewarding early Quality of Life** and **under-penalizing Reproduction Rate / Population Growth**. [oeko_env.txt]

In this implementation, the variable called `POPULATION_GROWTH` / “Reproduction Rate” starts at `20`, has a legal range of `1..29`, and immediately kills the episode if it rises above `29`. [oeko_env.txt]

Your reported opening actions are therefore **not good** for this specific environment, even though they superficially improve the eventual scoring variable Quality of Life. [oeko_env.txt]

The key problem is that high Quality of Life increases Reproduction Rate through `box11`, while low Quality of Life can reduce Reproduction Rate. [oeko_env.txt]

Also, Education below `21` does **not** let you use the `Extra` action to reduce Reproduction Rate, because `extra_points` is forced to `0` when Education is below `21`. [oeko_env.txt]

So the correct early-game plan is more counterintuitive:

> **Do not raise Quality of Life early. First rush Education to 21, while allowing Quality of Life to stay modest or even low enough to suppress Reproduction Rate.**

Once Education reaches `21+`, use the sixth action field, `Extra`, negatively to control Reproduction Rate. [oeko_env.txt]

---

## Are your first two actions good?

Your Round 0 action was:

```text
[2, 0, 0, 6, 0, 0]
```

This is **bad for this environment**, because it spends 6 of the initial 8 points directly on Quality of Life while doing nothing for Education. [oeko_env.txt]

Quality of Life is part of the final balance formula, but early Quality of Life can increase Reproduction Rate via `box11`, and you cannot yet counteract that with negative `Extra` because Education is below `21`. [oeko_env.txt]

Your Round 1 action was:

```text
[0, -1, 4, 4, 0, 0]
```

This is better than Round 0 because it invests in Education and reduces Production, but it still spends heavily on Quality of Life before Education reaches `21`. [oeko_env.txt]

I would replace the first two actions with something like:

```text
Round 0: [3, 0, 5, 0, 0, 0]
Round 1: [2, -1, 6, 0, 0, 0]
```

The point of these actions is to raise Education aggressively, improve Sanitation enough to restrain Environment damage, avoid early Quality-of-Life spending, and slightly reduce Production to slow Environment damage. [oeko_env.txt]

Another reasonable opening is:

```text
Round 0: [2, 0, 6, 0, 0, 0]
Round 1: [3, -1, 5, 0, 0, 0]
```

The exact best opening depends on the resulting Points after Round 0, but the important correction is: **early Education yes, early Quality of Life no**. [oeko_env.txt]

---

# Better complete agent

Below is a revised executable agent.

The main changes are:

1. It has a hard safety rule: **if Education < 21, avoid Quality-of-Life spending except in emergencies**. [oeko_env.txt]
2. It treats Reproduction Rate / Population Growth as an early critical danger variable. [oeko_env.txt]
3. It heavily rewards reaching Education `21+` before raising Quality of Life. [oeko_env.txt]
4. It uses negative `Extra` once Education is high enough. [oeko_env.txt]
5. It includes hard-coded safer opening candidates. [oeko_env.txt]

Save this as `play_oeko_strategy_v2.py`.

```python
# play_oeko_strategy_v2.py

import copy
import itertools
import numpy as np

from oekolopoly.oekolopoly.envs.oeko_env import OekoEnv
from oekolopoly.oekolopoly.envs.get_boxes2 import GetBoxes


AMIN = np.array([0, -28, 0, 0, 0, -5], dtype=np.int64)

S  = OekoEnv.SANITATION
PR = OekoEnv.PRODUCTION
ED = OekoEnv.EDUCATION
QL = OekoEnv.QUALITY_OF_LIFE
PG = OekoEnv.POPULATION_GROWTH
ENV = OekoEnv.ENVIRONMENT
POP = OekoEnv.POPULATION
POL = OekoEnv.POLITICS
ROUND = OekoEnv.ROUND
PTS = OekoEnv.POINTS

_TMP_ENV = OekoEnv()
VMIN = _TMP_ENV.Vmin.copy()
VMAX = _TMP_ENV.Vmax.copy()


def natural_to_raw(a_nat):
    a_nat = np.array(a_nat, dtype=np.int64)
    return a_nat - AMIN


def raw_to_natural(a_raw):
    a_raw = np.array(a_raw, dtype=np.int64)
    return a_raw + AMIN


def action_cost(a_nat):
    a_nat = np.array(a_nat, dtype=np.int64)
    return int(a_nat[0] + abs(a_nat[1]) + a_nat[2] + a_nat[3] + a_nat[4])


def controlled_values_valid(v, a_nat):
    for i in range(5):
        new_val = int(v[i] + a_nat[i])
        if new_val < int(VMIN[i]) or new_val > int(VMAX[i]):
            return False
    return True


def boxD_for_qol(qol):
    qol = int(max(1, min(29, qol)))
    return GetBoxes.get_boxD(qol)


def balance_estimate(v):
    boxD = boxD_for_qol(v[QL])
    numerator = float((boxD * 3 + int(v[POL])) * 10)
    denominator = float(int(v[ROUND]) + 3)
    return numerator / denominator


def pg_extra_bounds(education):
    education = int(education)
    if 21 <= education <= 23:
        return -3, 3
    if 24 <= education <= 27:
        return -4, 4
    if 28 <= education <= 29:
        return -5, 5
    return 0, 0


def allowed_extra_values(education, pg=None, pop=None):
    lo, hi = pg_extra_bounds(education)
    vals = list(range(lo, hi + 1))

    if lo == 0 and hi == 0:
        return [0]

    if pg is None:
        return vals

    pg = int(pg)
    pop = int(pop) if pop is not None else 21

    # Bias toward lowering reproduction when it is high.
    if pg >= 23 or pop >= 32:
        return [x for x in vals if x <= -2]
    if pg >= 20:
        return [x for x in vals if x <= -1]
    if pg >= 17:
        return [x for x in vals if x <= 0]
    if pg <= 10 and pop <= 18:
        return [x for x in vals if x >= 0]

    return [x for x in [-1, 0, 1] if x in vals]


def danger_penalty(v):
    sanitation = int(v[S])
    production = int(v[PR])
    education = int(v[ED])
    quality = int(v[QL])
    pg = int(v[PG])
    environment = int(v[ENV])
    population = int(v[POP])
    politics = int(v[POL])
    points = int(v[PTS])

    penalty = 0.0

    # Very strong penalty for Reproduction Rate danger.
    if pg >= 24:
        penalty += 1500 * (pg - 23) ** 2
    elif pg >= 21:
        penalty += 300 * (pg - 20) ** 2
    elif pg <= 4:
        penalty += 500 * (5 - pg) ** 2

    # Environment danger.
    if environment >= 23:
        penalty += 1000 * (environment - 22) ** 2
    elif environment >= 18:
        penalty += 120 * (environment - 17) ** 2

    # Quality of Life lower bound danger.
    if quality <= 3:
        penalty += 2000 * (4 - quality) ** 2
    elif quality <= 6:
        penalty += 300 * (7 - quality) ** 2

    # Population danger.
    if population >= 40:
        penalty += 1000 * (population - 39) ** 2
    elif population >= 34:
        penalty += 150 * (population - 33) ** 2
    if population <= 4:
        penalty += 1000 * (5 - population) ** 2

    # Points danger.
    if points > 36:
        penalty += 100000
    elif points >= 33:
        penalty += 1000 * (points - 32) ** 2
    if points < 0:
        penalty += 100000

    # Generic legal-range edge penalty.
    for idx in [S, PR, ED, QL, PG, ENV]:
        x = int(v[idx])
        if x <= 2:
            penalty += 1000 * (3 - x) ** 2
        if x >= 28:
            penalty += 1000 * (x - 27) ** 2

    if politics <= -8:
        penalty += 800 * (-7 - politics) ** 2
    if politics >= 35:
        penalty += 800 * (politics - 34) ** 2

    # Production-environment interaction.
    if production >= 20 and environment >= 17:
        penalty += 100 * (production - 19) ** 2

    # Early-game mistake: high QL before Education control.
    if education < 21 and quality >= 14:
        penalty += 250 * (quality - 13) ** 2

    return penalty


def evaluate_state(env, done=False, info=None):
    v = env.V

    round_no = int(v[ROUND])
    education = int(v[ED])
    quality = int(v[QL])
    pg = int(v[PG])
    environment = int(v[ENV])
    population = int(v[POP])
    politics = int(v[POL])
    production = int(v[PR])
    points = int(v[PTS])

    score = 0.0

    bal = balance_estimate(v)
    boxD = boxD_for_qol(quality)

    # Before Education 21, the main objective is not QL; it is control.
    if education < 21:
        score += 180 * education
        score += 80 * max(0, 21 - pg)
        score += 50 * max(0, 18 - environment)

        # Do not reward high QL early because it tends to increase PG.
        if quality <= 10:
            score += 150
        elif quality <= 13:
            score += 50
        else:
            score -= 120 * (quality - 13)

    else:
        # After Education control is unlocked, QL becomes the main objective.
        score += 120 * bal
        score += 45 * politics
        score += 220 * boxD
        score += 35 * quality

        if quality >= 27:
            score += 600
        elif quality >= 24:
            score += 350
        elif quality >= 20:
            score += 150

        # Reproduction should be kept under control even after ED 21.
        if 10 <= pg <= 17:
            score += 250
        elif pg <= 20:
            score += 100
        else:
            score -= 400 * (pg - 20)

    # Always reward the Education milestone.
    if education >= 21:
        score += 1000
    else:
        score -= 120 * (21 - education)

    # Environment band.
    if 7 <= environment <= 17:
        score += 180

    # Production should be moderate.
    if 10 <= production <= 18:
        score += 120
    elif production > 21:
        score -= 80 * (production - 21)

    # Population band.
    if 16 <= population <= 30:
        score += 160

    # Points band.
    if 4 <= points <= 30:
        score += 80

    # Endgame scoring.
    if round_no >= 20 and education >= 21:
        score += 100 * politics + 120 * quality + 300 * boxD
        if quality < 27:
            score -= 200 * (27 - quality)

    score -= danger_penalty(v)

    if done:
        if info is not None and "balance" in info:
            score += 10000 * float(info["balance"])

        # Death before round 30 is usually bad.
        if round_no < 30:
            score -= 20000

        # Reproduction-rate death should be strongly avoided.
        if info is not None:
            reason = str(info.get("done_reason", ""))
            detail = str(info.get("done_reason_detail", ""))
            if "Repro" in reason or "Reproduction" in reason or "Rate" in reason or "29" in detail:
                score -= 50000

    return score


def safer_opening_actions(round_no):
    """
    Hand-injected safe opening candidates in natural coordinates.

    The main idea is:
    - rush Education,
    - add some Sanitation,
    - avoid QL spending,
    - sometimes reduce Production slightly.
    """
    if round_no == 0:
        return [
            [3, 0, 5, 0, 0, 0],
            [2, 0, 6, 0, 0, 0],
            [4, 0, 4, 0, 0, 0],
            [3, -1, 4, 0, 0, 0],
        ]

    if round_no == 1:
        return [
            [2, -1, 6, 0, 0, 0],
            [3, -1, 5, 0, 0, 0],
            [2, 0, 6, 0, 0, 0],
            [4, -2, 4, 0, 0, 0],
        ]

    if round_no == 2:
        return [
            [2, -1, 6, 0, 0, 0],
            [3, -2, 5, 0, 0, 0],
            [1, 0, 7, 0, 0, 0],
            [4, -2, 4, 0, 0, 0],
        ]

    return []


def rule_based_suggestions(v):
    points = int(v[PTS])
    round_no = int(v[ROUND])

    sanitation = int(v[S])
    production = int(v[PR])
    education = int(v[ED])
    quality = int(v[QL])
    pg = int(v[PG])
    environment = int(v[ENV])
    population = int(v[POP])

    suggestions = []

    # Add safer opening candidates.
    suggestions.extend(safer_opening_actions(round_no))

    # Always allow doing nothing.
    suggestions.append([0, 0, 0, 0, 0, 0])

    # Pre-Education-21 policy: rush Education, avoid QL.
    if education < 21:
        suggestions.extend([
            [0, 0, 8, 0, 0, 0],
            [1, 0, 7, 0, 0, 0],
            [2, 0, 6, 0, 0, 0],
            [3, 0, 5, 0, 0, 0],
            [2, -1, 6, 0, 0, 0],
            [3, -1, 5, 0, 0, 0],
            [4, -2, 4, 0, 0, 0],
        ])

        # If QL is dangerously low, allow a little QL, but not much.
        if quality <= 5:
            suggestions.extend([
                [2, 0, 4, 2, 0, 0],
                [1, -1, 5, 1, 0, 0],
            ])

        # If environment is high, repair more aggressively.
        if environment >= 18:
            suggestions.extend([
                [5, -2, 3, 0, 0, 0],
                [6, -3, 2, 0, 0, 0],
                [4, -4, 2, 0, 0, 0],
            ])

        return suggestions

    # Post-Education-21 policy: now use extra to control PG.
    extras = allowed_extra_values(education, pg=pg, pop=population)

    base_moves = []

    if pg >= 23:
        base_moves.extend([
            [2, -2, 0, 0, 0, min(extras)],
            [4, -3, 0, 0, 0, min(extras)],
            [0, -4, 0, 0, 0, min(extras)],
        ])

    if environment >= 22:
        base_moves.extend([
            [6, -3, 0, 0, 0, min(extras)],
            [8, -4, 0, 0, 0, min(extras)],
        ])
    elif environment >= 18:
        base_moves.extend([
            [4, -2, 0, 1, 0, min(extras)],
            [5, -1, 0, 0, 0, min(extras)],
        ])

    # Quality push after PG control is available.
    if quality < 20:
        base_moves.extend([
            [1, 0, 0, 4, 0, min(extras)],
            [2, -1, 0, 4, 0, min(extras)],
            [0, 0, 0, 5, 0, min(extras)],
        ])
    elif quality < 24:
        base_moves.extend([
            [0, 0, 0, 5, 0, min(extras)],
            [1, 0, 0, 6, 0, min(extras)],
            [2, -1, 0, 5, 0, min(extras)],
        ])
    elif quality < 27:
        base_moves.extend([
            [0, 0, 0, 4, 0, min(extras)],
            [1, 0, 0, 4, 0, min(extras)],
        ])
    else:
        base_moves.extend([
            [1, 0, 0, 0, 0, min(extras)],
            [0, -1, 0, 0, 0, min(extras)],
            [2, -1, 0, 0, 0, min(extras)],
        ])

    # Spend surplus points if needed.
    if points >= 28:
        base_moves.extend([
            [4, -2, 0, 6, 0, min(extras)],
            [6, -3, 0, 5, 0, min(extras)],
            [2, 0, 0, 8, 0, min(extras)],
        ])

    suggestions.extend(base_moves)

    # Expand extra alternatives.
    expanded = []
    for s in suggestions:
        for ex in extras:
            ss = list(s)
            ss[5] = ex
            expanded.append(ss)

    return expanded


def generate_candidate_actions(env):
    v = env.V.copy()
    points = int(v[PTS])
    round_no = int(v[ROUND])
    education = int(v[ED])
    pg = int(v[PG])
    population = int(v[POP])

    nat_candidates = []
    nat_candidates.extend(rule_based_suggestions(v))

    # Smaller, safer grid before ED 21.
    if education < 21:
        sanitation_options = [0, 1, 2, 3, 4, 5, 6]
        production_options = [-4, -3, -2, -1, 0]
        education_options = [2, 3, 4, 5, 6, 7, 8]
        quality_options = [0]

        # Only allow tiny QL spending if it is needed for survival.
        if int(v[QL]) <= 5:
            quality_options = [0, 1, 2]

        pg_options = [0]
        extra_options = [0]

    else:
        sanitation_options = [0, 1, 2, 3, 4, 6, 8]
        production_options = [-5, -4, -3, -2, -1, 0, 1]
        education_options = [0, 1, 2]
        quality_options = [0, 1, 2, 4, 6, 8]
        pg_options = [0]
        extra_options = allowed_extra_values(education, pg=pg, pop=population)

    for a in itertools.product(
        sanitation_options,
        production_options,
        education_options,
        quality_options,
        pg_options,
        extra_options,
    ):
        a = np.array(a, dtype=np.int64)

        if action_cost(a) > points:
            continue

        if not controlled_values_valid(v, a):
            continue

        raw = natural_to_raw(a)

        if not env.action_space.contains(raw):
            continue

        nat_candidates.append(a)

    raw_candidates = []
    seen = set()

    for a in nat_candidates:
        a = np.array(a, dtype=np.int64)

        if action_cost(a) > points:
            continue

        if not controlled_values_valid(v, a):
            continue

        raw = natural_to_raw(a)

        if not env.action_space.contains(raw):
            continue

        key = tuple(int(x) for x in raw)
        if key in seen:
            continue

        seen.add(key)
        raw_candidates.append(raw)

    return raw_candidates


def clone_env(env):
    return copy.deepcopy(env)


def rollout_value(env, depth, discount=0.92):
    if depth <= 0 or env.done:
        return evaluate_state(env, done=env.done, info=None)

    candidates = generate_candidate_actions(env)

    if not candidates:
        return evaluate_state(env, done=env.done, info=None) - 100000

    scored = []

    for a in candidates:
        e2 = clone_env(env)
        obs, reward, done, truncated, info = e2.step(a)
        val = evaluate_state(e2, done=done, info=info)
        scored.append((val, a, e2, done, info))

    scored.sort(key=lambda x: x[0], reverse=True)

    # Slightly larger beam, because early PG control is delicate.
    top_k = 30 if depth >= 2 else 40

    best = -1e18

    for val, a, e2, done, info in scored[:top_k]:
        if done:
            total = val
        else:
            total = val + discount * rollout_value(e2, depth - 1, discount)

        if total > best:
            best = total

    return best


def choose_action_by_rollout(env, depth=2):
    candidates = generate_candidate_actions(env)

    if not candidates:
        raise RuntimeError("No valid candidate actions generated.")

    # Force safer openings for first two rounds by searching mostly among them.
    round_no = int(env.V[ROUND])

    scored = []

    for a in candidates:
        e2 = clone_env(env)
        obs, reward, done, truncated, info = e2.step(a)
        val = evaluate_state(e2, done=done, info=info)
        scored.append((val, a))

    scored.sort(key=lambda x: x[0], reverse=True)

    top_n = 50
    top_candidates = [a for _, a in scored[:top_n]]

    best_action = None
    best_score = -1e18
    debug_rows = []

    for a in top_candidates:
        e2 = clone_env(env)
        obs, reward, done, truncated, info = e2.step(a)

        score = evaluate_state(e2, done=done, info=info)

        if not done and depth > 1:
            score += 0.92 * rollout_value(e2, depth - 1)

        debug_rows.append((score, raw_to_natural(a), e2.V.copy(), info))

        if score > best_score:
            best_score = score
            best_action = a

    debug_rows.sort(key=lambda x: x[0], reverse=True)

    return best_action, best_score, debug_rows


def print_state(prefix, v):
    names = [
        "Sanitation",
        "Production",
        "Education",
        "Quality",
        "ReproRate",
        "Environment",
        "Population",
        "Politics",
        "Round",
        "Points",
    ]
    s = ", ".join(f"{name}={int(v[i])}" for i, name in enumerate(names))
    print(f"{prefix}: {s}")


def play_game(depth=2, verbose=True):
    env = OekoEnv(render_mode=None, language="en")
    obs, info = env.reset()

    if verbose:
        print_state("Initial", env.V)

    history = []

    while not env.done:
        action_raw, score, debug_rows = choose_action_by_rollout(env, depth=depth)
        action_nat = raw_to_natural(action_raw)

        prev_v = env.V.copy()
        obs, reward, done, truncated, info = env.step(action_raw)
        new_v = env.V.copy()

        history.append({
            "round_before": int(prev_v[ROUND]),
            "state_before": prev_v,
            "action_natural": action_nat.copy(),
            "action_raw": action_raw.copy(),
            "state_after": new_v.copy(),
            "reward": reward,
            "info": info,
            "search_score": score,
        })

        if verbose:
            print()
            print(f"Round {int(prev_v[ROUND])} action natural: {action_nat.tolist()} "
                  f"cost={action_cost(action_nat)} search_score={score:.2f}")
            print_state("After", new_v)
            print(f"balance_always={info['balance (always)']:.3f}, "
                  f"balance={info['balance']:.3f}, "
                  f"done={done}, reason={info['done_reason']} {info['done_reason_detail']}")

            if done:
                print("Top debug candidates from final decision:")
                for row in debug_rows[:5]:
                    sc, nat, vv, inf = row
                    print(f"  score={sc:.1f}, action={nat.tolist()}, "
                          f"after PG={int(vv[PG])}, QL={int(vv[QL])}, "
                          f"ED={int(vv[ED])}, ENV={int(vv[ENV])}, "
                          f"done_reason={inf.get('done_reason')}")

    if verbose:
        print()
        print("GAME OVER")
        print_state("Final", env.V)
        print(f"Final reward: {reward}")
        print(f"Final info: {info}")

    return env, history


if __name__ == "__main__":
    play_game(depth=2, verbose=True)
```

---

## Why this agent should behave better

The previous agent interpreted Quality of Life too simply as “always good,” but in this environment Quality of Life has a strong feedback into Reproduction Rate through `box11`. [oeko_env.txt]

At low Quality of Life, `box11` can reduce Reproduction Rate, while at medium Quality of Life it can increase Reproduction Rate. [oeko_env.txt]

That means early Quality-of-Life investment can kill you before Education unlocks negative `Extra` control. [oeko_env.txt]

The revised agent therefore delays Quality-of-Life investment until Education reaches at least `21`. [oeko_env.txt]

After Education reaches `21`, the revised agent uses negative `Extra` values because `get_box9` then uses the extra field instead of the normal Education-to-Reproduction-Rate table. [oeko_env.txt]

The revised agent also uses `Population Growth` action as `0`, because positive action on that variable directly increases the Reproduction Rate variable before the box updates. [oeko_env.txt]

---

## My recommended first two moves

If you want to test manually, I would start with:

```text
Round 0: [3, 0, 5, 0, 0, 0]
Round 1: [2, -1, 6, 0, 0, 0]
```

If Round 1 does not have enough Points for the second action, use:

```text
Round 1 fallback: [2, -1, 4, 0, 0, 0]
```

The first move spends the initial 8 points on Sanitation and Education instead of Quality of Life. [oeko_env.txt]

The second move continues Education rushing and reduces Production slightly to reduce Environment pressure. [oeko_env.txt]

I would not spend directly on Quality of Life in the first two rounds unless Quality of Life is close to the lower death boundary. [oeko_env.txt]

A compact early-game rule is:

```text
Before Education 21:
    Quality of Life spending = 0 unless Quality of Life <= 5.
    Population Growth spending = 0.
    Spend mostly on Education.
    Spend the rest on Sanitation and sometimes Production reduction.
After Education 21:
    Use negative Extra to pull Reproduction Rate down.
    Then start raising Quality of Life.
```

This is simpler and safer than the previous bottom-line playbook for this exact Python implementation. [oeko_env.txt]