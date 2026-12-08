"""Experiment 04: peak-level tests (notebook 02 follow-up). Every setup runs on 5 validation groups x 3 seeds.

Data and split exactly as in notebooks/05_story.ipynb, chapter 3:
  T = data.task_table(CFG); test designs from data.test_designs (never trained on); the remaining designs (dev) are
  split into CFG["N_FOLDS"] = 5 groups by data.folds(dev.design_group, 5, CFG["SPLIT_SEED"]). Group g: train on the
  other four groups ("learn pumps"), validate on group g, and predict the test designs with the same model.
Student inputs (nameplate): ln Q_rated, ln H_rated, ln n, ln P_motor, H_shutoff / H_rated.
  With plate=True also: hydraulic pump efficiency eta_p and MEI from the rating-plate information
  (src/extract/read_plate_info.py: values, plus missing / lower-bound flags). Gaps filled with the learn-pump mean.
Networks: sklearn MLPRegressor, Adam, lr 0.001, trained one epoch at a time (partial_fit), target (eta - 70) / 10,
  as in the notebook. The reported epoch is the one with the lowest validation error (the notebook's practice; this
  makes validation slightly optimistic); test error is read at that same epoch.
Linear models: PolynomialFeatures(degree) -> StandardScaler -> Ridge(alpha), alpha 1e-6 standing for plain least
  squares (notebook cell "peak model" convention); curves clipped to 0-100 %.
Peak = the highest efficiency on the grid of each curve. Error split (notebook): peak level = |peak_real - peak_pred|,
  shape = error after aligning both curves on their own peaks.
Rule (fixed before run-01, applied unchanged; compared with the plain student network, nameplate only): at least
  10 % and 0.3 points lower mean validation error, Wilcoxon signed-rank p < 0.01 over validation designs (errors
  averaged over seeds), and better in at least 9 of 10 seeds. With 5 groups x 3 seeds the last condition is read
  as the same share: better in at least 90 % of the 15 runs (14 of 15).
"""
import copy
import os
import pickle
import sys
import warnings

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src/eval"), os.path.join(ROOT, "src/models/baselines")]
import data  # noqa: E402
from configs.base_config import BASE  # noqa: E402

warnings.filterwarnings("ignore")
CFG = dict(BASE)
G = np.array(CFG["GRID"])
SEEDS = [0, 1, 2]
DEGREES, RIDGES = [1, 2, 3], [1e-6, 0.1, 1, 10]
LIN_GRID = [(d, r) for d in DEGREES for r in RIDGES]
OUT = os.path.join(CFG["RESULTS_ROOT"], "04_peak_level")
REF_GROUP1 = 2.99           # plain student network, group 1, notebook 02


# ----------------------------------------------------------------------------- data
def load():
    T = data.task_table(CFG)
    P = pd.read_csv(os.path.join(ROOT, "data/interim/plate_info.csv"), dtype={"series": str, "title": str, "curve_label": str})
    P["rpm"] = P.rpm.astype(float)
    T = T.assign(rpm=T.rpm.astype(float)).merge(P[["series", "title", "curve_label", "rpm", "eta_plate_pct", "mei", "mei_censored"]],
                                               on=["series", "title", "curve_label", "rpm"], how="left")
    test_ids = data.test_designs(T, CFG)
    dev = T[~T.design_group.isin(test_ids)].reset_index(drop=True)
    te = T[T.design_group.isin(test_ids)].reset_index(drop=True)
    folds = data.folds(dev.design_group.to_numpy(), CFG["N_FOLDS"], CFG["SPLIT_SEED"])
    return T, dev, te, folds


def Y(t):
    return t[[f"eta_{g:.2f}" for g in G]].to_numpy(float)


def head(t):
    return t[[f"h_{g:.2f}" for g in G]].to_numpy(float)


def peak(t):
    return np.nanmax(Y(t), 1)


def X_raw(t, plate=False, phys=False):
    cols = [np.log(t.Q_rated), np.log(t.H_rated), np.log(t.rpm), np.log(t.P_motor), t.H_shutoff / t.H_rated]
    if plate:
        e, m = t.eta_plate_pct.to_numpy(float), t.mei.to_numpy(float)
        cols += [e, np.isnan(e).astype(float), m, np.isnan(m).astype(float), np.nan_to_num(t.mei_censored.to_numpy(float))]
    if phys:
        cols += list(physics_features(t).T)
    return np.column_stack(cols).astype(float)


def physics_features(t):
    """Exploratory inputs, all from nameplate values (cited in src/models/baselines/physics.py):
    Guelich (2020) Table 3.9 Eqs. T3.9.1 / T3.9.4 best-efficiency estimate and ln n_q (Table 3.4 Eq. T3.4.15);
    EU 547/2012 Annex III polynomial minus C at MEI 0.40 (Annex III table, type and nominal speed)."""
    import physics as ph
    Q, H, n = t.Q_rated.to_numpy(float), t.H_rated.to_numpy(float), t.rpm.to_numpy(float)
    de = t.family_series.isin(list(ph.DOUBLE_ENTRY)).to_numpy()
    nq = ph.gulich_nq(Q, H, n, np.where(de, 2.0, 1.0))
    g = np.clip(ph.gulich_eta(Q, nq, de), 5, 95)
    eu = ph.Physics("eu", G).eta_bep(t)
    return np.c_[g, np.log(nq), eu]


def fill(a, ref=None):
    ref = a if ref is None else ref
    mu = np.nanmean(ref, 0)
    mu = np.where(np.isnan(mu), 0.0, mu)
    return np.where(np.isnan(a), mu, a)


def scaled(xa, *others):
    from sklearn.preprocessing import StandardScaler
    fa = fill(xa)
    s = StandardScaler().fit(fa)
    return [s.transform(fa)] + [s.transform(fill(o, xa)) for o in others]


# ----------------------------------------------------------------------------- metrics
def avg_error(y, p):
    return float(np.nanmean(np.abs(np.asarray(y, float) - np.asarray(p, float))))


def level_shape(y, p):
    y = np.asarray(y, float)
    p = np.where(np.isnan(y), np.nan, np.asarray(p, float))
    pr, pp = np.nanmax(y, 1, keepdims=True), np.nanmax(p, 1, keepdims=True)
    return float(np.nanmean(np.abs(pr - pp))), float(np.nanmean(np.abs((y - pr) - (p - pp))))


def curve_scores(y, p):
    ok = ~np.isnan(y)
    e = np.abs(y - p)[ok]
    r2 = 1 - ((y - p)[ok] ** 2).sum() / ((y[ok] - y[ok].mean()) ** 2).sum()
    lv, sh = level_shape(y, p)
    return dict(mae=float(e.mean()), w15=float(100 * (e <= 1.5).mean()), w3=float(100 * (e <= 3).mean()),
                r2=float(r2), level=lv, shape=sh)


def per_design(t, y, p):
    e = np.nanmean(np.abs(y - p), 1)
    return pd.Series(e, index=t.design_group.to_numpy()).groupby(level=0).mean()


# ----------------------------------------------------------------------------- models
def lin(d, r):
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import PolynomialFeatures, StandardScaler
    return make_pipeline(PolynomialFeatures(d), StandardScaler(), Ridge(alpha=r))


def mlp(size, alpha, seed):
    from sklearn.neural_network import MLPRegressor
    return MLPRegressor(hidden_layer_sizes=size, alpha=alpha, learning_rate_init=0.001, random_state=seed)


def train_net(xa, ta, xb, xt, size, alpha, seed, epochs, err_a, err_b, inv, select=True):
    """partial_fit one epoch at a time; returns per-epoch (train, val) errors, the chosen epoch, and the val and
    test predictions at that epoch (lowest val error if select, else the last epoch)."""
    m = mlp(size, alpha, seed)
    log, best = [], (np.inf, 0, None, None)
    for e in range(epochs):
        m.partial_fit(xa, ta)
        pa, pb = inv(m.predict(xa)), inv(m.predict(xb))
        tr, va = err_a(pa), err_b(pb)
        log.append((tr, va))
        if not select or va < best[0]:
            best = (va, e + 1, pb, inv(m.predict(xt)))
    return np.array(log, dtype=np.float32), best[1], best[2], best[3]


def fixed_net(xa, ta, size, alpha, seed, epochs):
    m = mlp(size, alpha, seed)
    for _ in range(epochs):
        m.partial_fit(xa, ta)
    return m


# ----------------------------------------------------------------------------- one run = one group x one seed
def context(dev, te, folds, g, plate=False, phys=False):
    a, b = dev[folds != g].reset_index(drop=True), dev[folds == g].reset_index(drop=True)
    xa, xb, xt = scaled(X_raw(a, plate, phys), X_raw(b, plate, phys), X_raw(te, plate, phys))
    inner = np.asarray(folds)[np.asarray(folds) != g]
    return dict(a=a, b=b, t=te, xa=xa, xb=xb, xt=xt, inner=inner, ya=Y(a), yb=Y(b), yt=Y(te),
                pa=peak(a), pb=peak(b), pt=peak(te))


to_s = lambda y: (y - 70) / 10
from_s = lambda z: z * 10 + 70
col = lambda v: to_s(np.asarray(v, float))[:, None]


def oof(make_fit, x, y, inner):
    """Out-of-fold predictions for the learn pumps (the other four groups as inner folds)."""
    p = np.zeros((len(x),) + np.shape(y)[1:])
    for k in np.unique(inner):
        tr, ho = inner != k, inner == k
        p[ho] = make_fit(x[tr], y[tr])(x[ho])
    return p


def lin_fit(d, r, clip=None):
    def f(x, y):
        m = lin(d, r).fit(x, y)
        return (lambda z: np.clip(m.predict(z), *clip)) if clip else m.predict
    return f


def curve_result(c, pb, pt, log=None, epoch=None, extra=None):
    out = dict(val=curve_scores(c["yb"], pb), test=curve_scores(c["yt"], pt),
               design_val=per_design(c["b"], c["yb"], pb), log=log, epoch=epoch)
    out.update(extra or {})
    return out


def peak_result(c, pb, pt, oof_pred=None, log=None, epoch=None):
    return dict(peak_val=float(np.mean(np.abs(pb - c["pb"]))), peak_test=float(np.mean(np.abs(pt - c["pt"]))),
                peak_oof=float(np.mean(np.abs(oof_pred - c["pa"]))) if oof_pred is not None else np.nan,
                log=log, epoch=epoch)


# ---- task 2 ------------------------------------------------------------------
def net_student(c, seed, size=(16, 16), alpha=1.0, epochs=1000):
    log, ep, pb, pt = train_net(c["xa"], to_s(fill(c["ya"])), c["xb"], c["xt"], size, alpha, seed, epochs,
                                lambda p: avg_error(c["ya"], p), lambda p: avg_error(c["yb"], p), from_s)
    return curve_result(c, pb, pt, log, ep)


def lin_peak(c, d=2, r=1e-6):
    f = lin_fit(d, r)
    m = f(c["xa"], c["pa"])
    return peak_result(c, m(c["xb"]), m(c["xt"]), oof(f, c["xa"], c["pa"], c["inner"]))


def net_peak(c, seed, size=(64, 64), alpha=1.0, epochs=1000, inner_epochs=700):
    """Peak network (notebook: 64x64, alpha 1, best val epoch 705 on group 1). Out-of-fold predictions for the
    learn pumps use a fixed 700 epochs (no validation data involved)."""
    log, ep, pb, pt = train_net(c["xa"], to_s(c["pa"]), c["xb"], c["xt"], size, alpha, seed, epochs,
                                lambda p: float(np.mean(np.abs(p - c["pa"]))), lambda p: float(np.mean(np.abs(p - c["pb"]))),
                                from_s)
    o = oof(lambda x, y: (lambda m: (lambda z: from_s(m.predict(z))))(fixed_net(x, to_s(y), size, alpha, seed, inner_epochs)),
            c["xa"], c["pa"], c["inner"])
    return peak_result(c, pb.ravel(), pt.ravel(), o, log, ep), o, pb.ravel(), pt.ravel()


def peak_inputs(c, peak_kind, seed=0, lin_cfg=(2, 1e-6)):
    """Predicted peak for learn (out of fold), val and test pumps."""
    if peak_kind == "linear":
        f = lin_fit(*lin_cfg)
        m = f(c["xa"], c["pa"])
        return oof(f, c["xa"], c["pa"], c["inner"]), m(c["xb"]), m(c["xt"])
    _, o, pb, pt = net_peak(c, seed)
    return o, pb, pt


def chain_net_curve(c, seed, pk, train_on="predicted", epochs=1000):
    """Curve network (16x16, alpha 1) on nameplate + peak. train_on: 'real' (A) or 'predicted' out of fold (B)."""
    o, pb, pt = pk
    pa = c["pa"] if train_on == "real" else o
    xa, xb, xt = np.c_[c["xa"], col(pa)], np.c_[c["xb"], col(pb)], np.c_[c["xt"], col(pt)]
    log, ep, qb, qt = train_net(xa, to_s(fill(c["ya"])), xb, xt, (16, 16), 1.0, seed, epochs,
                                lambda p: avg_error(c["ya"], p), lambda p: avg_error(c["yb"], p), from_s)
    return curve_result(c, qb, qt, log, ep)


def chain_lin_curve(c, pk, d, r, train_on="predicted"):
    o, pb, pt = pk
    pa = c["pa"] if train_on == "real" else o
    m = lin(d, r).fit(np.c_[c["xa"], pa], fill(c["ya"]))
    q = lambda x, p: np.clip(m.predict(np.c_[x, p]), 0, 100)
    return curve_result(c, q(c["xb"], pb), q(c["xt"], pt))


def net_teacher_peak(c, seed, epochs=1000, imitate=0.5):
    """Teacher sees nameplate + real peak (also at val and test: a reference, not a student). Distilled student:
    nameplate only, target = imitate * teacher prediction (best-epoch teacher, on the learn pumps) + (1 - imitate) * label."""
    xa, xb, xt = np.c_[c["xa"], col(c["pa"])], np.c_[c["xb"], col(c["pb"])], np.c_[c["xt"], col(c["pt"])]
    m = mlp((16, 16), 1.0, seed)
    log, best = [], (np.inf, 0, None, None, None)
    for e in range(epochs):
        m.partial_fit(xa, to_s(fill(c["ya"])))
        pb = from_s(m.predict(xb))
        log.append((avg_error(c["ya"], from_s(m.predict(xa))), avg_error(c["yb"], pb)))
        if log[-1][1] < best[0]:
            best = (log[-1][1], e + 1, pb, from_s(m.predict(xt)), m.predict(xa))
    teacher = curve_result(c, best[2], best[3], np.array(log, dtype=np.float32), best[1])
    soft = imitate * best[4] + (1 - imitate) * to_s(fill(c["ya"]))
    log2, ep2, sb, st = train_net(c["xa"], soft, c["xb"], c["xt"], (16, 16), 1.0, seed, epochs,
                                  lambda p: avg_error(c["ya"], p), lambda p: avg_error(c["yb"], p), from_s)
    return teacher, curve_result(c, sb, st, log2, ep2)


# ---- task 3: linear in place of networks -------------------------------------
def lin_student(c, d, r, extra_a=None, extra_b=None, extra_t=None, target=None):
    xa = c["xa"] if extra_a is None else np.c_[c["xa"], extra_a]
    xb = c["xb"] if extra_b is None else np.c_[c["xb"], extra_b]
    xt = c["xt"] if extra_t is None else np.c_[c["xt"], extra_t]
    m = lin(d, r).fit(xa, fill(c["ya"]) if target is None else target)
    return curve_result(c, np.clip(m.predict(xb), 0, 100), np.clip(m.predict(xt), 0, 100)), m, xa


def lin_chained(c, d, r):
    """Head and power curves from the nameplate (linear, out of fold for the learn pumps), then efficiency from
    nameplate + predicted head + predicted power (linear). Also the physics step alone: eta = 100 x h / p."""
    ha, pa_ = head(c["a"]), G * head(c["a"]) / (c["ya"] / 100)
    feats = []
    for target in (ha, pa_):
        f = lin_fit(d, r)
        m = f(c["xa"], fill(target))
        feats.append((oof(f, c["xa"], fill(target), c["inner"]), m(c["xb"]), m(c["xt"])))
    (ho, hb, ht), (po, pb, pt) = feats
    eq = lambda h, p: np.clip(100 * G * h / p, 0, 100)
    res, _, _ = lin_student(c, d, r, np.c_[ho, po], np.c_[hb, pb], np.c_[ht, pt])
    res["physics_only"] = dict(val=curve_scores(c["yb"], eq(hb, pb)), test=curve_scores(c["yt"], eq(ht, pt)))
    return res


def teacher_inputs(t):
    d = np.log(t.D_mm.to_numpy(float))
    return np.c_[head(t), d, np.isnan(d).astype(float)]


def lin_teacher_diameter(c, d, r, imitate=0.5):
    """Teacher: nameplate + head curve (15) + ln D + D missing (notebook cell 'teacher, squared linear');
    distilled student: nameplate only, target imitate * teacher (learn pumps) + (1 - imitate) * label."""
    ta, tb, tt = scaled(teacher_inputs(c["a"]), teacher_inputs(c["b"]), teacher_inputs(c["t"]))
    teacher, m, xa = lin_student(c, d, r, ta, tb, tt)
    soft = imitate * m.predict(xa) + (1 - imitate) * fill(c["ya"])
    student, _, _ = lin_student(c, d, r, target=soft)
    return teacher, student


def lin_teacher_peak(c, d, r, imitate=0.5):
    teacher, m, xa = lin_student(c, d, r, col(c["pa"]), col(c["pb"]), col(c["pt"]))
    soft = imitate * m.predict(xa) + (1 - imitate) * fill(c["ya"])
    student, _, _ = lin_student(c, d, r, target=soft)
    return teacher, student


# ---- task 4: exploratory peak models -----------------------------------------
def gp_peak(c, phys=False):
    """Gaussian-process regression of the peak: anisotropic RBF (one length scale per input) + white noise,
    hyper-parameters by marginal likelihood (Rasmussen and Williams 2006, ch. 2 and 5; scikit-learn
    GaussianProcessRegressor)."""
    from sklearn.gaussian_process import GaussianProcessRegressor
    from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
    k = ConstantKernel(1.0) * RBF(length_scale=np.ones(c["xa"].shape[1]), length_scale_bounds=(1e-2, 1e3)) + WhiteKernel(0.1)
    mk = lambda: GaussianProcessRegressor(k, normalize_y=True, n_restarts_optimizer=2, random_state=0)
    def f(x, y):
        m = mk().fit(x, y)
        return m.predict
    m = f(c["xa"], c["pa"])
    o, pb, pt = oof(f, c["xa"], c["pa"], c["inner"]), m(c["xb"]), m(c["xt"])
    return peak_result(c, pb, pt, o), (o, pb, pt)


def residual_peak(c, base_idx, d, r):
    """Peak = physics estimate + linear correction learned on (peak - physics) (residual on a physics prior).
    base_idx: column of physics_features() used as the prior (raw, unscaled)."""
    ba, bb, bt = (physics_features(t)[:, base_idx] for t in (c["a"], c["b"], c["t"]))
    f = lin_fit(d, r)
    m = f(c["xa"], c["pa"] - ba)
    o = oof(f, c["xa"], c["pa"] - ba, c["inner"]) + ba
    return peak_result(c, m(c["xb"]) + bb, m(c["xt"]) + bt, o), (o, m(c["xb"]) + bb, m(c["xt"]) + bt)


# ----------------------------------------------------------------------------- summary over runs
def summarize(runs, ref=None):
    """runs: list of dicts with group, seed and a curve_result. ref: the same for the reference setup."""
    v = pd.DataFrame([dict(group=r["group"], seed=r["seed"], **{f"val_{k}": x for k, x in r["val"].items()},
                           **{f"test_{k}": x for k, x in r["test"].items()}) for r in runs])
    s = v.drop(columns=["group", "seed"]).mean()
    out = dict(val=s.val_mae, test=s.test_mae, w15=s.test_w15, w3=s.test_w3, r2=s.test_r2,
               val_level=s.val_level, val_shape=s.val_shape, test_level=s.test_level, test_shape=s.test_shape,
               val_group1=v[v.group == 1].val_mae.mean())
    if ref is not None:
        from scipy.stats import wilcoxon
        rv = pd.DataFrame([dict(group=r["group"], seed=r["seed"], ref=r["val"]["mae"]) for r in ref])
        m = v.merge(rv, on=["group", "seed"])
        da = pd.concat([r["design_val"] for r in runs], axis=1).mean(1)
        db = pd.concat([r["design_val"] for r in ref], axis=1).mean(1)
        x = pd.concat([da, db], axis=1).dropna()
        gain = m.ref.mean() - m.val_mae.mean()
        out.update(gain=gain, gain_pct=100 * gain / m.ref.mean(), runs_better=int((m.val_mae < m.ref).sum()), n_runs=len(m),
                   p=float(wilcoxon(x[0], x[1]).pvalue) if (x[0] != x[1]).any() else 1.0)
        out["passes_rule"] = bool(out["gain_pct"] >= 10 and gain >= 0.3 and out["p"] < 0.01 and out["runs_better"] >= int(np.ceil(0.9 * len(m))))
    return out


def save(name, obj):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"{name}.pkl"), "wb") as f:
        pickle.dump(obj, f)


def load_result(name):
    with open(os.path.join(OUT, f"{name}.pkl"), "rb") as f:
        return pickle.load(f)
