"""
    Parse arguments as in train.py, load the appropriate agent from file
    and run one episode with this agent
"""

import argparse
from pathlib import Path
import numpy as np
import gymnasium as gym
from stable_baselines3 import PPO, SAC, TD3
from stable_baselines3.common.monitor import Monitor

import oekolopoly.oekolopoly        # this import is needed, otherwise gym.make will not succeed
from oekolopoly.wrappers import (OekoSimpleObservationWrapper, OekoBoxObservationWrapper, OekoSimpleActionWrapper,
                                 OekoBoxActionWrapper, OekoPerRoundRewardWrapper, OekoAuxRewardWrapper,
                                 OekoBoxUnclippedActionWrapper)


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


def wrap_env(env, args, savedir, monitor=False):

    # Wrap observations
    if args.observation == "simple":
        env = OekoSimpleObservationWrapper(env)
    elif args.observation == "box":
        env = OekoBoxObservationWrapper(env)
    elif args.observation == "none":
        pass
    else:
        raise ValueError("No valid string for observation wrapper passed")

    # Wrap actions
    if args.action == "simple":
        env = OekoSimpleActionWrapper(env)
    elif args.action == "box":
        env = OekoBoxActionWrapper(env)
    elif args.action == "unclippedbox":
        env = OekoBoxUnclippedActionWrapper(env)
    elif args.action == "none":
        pass
    else:
        raise ValueError("No valid string for action wrapper passed")

    # Wrap rewards
    if args.reward == "perround":
        env = OekoPerRoundRewardWrapper(env, per_round_reward=args.shaping)
    elif args.reward == "aux":
        env = OekoAuxRewardWrapper(env, scaling=args.shaping)
    elif args.reward == "none":
        pass
    else:
        raise ValueError("No valid string for reward wrapper passed")

    if monitor:
        env = Monitor(env, savedir, info_keywords=("balance (always)",
                                                   "balance_numerator (always)",
                                                   "balance", "balance_numerator",
                                                   "round",
                                                   "done_reason",
                                                   "done_reason_detail",
                                                   "valid_move",
                                                   "invalid_move_info"))

    return env


def load_model(env, savedir, args):
    """
    load a trained Oekolopoly agent from file

    :param env:     environment, needed for observation_space and action_space
    :param savedir: directory of agent
    :param args:    needed for args.algo (type of SB3 model)
    :return:        the model (trained SB3 agent)
    """
    agent_file = f"{savedir}.zip"
    if Path(agent_file).is_file():
        if args.algo == "ppo":
            model = PPO.load(agent_file,
                             custom_objects={'observation_space': env.observation_space,
                                             'action_space': env.action_space})
        elif args.algo == "sac":
            model = SAC.load(agent_file,
                             custom_objects={'observation_space': env.observation_space,
                                             'action_space': env.action_space})
        elif args.algo == "td3":
            model = TD3.load(agent_file,
                             custom_objects={'observation_space': env.observation_space,
                                             'action_space': env.action_space})
        else:
            raise ValueError("Unavailable DRL algoritm")
    else:
        raise ValueError(f"Could not find agent file: {agent_file}")

    return model


def transf_act_box(env, act):
    """
    Transform the box action points in the same way as :meth:`.OekoBoxActionWrapper.action(self,act)` does

    :param env: environment of type ``OekoBoxActionWrapper``
    :param act: the box action points
    :return: the points properly transformed and clipped for the Oekolopoly wheels
    """
    act = np.clip(act, env.get_wrapper_attr('action_min'), env.get_wrapper_attr('action_max'), dtype=np.float32)
    assert env.action_space.contains(act), "Action not in action_space"

    if act[1] < 0:
        act[1] = -act[1]
        reduce_production = True
    else:
        reduce_production = False

    regions_act = act[0:5]
    special_act = round(act[5] * 5)
    regions_act = env.get_wrapper_attr('distribute1')(regions_act, env.unwrapped.V[env.unwrapped.POINTS])
    if reduce_production:
        regions_act[1] = -regions_act[1]

    for i in range(len(regions_act)):
        region_result = env.unwrapped.V[i] + regions_act[i]
        if   region_result < env.unwrapped.Vmin[i]: regions_act[i] = env.unwrapped.Vmin[i] - env.unwrapped.V[i]
        elif region_result > env.unwrapped.Vmax[i]: regions_act[i] = env.unwrapped.Vmax[i] - env.unwrapped.V[i]

    act = np.append(regions_act, special_act)

    return act


def transf_act_unclippedbox(env, act):
    """
    Transform the box action points in the same way as :meth:`.OekoBoxUnclippedActionWrapper.action(self,act)` does

    :param env: environment of type ``OekoBoxUnclippedActionWrapper``
    :param act: the box action points
    :return: the points properly transformed for the Oekolopoly wheels
    """
    act = np.clip(act, env.get_wrapper_attr('action_min'), env.get_wrapper_attr('action_max'), dtype=np.float32)
    assert env.action_space.contains(act), "Action not in action_space"

    if act[1] < 0:
        act[1] = -act[1]
        reduce_production = True
    else:
        reduce_production = False

    regions_act = act[0:5]
    special_act = round(act[5] * 5)
    regions_act = env.get_wrapper_attr('distribute1')(regions_act, env.unwrapped.V[env.unwrapped.POINTS])
    if reduce_production:
        regions_act[1] = -regions_act[1]

    act = np.append(regions_act, special_act)

    return act


def transf_act_simple(env, act):
    """
    Transform the simple action points in the same way as ``OekoSimpleActionWrapper.action(self,act)`` does

    :param env: environment of type ``OekoSimpleActionWrapper``
    :param act: the simple action points
    :return: the points properly transformed and clipped for the Oekolopoly wheels
    """
    action_index = act[0]
    extra_points = act[1]

    points = env.unwrapped.V[env.unwrapped.POINTS]
    act_string = env.ACTIONS[action_index]
    regions = [0, 0, 0, 0, 0]

    remaining = 0
    for i in range(5):
        region_points_float = points / 3 * int(act_string[i])
        region_points_int = np.floor(region_points_float)
        remaining += region_points_float - region_points_int
        regions[i] = region_points_int
    remaining = round(remaining)

    if remaining:
        for i in range(5):
            if int(act_string[i]) > 0:
                regions[i] += 1
                remaining -= 1
                if remaining == 0: break
    assert remaining == 0

    if int(act_string[5]) == 1:
        regions[1] = -regions[1]

    for i in range(5):
        region_result = env.unwrapped.V[i] + regions[i]
        if   region_result < env.unwrapped.Vmin[i]:  regions[i] = env.unwrapped.Vmin[i] - env.unwrapped.V[i]
        elif region_result > env.unwrapped.Vmax[i]:  regions[i] = env.unwrapped.Vmax[i] - env.unwrapped.V[i]

    act = np.int32(np.append(regions, extra_points))

    return act


class AgentEpisodeRunner:
    """
        Load a trained agent according to the command line arguments provided (see class :class:`.Trainer`) and run one
        episode with this agent (i.e. call ``env.step`` repeatedly with the action prescribed by the agent's
        ``model.predict``  until the episode terminates).
        Print the sector variables and the actions taken in each round.

        Upon termination, print out the cumulated return (sum of all rewards received in each step) and the
        dict ``info`` that was returned by the **terminating step** (see class :class:`.OekoEnv` for detailed docu of
        the key-value pairs in ``info``).

        This class is configured with these command-line arguments:

            - **render_mode** : "human": visualize (to the human observer) the episode in a simplified bar-chart GUI. If **render_mode** is not present, no GUI.
            - **language** : "en" or "de", language of the text in visualization GUI and console.
            - as well as the arguments **observation**, **action**, **reward**, **shaping**, **algo**, **seed** (see class :class:`.Trainer`) for selecting a stored agent.

        Example usage (via console)::

            python run_agent_episode.py --render_mode "human" --observation "box" --action "box" --reward "perround" --shaping 0.5 --algo "ppo" --seed 17

        This loads the agent from ``agents/obs_box_action_box_reward_perround_0.5_ppo_17/`` and plays with it
        one episode.

    """
    def __init__(self):
        args = parse_args()  # the arguments are needed to load the right agent

        agent_str = ("obs_" + args.observation + "_action_" + args.action + "_reward_" + args.reward + "_" +
                     str(args.shaping) + "_" + args.algo + "_" + str(args.seed))
        savedir = f"./trained_agents/{agent_str}"

        # Prepare environment
        env = gym.make("Oekolopoly-v2", language=args.language, render_mode=args.render_mode)
        env = wrap_env(env, args, savedir + "/train", monitor=False)

        # Load model
        model = load_model(env, savedir, args)

        # Run episode
        s, _ = env.reset()
        m_return = 0
        done = False
        if args.language == "de":
            print("[ S Pr  A LQ  V  U Po  P  r AP] [ S Pr  A LQ  V ex]")
            print("[------- Observationen -------] [--- Aktionen ----]")
        else:  # i.e. if args.language == "en"
            print("[ R Pr  E QL RR ED Po  P  r AP] [ R Pr  E QL RR ex]")
            print("[-------- observations -------] [---- actions ----]")
        while not done:
            action, _ = model.predict(s, deterministic=True)

            # this is just to get more detailed output on the console; it has no influence on the episode:
            if args.action == "box":
                points = transf_act_box(env, action)  # the points as they are distributed to the wheels
                print(s, points)
            elif args.action == "unclippedbox":
                points = transf_act_unclippedbox(env, action)
                print(s, points)
            elif args.action == "simple":
                points = transf_act_simple(env, action)  # the points as they are distributed to the wheels
                print(s, points, action)
            else:
                print(s, action)

            s, r, terminated, truncated, info = env.step(action)
            m_return += r
            done = terminated or truncated

        print(s)
        print(f"Episode finished with return={m_return},\n info={info}")


if __name__ == "__main__":
    AgentEpisodeRunner()
