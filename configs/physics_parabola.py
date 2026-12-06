"""Physics: eta_BEP from the Guelich specific-speed and size correlation, times the textbook parabola 2x - x^2."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({"MODEL": "physics_parabola", "FAMILY": "physics", "KIND": "physics", "SHAPE": "parabola"})
