--------------
Plot Utilities
--------------

This chapter describes the plot utilites in ``oekolopoly_v2``.

Aux Diagram
----------------

.. image:: ../../assets/aux_diag_en.png
   :height: 350px
   :width: 350px
   :align: center

.. autofunction:: plot_utils.plot_aux_diag.plot_aux_diag_png

Sector Diagrams
----------------

.. image:: ../../plots/png/en/sect_diag_9.png
   :height: 350px
   :width: 350px
   :align: center

.. autoclass:: plot_utils.plot_sector_diag.SectorPlotter
   :members: __init__, plot_1_sector_diag_png, plot_4_sector_diag_pdf


Training Curves
----------------

.. image:: ../../plots/train_eval_balance.png
   :height: 341px
   :width: 791px
   :align: center

.. autofunction:: plot_utils.plot_feature.plot_feature_curves

.. _agent-code-label:

.. autofunction:: plot_utils.plot_feature.agent_code


Pie Charts
----------------

.. image:: ../../assets/obs_box_action_box_reward_perround_0.5_sac_17.png
   :height: 376px
   :width: 442px
   :align: center

.. autofunction:: plot_utils.plot_piecharts.plot_all_piecharts


Pareto Diagram
----------------

.. image:: ../../plots/png/en/pareto_diag.png
   :height: 350px
   :width: 350px
   :align: center

.. autofunction:: plot_utils.plot_pareto.plot_pareto_png


