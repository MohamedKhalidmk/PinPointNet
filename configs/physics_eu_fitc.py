"""Physics: EU 547/2012 Annex III polynomial with C fitted on the training curves (one per pump type) x the mean training shape."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_eu_fitc", "FAMILY": "physics", "KIND": "physics", "SHAPE": "mean", "LEVEL": "fitc", "MEI": 0.40})
