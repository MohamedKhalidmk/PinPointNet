"""Ridge, quadratic log inputs, alpha = 1."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "ridge_a1", "FAMILY": "ridge", "KIND": "ridge", "ALPHA": 1, "DEGREE": 2})
