"""Physics: Guelich eta_BEP times the mean normalised training shape (Narvaez-style shape x eta_BEP)."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_shape", "FAMILY": "physics", "KIND": "physics", "SHAPE": "mean"})
