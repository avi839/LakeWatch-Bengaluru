import numpy as np

from lakewatch.monitor.anomaly import classify
from lakewatch.monitor.sentinel import mndwi, water_counts


def test_mndwi_sign():
    assert mndwi(np.array([0.3]), np.array([0.1]))[0] > 0
    assert mndwi(np.array([0.1]), np.array([0.3]))[0] < 0


def test_water_counts_per_lake():
    lake = np.array([[1, 1, 2], [1, 2, 0]])
    idx = np.array([[0.5, -0.2, 0.4], [0.3, 0.1, 0.9]])
    valid = np.array([[True, True, True], [True, False, True]])
    w, v, t = water_counts(idx, valid, lake, 2, 0.0)
    assert list(w[1:]) == [2, 1] and list(v[1:]) == [3, 1] and list(t[1:]) == [3, 2]


def test_classify():
    base = {"p05_ha": 2.0, "p25_ha": 5.0}
    assert classify(1.0, base) == "alert" and classify(4.0, base) == "watch" and classify(9.0, base) == "normal"
    assert classify(float("nan"), base) == "no recent clear image"
