"""Physics-law baselines: no learned weights, only engineering correlations and (for two of them) the training set
as a lookup.

Best-efficiency level, Guelich correlation for radial pumps (J.F. Guelich, Centrifugal Pumps, 3rd ed. 2014,
Eq. 3.28; coefficients quoted from memory, to be checked against the book):
    eta_opt = 1 - 0.095 (Qref/Q)^m - 0.3 [0.35 - log10(nq/23)]^2 (Qref/Q)^0.05
    m = 0.1 a (Qref/Q)^0.15 (45/nq)^0.06,  Qref = 1 m3/s,  a = 1 (Q <= 1 m3/s) else 0.5
    nq = n sqrt(Q/fq) / H^0.75 (rpm, m3/s, m), fq = 2 for double-suction impellers.
The rated point is taken as the best-efficiency point (the nameplate gives nothing closer).

Shapes over x = Q/Q_rated:
    parabola : eta/eta_opt = 2x - x^2                               (textbook)
    mean     : eta/eta_max averaged over the training curves         (Narvaez-style shape x eta_BEP)
    neighbour: the training curve nearest in (ln nq, ln Q/fq, ln n), shifted by the Moody size step-up
               (1 - eta_t) = (1 - eta_ref) (D_ref/D_t)^0.25 with D ~ (Q/n)^(1/3) at equal nq.
"""
import numpy as np


def specific_speed(Q_m3h, H_m, n_rpm, fq):
    return n_rpm * np.sqrt(Q_m3h / 3600.0 / fq) / H_m ** 0.75


def guelich_eta(Q_m3h, nq):
    Q = Q_m3h / 3600.0
    a = np.where(Q <= 1.0, 1.0, 0.5)
    m = 0.1 * a * (1.0 / Q) ** 0.15 * (45.0 / nq) ** 0.06
    eta = 1 - 0.095 * (1.0 / Q) ** m - 0.3 * (0.35 - np.log10(nq / 23.0)) ** 2 * (1.0 / Q) ** 0.05
    return 100 * np.clip(eta, 0.05, 0.95)


class Physics:
    def __init__(self, shape, grid):
        self.shape, self.x = shape, np.asarray(grid)

    def _nameplate(self, T):
        fq = np.where(T.family_series.isin(["eXC", "HSC3"]), 2.0, 1.0)
        nq = specific_speed(T.Q_rated.to_numpy(), T.H_rated.to_numpy(), T.rpm.to_numpy(), fq)
        return nq, fq, guelich_eta(T.Q_rated.to_numpy() / fq, nq)

    def fit(self, T, Y, w=None):
        nq, fq, _ = self._nameplate(T)
        norm = Y / np.nanmax(Y, axis=1, keepdims=True)
        wt = np.ones(len(Y)) if w is None else np.asarray(w, float)
        m = ~np.isnan(norm)
        cnt = (m * wt[:, None]).sum(0)
        shape = np.nansum(np.where(m, norm, 0) * wt[:, None], 0) / np.where(cnt > 0, cnt, 1)
        self.mean_shape = np.where(cnt > 0, shape, 2 * self.x - self.x ** 2)   # no data at a point: parabola
        self.ref = dict(Y=Y, q=T.Q_rated.to_numpy(), n=T.rpm.to_numpy(), fq=fq,
                        f=np.c_[np.log(nq), np.log(T.Q_rated.to_numpy() / fq), np.log(T.rpm.to_numpy())])
        self.f_mu, self.f_sd = self.ref["f"].mean(0), self.ref["f"].std(0) + 1e-12
        return self

    def predict(self, T):
        nq, fq, eta = self._nameplate(T)
        if self.shape == "parabola":
            return eta[:, None] * (2 * self.x - self.x ** 2)[None, :]
        if self.shape == "mean":
            return eta[:, None] * self.mean_shape[None, :]
        f = (np.c_[np.log(nq), np.log(T.Q_rated.to_numpy() / fq), np.log(T.rpm.to_numpy())] - self.f_mu) / self.f_sd
        F = (self.ref["f"] - self.f_mu) / self.f_sd
        out = np.empty((len(T), len(self.x)))
        cover = (~np.isnan(self.ref["Y"])).mean(axis=1)
        usable = cover >= min(0.7, cover.max())        # neighbours with most of the curve drawn
        fallback = eta[:, None] * self.mean_shape[None, :]
        for i in range(len(T)):
            d = ((F - f[i]) ** 2).sum(1); d[~usable] = np.inf
            j = int(np.argmin(d))
            step = ((self.ref["q"][j] / self.ref["n"][j]) / (T.Q_rated.iloc[i] / T.rpm.iloc[i])) ** (1 / 12)
            out[i] = 100 - (100 - self.ref["Y"][j]) * step
            gap = np.isnan(out[i]); out[i, gap] = fallback[i, gap]   # points the neighbour does not draw
        return out
