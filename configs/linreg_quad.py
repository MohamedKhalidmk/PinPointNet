"""Linear regression on quadratic terms of the log nameplate inputs."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "linreg_quad", "FAMILY": "linear", "KIND": "ridge", "ALPHA": 0.0, "DEGREE": 2})
