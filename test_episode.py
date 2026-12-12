"""
    Test the Oekolopoly environment: Are the results of executing a certain action ``act`` on a certain
    state ``v`` as expected?
"""

import argparse
import numpy as np
import gymnasium as gym

import oekolopoly.oekolopoly        # this import is needed, otherwise gym.make will not succeed


def semantic_to_gym_action(a):
    """
    Semantic Action:
        [dS, dPr, dA, dLQ, dPG, extra]

    Gym-Action:
        action - Amin, where Amin = [0, -28, 0, 0, 0, -5].
    """
    return np.array([
        int(a[0]),
        int(a[1]) + 28,
        int(a[2]),
        int(a[3]),
        int(a[4]),
        int(a[5]) + 5
    ], dtype=np.int64)


def parse_args():
    """
    Parse arguments for run_agent_episode.py
    :return: parsed arguments
    """
    parser = argparse.ArgumentParser(description='Run-agent parameters for Oekolopoly')
    parser.add_argument('--seed', type=int,
                        help='Seed for reproducible results')
    parser.add_argument('--observation', type=str, default="none",
                        help='Observation wrapper (box, simple or none)')
    parser.add_argument('--action', type=str, default="none",
                        help='Action wrapper (box, simple, unclippedbox or none)')
    parser.add_argument('--reward', type=str, default="none",
                        help='Reward wrapper (perround, aux or none)')
    parser.add_argument('--shaping', type=float, default=1.,
                        help='Parameter for reward shaping')
    parser.add_argument('--timesteps', type=int, default=int(8e5),
                        help='Number of training timesteps for each trial')
    parser.add_argument('--algo', type=str, default="ppo", choices=['ppo', 'sac', 'td3'],
                        help='DRL algorithm')
    parser.add_argument('--render_mode', type=str, default=None, choices=['human', None],
                        help='render mode for environment OekoEnv')
    parser.add_argument('--language', type=str, default="en", choices=["en", "de"],
                        help='language for environment OekoEnv')


    args = parser.parse_args()

    return args


class TestEpisode:
    def __init__(self, case=1, ae=5):
        """
        Initialize the Oekolopoly environment with a certain state ``v``, perform a step with a certain action and
        observe the resulting new ``v``. Is it as expected by the Oekolopoly game rules (see assert statements)?

        :param case: case selector (1,2,3)
        :param ae: action points for Education in case 3
        """
        args = parse_args()  # the arguments are needed to load the right agent

        # Prepare environment
        env = gym.make("Oekolopoly-v2", language=args.language, render_mode=args.render_mode)

        # Run episode
        #                       0   1   2   3   4   5   6    7   8   9
        #                       S  Pr  Ed  QL  PG  En  Pop  Pol  r  AP
        if case == 1:
            init_v = np.array([ 8, 21, 29, 26,  9, 18, 21,  14,  9, 21])    # v from round 9 of AI-move-episode
        elif case == 2:
            init_v = np.array([16, 19, 29, 25, 16, 13, 40,   9,  8, 27])    # v from round 8 of optimal human episode
        elif case == 3:
            init_v = np.array([ 1, 12, 14, 10, 20, 13, 21,   0,  0,  8])    # usual init_v with higher Ed=14
        else:
            raise RuntimeError(f"Unallowed case = {case}")
        options = {"v": init_v}
        s, _ = env.reset(options=options)
        m_return = 0
        if args.language == "de":
            print("[ S Pr  A LQ  V  U Po  P  r AP] [ S Pr  A LQ  V ex]")
            print("[------- Observationen -------] [--- Aktionen ----]")
        else:  # i.e. if args.language == "en"
            print("[ R Pr  E QL RR ED Po  P  r AP] [ R Pr  E QL RR ex]")
            print("[-------- observations -------] [---- actions ----]")

        #                 [ S  Pr  E QL PG ex]
        if case == 1:
            action = np.array([ 0, -3, 0, 0, 9,-5])             # action from round 10 of AI-move-episode
        elif case == 2:
            action = np.array([ 0, -5, 0, 0, 5,-5])             # action from round  9 of optimal human episode
        elif case == 3:
            # if ae==5: action leading to Ed=20 --> extra points -3 have NO effect on RR
            # if ae==6: action leading to Ed=21 --> extra points -3 have decreasing effect on RR
            action = np.array([ 0,  0,ae, 0, 0,-3])

        print(s + env.unwrapped.Vmin , action)               # s + Vmin = v

        s, r, terminated, truncated, info = env.step(semantic_to_gym_action( action))
        m_return += r
        print(f"info={info}")

        v_out = s + env.unwrapped.Vmin
        if case == 1:
            assert np.all(v_out == np.array([ 8, 19, 29, 26, 13, 19, 19,  18, 10, 22]))
            #                               v from round 10 of AI-move-episode
        elif case == 2:
            assert np.all(v_out == np.array([16, 15, 29, 24, 16, 12, 43,  14,  9, 35]))
            #                               v from round  9 of optimal human episode
        elif case == 3:
            if ae == 5:
                assert np.all(v_out == np.array([ 1, 13, 20, 11, 25, 14, 25,  1,  1, 12]))
            elif ae == 6:
                assert np.all(v_out == np.array([ 1, 13, 21, 11, 19, 14, 23,  1,  1, 11]))
            else:
                raise RuntimeError(f"Unallowed ae = {ae}")
        print(v_out)


if __name__ == "__main__":
    # TestEpisode(case=1)
    TestEpisode(case=2)
    TestEpisode(case=3, ae=5)
    TestEpisode(case=3, ae=6)
