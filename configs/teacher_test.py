"""Experiment 02 run-02: teacher test settings (the notebook shows every one of these in its config cell)."""
import copy

from configs.base_config import BASE

CONFIG = copy.deepcopy(BASE)
CONFIG.update({
    "RUN": "run-02",
    "DATASETS": ["all", "no_exc"],
    "MODELS": ["ridge", "forest", "mlp"],
    "SEEDS": list(range(10)),            # split seeds: each gives a different stratified test set
    "STUDENT_FEATURES": ["lnQ", "lnH", "lnn", "lnP", "shutoff_ratio"],
    "HEAD_CURVE_FULL": [f"h_{0.40 + 0.05 * i:.2f}" for i in range(15)],          # main teacher input
    "HEAD_CURVE_COMPACT": ["hc_c0", "hc_c1", "hc_c2", "hc_slope_rated", "hc_curv_rated"],   # extra comparison
    "FEATURE_SETS": ["S", "TH", "TD", "THD", "TH5", "THD5"],
    "MAIN_TEACHER": "THD",
    "GRIDS": {"ridge": [{"alpha": a} for a in (0.1, 1.0, 10.0, 100.0)],
              "forest": [{"min_samples_leaf": m} for m in (1, 3, 5, 10)],
              "mlp": [{"alpha": a} for a in (1e-4, 1e-3, 1e-2, 1e-1)]},
    "RULE": {"min_gain_pct": 10.0, "min_gain_pts": 0.3, "max_p": 0.01, "min_seeds_better": 9},
})
