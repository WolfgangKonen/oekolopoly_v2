import copy
import time

import numpy as np
from oekolopoly.oekolopoly.envs.oeko_env import OekoEnv


def real_to_env_action(real_action):
    # real action order:
    # [Sanitation, Production, Education, Quality of Life, Population Growth, Extra]
    Amin = np.array([0, -28, 0, 0, 0, -5])
    return np.array(real_action, dtype=np.int64) - Amin


def valid_real_actions(v, constrain_extra=True):
    points = int(v[9])
    actions = []

    # Restrict the branching factor to sensible human-like moves.
    for s in range(0, min(6, points) + 1):
        for pr in range(-5, 6):
            for ed in range(0, min(6, points) + 1):
                for ql in range(0, min(8, points) + 1):
                    for pg in range(0, min(4, points) + 1):
                        cost = s + abs(pr) + ed + ql + pg
                        if cost > points:
                            continue

                        # Check immediate action bounds for first five variables.
                        new_vals = v[:5] + np.array([s, pr, ed, ql, pg])
                        if not all(1 <= new_vals[i] <= 29 for i in range(5)):
                            continue

                        # Extra only matters when Education is high enough,
                        # but include the full range so the simulator can clamp as needed.
                        #
                        edu = v[2]
                        if constrain_extra:
                            # /WK/ add only the full range if edu > 20, else add only extra=0
                            e_max = 0 if edu <= 20 else 5
                        else:
                            # the original CGPT-version: add always the full range (seems to add too many states)
                            e_max = 5
                        for extra in range(-e_max, e_max+1):
                            actions.append([s, pr, ed, ql, pg, extra])
    return actions


def heuristic(v, info):
    S, Pr, Ed, QL, PG, Env, Pop, Pol, R, AP = map(int, v)

    # Approximate the environment's balance objective.
    # boxD levels from the file:
    boxD = [-6, -6, -4, -2, 0, 0, 1, 1, 1, 2,
             2, 2, 2, 2, 2, 2, 2, 2, 3, 3,
             3, 3, 3, 4, 4, 4, 4, 5, 5, 5]
    ql_index = max(0, min(29, QL))
    balance_like = (3 * boxD[ql_index] + Pol) * 10 / max(1, R + 3)

    # Soft target penalties.
    penalty = 0
    penalty += 2.0 * max(0, Env - 16)
    penalty += 1.0 * max(0, 6 - Env)
    penalty += 1.5 * max(0, 16 - QL)
    penalty += 1.0 * max(0, Pr - 20)
    penalty += 1.0 * max(0, 8 - Pr)
    penalty += 1.0 * max(0, Pop - 34)
    penalty += 1.0 * max(0, 8 - AP)
    penalty += 2.0 * max(0, AP - 32)
    penalty += 1.0 * max(0, PG - 22)

    # Prefer survival to later rounds.
    survival_bonus = 2.0 * R

    return balance_like + survival_bonus - penalty


def simulate_from_state(v, action):
    env = OekoEnv()
    env.reset(options={"v": np.array(v, dtype=np.int64)})
    obs, reward, done, truncated, info = env.step(real_to_env_action(action))
    return env.V.copy(), reward, done, info


def choose_action(current_v, depth=4, beam_width=200, c_extra=True, verbose=1):
    # Each beam item: (score, first_action, state, done)
    beam = [(0.0, None, np.array(current_v, dtype=np.int64), False)]

    for d in range(depth):
        candidates = []

        for score_so_far, first_action, state, done in beam:
            if done:
                candidates.append((score_so_far, first_action, state, done))
                continue

            acts_s = valid_real_actions(state, constrain_extra=c_extra)
            if verbose == 2: print(f"{d}, {score_so_far:5.1f}, {len(acts_s):6d}, {len(candidates):9d}")     # /WK/
            for action in acts_s:
                new_state, reward, new_done, info = simulate_from_state(state, action)

                if info.get("valid_move") is False:
                    continue

                if new_done:
                    # If terminal, use real reward if available, otherwise harshly punish early failure.
                    terminal_score = reward if reward != 0 else -1000
                    new_score = score_so_far + terminal_score
                else:
                    new_score = score_so_far + heuristic(new_state, info)

                candidates.append((
                    new_score,
                    action if first_action is None else first_action,
                    new_state,
                    new_done
                ))

        if verbose == 1: print(f"{d}, {score_so_far:7.1f}, {len(acts_s):6d}, {len(candidates):9d}")
        candidates.sort(key=lambda x: x[0], reverse=True)
        beam = candidates[:beam_width]

    return beam[0][1], beam[0]


def test_valid_real_acts(env):
    for c_extra in [False, True]:
        current_v = env.init_v.copy()
        xx = valid_real_actions(current_v, c_extra)
        print(len(xx), current_v, c_extra)
        current_v[9] = 20
        xx = valid_real_actions(current_v, c_extra)
        print(len(xx), current_v, c_extra)


def test_choose_action(env):
    current_v = env.init_v.copy()
    a, b = choose_action(current_v, depth=15, beam_width=20, c_extra=True)
    print(a)
    print(b)


def run_epi_with_choose(env):
    start = time.perf_counter()
    obs, _ = env.reset()
    done = False
    i = 1
    dep, b_w = 4, 25
    print(f"depth = {dep}, beam_width = {b_w}")
    print(f" d,  score, len(acts), len(candi)")
    print(f" r [ S Pr  A LQ PG ex] [ S Pr  A LQ PG  U Pop P  R AP]")
    np.set_printoptions(formatter={'int': lambda x: f"{x:2d}"})
    while not done:
        a, b = choose_action(obs + env.Vmin, depth=dep, beam_width=b_w, c_extra=True)
        obs, reward, done, truncated, info = env.step(real_to_env_action(a))
        print(f"{i:2d} {a} {obs}")
        i += 1
    print(f"Finished with info.balance = {info['balance']}")
    print(f"elapsed time: {time.perf_counter() - start} sec")


if __name__ == "__main__":
    env = OekoEnv()
    # test_valid_real_acts(env)
    # test_choose_action(env)
    run_epi_with_choose(env)
    dummy =0