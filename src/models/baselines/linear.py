"""Linear regression and ridge in closed form, one fit per output grid point.

Inputs are the log nameplate features, standardised on the training rows; DEGREE 2 adds squares and pairwise
products. Missing targets (grid points beyond the drawn curve) are skipped per output. Optional sample weights.
The intercept is not penalised. ALPHA = 0 is ordinary least squares (a tiny ridge keeps it solvable).
"""
import itertools

import numpy as np


def expand(X, degree):
    if degree == 1:
        return X
    cols = [X] + [X[:, [i]] * X[:, [j]] for i, j in itertools.combinations_with_replacement(range(X.shape[1]), 2)]
    return np.hstack(cols)


class Linear:
    def __init__(self, alpha=0.0, degree=1):
        self.alpha, self.degree = alpha, degree

    def fit(self, X, Y, w=None):
        self.mu, self.sd = X.mean(0), np.where(X.std(0) > 1e-9, X.std(0), 1.0)
        Z = expand((X - self.mu) / self.sd, self.degree)
        self.zmu, self.zsd = Z.mean(0), np.where(Z.std(0) > 1e-9, Z.std(0), 1.0)
        Z = np.c_[np.ones(len(Z)), (Z - self.zmu) / self.zsd]
        w = np.ones(len(X)) if w is None else np.asarray(w, float)
        pen = np.full(Z.shape[1], max(self.alpha, 1e-8)); pen[0] = 0.0
        self.B = np.zeros((Z.shape[1], Y.shape[1]))
        for j in range(Y.shape[1]):
            m = ~np.isnan(Y[:, j])
            if m.sum() < 2:                       # no training data at this grid point: predict NaN (masked)
                self.B[:, j] = np.nan
                continue
            Zw = Z[m] * w[m, None]
            self.B[:, j] = np.linalg.lstsq(Z[m].T @ Zw + np.diag(pen), Zw.T @ Y[m, j], rcond=None)[0]
        return self

    def predict(self, X):
        Z = expand((X - self.mu) / self.sd, self.degree)
        Z = np.c_[np.ones(len(Z)), (Z - self.zmu) / self.zsd]
        return Z @ self.B
