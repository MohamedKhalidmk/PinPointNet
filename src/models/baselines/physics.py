"""Physics-law baselines from a published, citable formula: Commission Regulation (EU) No 547/2012 (water pumps).
https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32012R0547 (formulas checked against the Official
Journal text, 2026-12-06):

  Annex I (3):  specific speed  n_s = n * sqrt(Q_BEP) / (H_BEP / i)^(3/4)    [min^-1; Q in m3/s, H in m, i stages]
  Annex III:    (eta_BEP)min,requ = 88.59 x + 13.46 y - 11.48 x^2 - 0.85 y^2 - 0.38 x y - C_(pump type, rpm)
                x = ln(n_s), y = ln(Q) with Q in m3/h
                (eta_PL)min,requ = 0.947 (eta_BEP)min,requ   at part load PL = 75 % of Q_BEP  (Annex I (6))
                (eta_OL)min,requ = 0.985 (eta_BEP)min,requ   at over load OL = 110 % of Q_BEP (Annex I (7))
  C (Annex III table)          MEI = 0.10   MEI = 0.40
      ESOB  1450 / 2900         132.58 / 135.60   128.07 / 130.27
      ESCC  1450 / 2900         132.74 / 135.93   128.46 / 130.77
      ESCCi 1450 / 2900         136.67 / 139.45   132.30 / 133.69

What the formula is and is not: a regulatory minimum-efficiency surface for full-diameter, single-stage end-suction
and in-line pumps at 1450 or 2900 rpm, i.e. the efficiency that MEI per cent of the market falls below. Used here as a
nameplate-only reference, with these stated extrapolations (each is flagged in the model's `scope` output):
  * type mapping: 1710 and e-NSC -> ESOB, e-SH -> ESCC, e-LNE -> ESCCi; e-XC and HSC3 (double-suction split case) are
    outside the regulation's scope and use ESOB;
  * speed: C for 1450 rpm below 2000 rpm, else 2900 rpm (750, 1000, 1750 and 3500 rpm are outside the table);
  * trimmed impellers and the rated point (0.8-1.1 Q_BEP) are treated as the full-diameter BEP.
Shape over x = Q/Q_rated:
  * "eu"   : quadratic through the three regulation ratios (0.75, 0.947), (1, 1), (1.10, 0.985). The regulation gives
             these as minimum ratios, not as a curve; joining them is our modelling choice.
  * "mean" : mean normalised training curve (Narvaez-style shape x eta_BEP).
Level:
  * "mei04": C at MEI = 0.40 as published;  "fitc": the same polynomial with C fitted on the training curves
    (one constant per pump type, weighted median of the residual), i.e. the cited form with one learned number.
Nearest pump ("neighbour"): the training curve nearest in (ln n_s, ln Q, ln n) carried over unchanged in Q/Q_rated
(affinity similarity). The Moody size step-up used before was written from memory and is removed.

Guelich correlation (model "physics_gulich"), copied from the book on 2026-12-06:
  J.F. Guelich, Centrifugal Pumps, 4th ed., Springer, 2020, doi:10.1007/978-3-030-14788-4.
  Chapter 3 "Pump Hydraulics and Physical Concepts", Sect. 3.12 compendium: Table 3.9 "Statistical efficiency data and
  efficiency scaling", p. 163 (overall efficiency); n_q from Table 3.4, Eq. (T3.4.15), p. 154; f_q from the list of
  symbols, p. xv ("impeller eyes per impeller: single-entry f_q = 1; double-entry f_q = 2").
      m = 0.1 a (Qref/Q)^0.15 (45/n_q)^0.06,   a = 1 for Q <= 1 m3/s, a = 0.5 for Q > 1 m3/s
      Qref = 1 m3/s; valid for Q >= 0.005 m3/s
      (T3.9.1) radial, single-stage, n_q <= 100:
          eta_opt = 1 - 0.095 (Qref/Q)^m - 0.3  [0.35 - log(n_q/23)]^2   (Qref/Q)^0.05
      (T3.9.4) double-entry impellers, n_q <= 50:
          eta_opt = 1 - 0.095 (Qref/Q)^m - 0.35 [0.35 - log(n_q/17.7)]^2 (Qref/Q)^0.05
      (T3.4.15) n_q = n sqrt(Q_opt / f_q) / H_opt^0.75   [n in rpm, Q in m3/s, H in m]; f_q = 1 single entry, 2 double
      (T3.9.10) uncertainty of eta: +/- 0.2 (1 - eta_opt)
  log: the book's list of symbols (pp. xiii-xxi) does not define it; taken as base 10 (not confirmed by the book). In n_q the flow is per impeller entry
  (Q/f_q, T3.4.15); in T3.9.1 and T3.9.4 Q is the pump flow. Used here: T3.9.4 for e-XC and HSC3 (double entry), T3.9.1 otherwise; the rated
  point stands in for the best-efficiency point; the level is multiplied by the mean training shape (the book gives no
  curve shape). Points outside the stated n_q or Q range are counted by `scope()`.
"""
import numpy as np

C_TABLE = {("ESOB", 1450): {0.10: 132.58, 0.40: 128.07}, ("ESOB", 2900): {0.10: 135.60, 0.40: 130.27},
           ("ESCC", 1450): {0.10: 132.74, 0.40: 128.46}, ("ESCC", 2900): {0.10: 135.93, 0.40: 130.77},
           ("ESCCi", 1450): {0.10: 136.67, 0.40: 132.30}, ("ESCCi", 2900): {0.10: 139.45, 0.40: 133.69}}
EU_TYPE = {"1710": "ESOB", "eNSC": "ESOB", "eSH": "ESCC", "eLNE": "ESCCi", "eXC": "ESOB", "HSC3": "ESOB"}
IN_SCOPE_TYPE = {"1710", "eNSC", "eSH", "eLNE"}
PL, OL = 0.947, 0.985


def specific_speed(Q_m3h, H_m, n_rpm, stages=1):
    """Annex I (3): n_s = n sqrt(Q) / (H/i)^(3/4), Q in m3/s."""
    return n_rpm * np.sqrt(Q_m3h / 3600.0) / (H_m / stages) ** 0.75


def eu_eta_poly(Q_m3h, ns):
    """Annex III polynomial without the C term: (eta_BEP)min,requ + C."""
    x, y = np.log(ns), np.log(Q_m3h)
    return 88.59 * x + 13.46 * y - 11.48 * x ** 2 - 0.85 * y ** 2 - 0.38 * x * y


def eu_shape(grid):
    """Quadratic s(x) through (0.75, PL), (1, 1), (1.10, OL); s = a (x-1)^2 + b (x-1) + 1."""
    A = np.array([[0.25 ** 2, -0.25], [0.10 ** 2, 0.10]])
    a, b = np.linalg.solve(A, np.array([PL - 1, OL - 1]))
    d = np.asarray(grid) - 1
    return a * d ** 2 + b * d + 1


DOUBLE_ENTRY = {"eXC", "HSC3"}


def gulich_nq(Q_m3h, H_m, n_rpm, fq):
    """Guelich Table 3.4, Eq. (T3.4.15): n_q = n sqrt(Q/f_q) / H^0.75, Q in m3/s."""
    return n_rpm * np.sqrt(Q_m3h / 3600.0 / fq) / H_m ** 0.75


def gulich_eta(Q_m3h, nq, double_entry):
    """Guelich Table 3.9, Eqs. (T3.9.1) and (T3.9.4): overall efficiency at BEP, in %."""
    Q = Q_m3h / 3600.0
    a = np.where(Q <= 1.0, 1.0, 0.5)
    m = 0.1 * a * (1.0 / Q) ** 0.15 * (45.0 / nq) ** 0.06
    k, ref = np.where(double_entry, 0.35, 0.3), np.where(double_entry, 17.7, 23.0)
    eta = 1 - 0.095 * (1.0 / Q) ** m - k * (0.35 - np.log10(nq / ref)) ** 2 * (1.0 / Q) ** 0.05
    return 100 * eta


class Physics:
    def __init__(self, shape, grid, level="mei04", mei=0.40):
        self.shape, self.level, self.mei, self.x = shape, level, mei, np.asarray(grid)

    def _plate(self, T):
        fam = T.family_series.to_numpy()
        typ = np.array([EU_TYPE[f] for f in fam])
        nom = np.where(T.rpm.to_numpy() < 2000, 1450, 2900)
        ns = specific_speed(T.Q_rated.to_numpy(), T.H_rated.to_numpy(), T.rpm.to_numpy())
        poly = eu_eta_poly(T.Q_rated.to_numpy(), ns)
        return fam, typ, nom, ns, poly

    def scope(self, T):
        """Share of curves inside the regulation's stated scope (pump type and nominal speed)."""
        fam, typ, nom, ns, _ = self._plate(T)
        rpm = T.rpm.to_numpy()
        ok_speed = ((rpm > 1350) & (rpm < 1550)) | ((rpm > 2800) & (rpm < 3000))
        de = np.isin(fam, list(DOUBLE_ENTRY))
        nq = gulich_nq(T.Q_rated.to_numpy(), T.H_rated.to_numpy(), rpm, np.where(de, 2.0, 1.0))
        g_ok = np.where(de, nq <= 50, nq <= 100) & (T.Q_rated.to_numpy() / 3600.0 >= 0.005)
        return dict(eu_type_in_scope=float(np.mean(np.isin(fam, list(IN_SCOPE_TYPE)))), eu_speed_in_scope=float(np.mean(ok_speed)),
                    gulich_in_range=float(np.mean(g_ok)))

    def fit(self, T, Y, w=None):
        fam, typ, nom, ns, poly = self._plate(T)
        wt = np.ones(len(Y)) if w is None else np.asarray(w, float)
        norm = Y / np.nanmax(Y, axis=1, keepdims=True)
        m = ~np.isnan(norm)
        cnt = (m * wt[:, None]).sum(0)
        mean = np.nansum(np.where(m, norm, 0) * wt[:, None], 0) / np.where(cnt > 0, cnt, 1)
        self.mean_shape = np.where(cnt > 0, mean, eu_shape(self.x))
        self.C_fit = {}
        if self.level == "fitc":
            peak = np.nanmax(Y, axis=1)
            for t in set(typ):
                sel = (typ == t) & ~np.isnan(peak)
                r, ww = poly[sel] - peak[sel], wt[sel]
                o = np.argsort(r); c = np.cumsum(ww[o])
                self.C_fit[t] = float(r[o][np.searchsorted(c, c[-1] / 2)])       # weighted median
        self.ref = dict(Y=Y, f=np.c_[np.log(ns), np.log(T.Q_rated.to_numpy()), np.log(T.rpm.to_numpy())])
        self.f_mu, self.f_sd = self.ref["f"].mean(0), self.ref["f"].std(0) + 1e-12
        return self

    def eta_bep(self, T):
        fam, typ, nom, ns, poly = self._plate(T)
        if self.level == "gulich":
            de = np.isin(fam, list(DOUBLE_ENTRY))
            nq = gulich_nq(T.Q_rated.to_numpy(), T.H_rated.to_numpy(), T.rpm.to_numpy(), np.where(de, 2.0, 1.0))
            return np.clip(gulich_eta(T.Q_rated.to_numpy(), nq, de), 5, 95)
        if self.level == "fitc":
            C = np.array([self.C_fit.get(t, np.median(list(self.C_fit.values()))) for t in typ])
        else:
            C = np.array([C_TABLE[(t, n)][self.mei] for t, n in zip(typ, nom)])
        return np.clip(poly - C, 5, 95)

    def predict(self, T):
        if self.shape in ("eu", "mean"):
            s = eu_shape(self.x) if self.shape == "eu" else self.mean_shape
            return self.eta_bep(T)[:, None] * s[None, :]
        fam, typ, nom, ns, poly = self._plate(T)
        f = (np.c_[np.log(ns), np.log(T.Q_rated.to_numpy()), np.log(T.rpm.to_numpy())] - self.f_mu) / self.f_sd
        F = (self.ref["f"] - self.f_mu) / self.f_sd
        cover = (~np.isnan(self.ref["Y"])).mean(axis=1)
        usable = cover >= min(0.7, cover.max())
        fallback = self.eta_bep(T)[:, None] * self.mean_shape[None, :]
        out = np.empty((len(T), len(self.x)))
        for i in range(len(T)):
            d = ((F - f[i]) ** 2).sum(1); d[~usable] = np.inf
            out[i] = self.ref["Y"][int(np.argmin(d))]
            gap = np.isnan(out[i]); out[i, gap] = fallback[i, gap]
        return out
