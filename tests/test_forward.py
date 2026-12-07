import numpy as np, pytest
from ves.forward import curve, two_layer_image, apparent_resistivity

AB2 = [1, 1.3, 1.8, 2.4, 3.2, 4.2, 5.5, 7.5, 10, 13, 18, 24, 32, 42, 55, 75, 100, 130]

def test_half_space_is_flat():
    # all layers the same -> rho_a equals rho at every spacing
    assert np.allclose(curve(AB2, [50, 50, 50], [2, 10]), 50, rtol=1e-6)

@pytest.mark.parametrize("r1,r2,h", [(100, 10, 5), (20, 500, 3), (300, 30, 1.2), (10, 1000, 8)])
def test_matches_two_layer_image_series(r1, r2, h):
    got = curve(AB2, [r1, r2], [h])
    ref = [two_layer_image(s, r1, r2, h) for s in AB2]
    assert np.allclose(got, ref, rtol=1e-4), max(abs(np.array(got) / ref - 1))

def test_limits():
    # small spacing sees the top layer, large spacing sees the bottom
    assert abs(apparent_resistivity(0.05, [100, 10], [20]) / 100 - 1) < 0.01
    assert abs(apparent_resistivity(2000, [100, 10], [5]) / 10 - 1) < 0.02

def test_rejects_bad_layers():
    with pytest.raises(ValueError):
        apparent_resistivity(10, [100, -5], [3])
    with pytest.raises(ValueError):
        apparent_resistivity(10, [100, 5], [0])
