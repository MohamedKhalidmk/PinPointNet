"""Physics: Guelich, Centrifugal Pumps, 4th ed. (2020), Table 3.9, Eqs. (T3.9.1) single-entry and (T3.9.4) double-entry,
n_q from Eq. (T3.4.15); times the mean normalised training shape. Page of Table 3.9 still to fill in from print/PDF."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_gulich", "FAMILY": "physics", "KIND": "physics", "SHAPE": "mean", "LEVEL": "gulich", "MEI": 0.40})
