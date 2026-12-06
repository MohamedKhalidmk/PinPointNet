"""Physics: EU 547/2012 Annex III efficiency at MEI 0.40 x the mean normalised training shape (Narvaez-style)."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_eu_shape", "FAMILY": "physics", "KIND": "physics", "SHAPE": "mean", "LEVEL": "mei04", "MEI": 0.40})
