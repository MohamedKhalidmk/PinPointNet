"""Ridge, quadratic log inputs, alpha = 10."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "ridge_a10", "FAMILY": "ridge", "KIND": "ridge", "ALPHA": 10, "DEGREE": 2})
