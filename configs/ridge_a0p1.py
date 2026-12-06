"""Ridge, quadratic log inputs, alpha = 0.1."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "ridge_a0p1", "FAMILY": "ridge", "KIND": "ridge", "ALPHA": 0.1, "DEGREE": 2})
