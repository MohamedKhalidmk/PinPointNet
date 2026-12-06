"""Ridge, quadratic log inputs, alpha = 100."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "ridge_a100", "FAMILY": "ridge", "KIND": "ridge", "ALPHA": 100, "DEGREE": 2})
