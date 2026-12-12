import time
import numpy as np

from oekolopoly.oekolopoly.envs.oeko_env import OekoEnv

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
        """
        Add to index ``idx`` of action vector ``a`` the amount ``delta`` if possible.
        If possible, reduce remaining action points ``rem`` appropriately.
        """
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
        """
        Decrease sector Production by ``amount``, if possible
        """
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


def run_epi_with_choose(env):
    start = time.perf_counter()
    obs, _ = env.reset()
    done = False
    i = 1
    np.set_printoptions(formatter={'int': lambda x: f"{x:2d}"})
    print(f" r [ S Pr  A LQ PG ex] [ S Pr  A LQ PG  U Pop P  R AP]")
    print(f" 0 [                 ] {env.V}")
    while not done:
        a = choose_action(env.V)   # (obs + env.Vmin)
        obs, reward, done, truncated, info = env.step(a)
        print(f"{i:2d} {a + env.Amin} {env.V}")
        i += 1
    print(f"Finished with balance = {info['balance']} and done_reason = {info['done_reason']}")
    print(f"elapsed time: {time.perf_counter() - start:7.5f} sec")
    np.set_printoptions()


if __name__ == "__main__":
    env = OekoEnv()
    # test_valid_real_acts(env)
    # test_choose_action(env)
    run_epi_with_choose(env)
    dummy =0