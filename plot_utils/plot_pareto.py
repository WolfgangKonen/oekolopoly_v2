"""
    Plot diagram of optimal balance as function of rounds.

    In some ways, the diagram resembles a Pareto front, since the achievable optimal balance decreases
    as the number of rounds increases.
    Optionally, plot also thin lines for reduced Politics values.

    Language support for both "en" and "de".
"""
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from oekolopoly.oekolopoly.envs.oeko_env import OekoEnv
from translator import dict_translate

o_env = OekoEnv()

opt_p = 37          # optimal value for Politics
opt_d = 5           # optimal value for D (if QL=29)
opt_bal_numer = 10*(opt_p + 3*opt_d)


def inner_plot(ax, language, redu_max=8, axfont=10, tickfont=10):
    """
    Helper function for PNG plotter (or perhaps later PDF plotter).

    The font size defaults are the appropriate ones for the PNG plotter.

    :param ax:      the ``Axes`` object
    :param language: either ``"de"`` or ``"en"``, controls the language of the axis labels
    :param redu_max: reduce Politics``P`` from ``P=39`` (thick line) to ``P=39-redu_max`` (thin lines) in steps of 4
    :param axfont:  fontsize for axis labels
    :param tickfont: fontsize for tick labels
    """
    dtl = dict_translate(language)
    pl = sns.color_palette("colorblind")
    xv = [round(k)-0.5 for k in np.arange(10.25, 31.25, 0.5)]    # [10, 11, 11, 12, ... , 29, 30] - 0.5
    rv = [round(k) for k in np.arange(9.75, 30.75, 0.5)]         # [10, 10, 11, 11, ... , 30, 30]

    for i in range(0, redu_max + 1, 4):           # plot 3 lines for Politics = 37, 33, 29
        o = -10*i        # each decrease in Politics count costs 10 in numerator
        yv = [(opt_bal_numer + o) / (r + 3) for r in rv]
        np.set_printoptions(precision=1)
        np.set_printoptions(precision=12)
        lab = f"Polit = {37-i}"
        line1 = ax.plot(xv, yv,
                        label=lab,
                        c=pl[i//4 % 10],                # % 10, because pl has only 10 entries
                        lw=2 if i == 0 else 0.5)        # thicker line for i==0
        if i == 0:
            # print(np.array(yv[0::2]))
            vv = [10, 15, 20, 25, 30]
            for x in vv:                            # plot thin vertical lines to guide the eye
                linev = ax.plot([x, x], [0, (opt_bal_numer + o) / (x + 3)],
                                c=pl[i],
                                lw=0.5)

    # Axis cosmetics
    ax.legend(handlelength=4)
    ax.set_title(dtl["Optimal balance"], fontsize=axfont*1.2)
    ax.set_xlabel(dtl["RoundNo"], fontsize=axfont)
    ax.set_ylabel(dtl["Balanc"], fontsize=axfont)
    ax.tick_params(axis='x', labelsize=tickfont)
    ax.tick_params(axis='y', labelsize=tickfont)


def plot_pareto_png(language="en", redu_max=8):
    """
    Plot a diagram of rounds vs. optimal balance and save it to PNG.

    The save location is ``plots/png/<language>/pareto_diag.png``.

    Details: In some ways, the diagram resembles a Pareto front, since the achievable optimal balance decreases
    as the number of rounds increases.

    Optionally, if ``redu_max>0``, plot also thin lines with the balances of smaller-than-optimal values in Politics.

    :param language: either ``"de"`` or ``"en"``, controls the language of the axis labels and the save dir
    :param redu_max: reduce Politics ``P`` from ``P=39`` (thick line) to ``P=39-redu_max`` (thin lines) in steps of 4
    """
    fig, ax = plt.subplots(layout='constrained', figsize=(5, 5))
    # layout='constrained' is important to avoid that x- or y-axis labels are shifted due to the larger tickmark
    # labels out of the plot (!)

    inner_plot(ax, language, redu_max, axfont=14, tickfont=12)

    plot_png = f"../plots/png/{language}/pareto_diag.png"
    plt.savefig(plot_png)   # , bbox_inches="tight")
    plt.close()
    print(f"Plot saved to {plot_png}")


if __name__ == "__main__":
    for lang in ["de", "en"]:
        plot_pareto_png(lang, 8)
