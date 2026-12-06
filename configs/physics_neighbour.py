"""Physics: nearest training pump by EU specific speed, flow and speed, carried over unchanged in Q/Q_rated (affinity similarity)."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_neighbour", "FAMILY": "physics", "KIND": "physics", "SHAPE": "neighbour", "LEVEL": "mei04", "MEI": 0.40})
