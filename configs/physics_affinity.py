"""Physics: nearest training pump by specific speed and size, carried over by the affinity laws (curve in Q/Q_rated) with the Moody size step-up."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_affinity", "FAMILY": "physics", "KIND": "physics", "SHAPE": "neighbour"})
