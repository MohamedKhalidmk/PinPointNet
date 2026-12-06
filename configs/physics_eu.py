"""Physics: EU 547/2012 Annex III efficiency at MEI 0.40 (published C) x the regulation's PL/BEP/OL ratios joined by a quadratic."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_eu", "FAMILY": "physics", "KIND": "physics", "SHAPE": "eu", "LEVEL": "mei04", "MEI": 0.40})
