"""Hardy-Weinberg 数值用例。"""
import pytest

from genetool.risk.hardy_weinberg import (
    allele_freq_from_incidence,
    carrier_frequency,
    genotype_frequencies,
)

TOL = 1e-6


def test_ar_incidence_to_q():
    # AR：发病率 1/10000 -> q = 0.01
    assert allele_freq_from_incidence(0.0001, "AR") == pytest.approx(0.01, abs=TOL)


def test_ad_incidence_to_q():
    # AD：1 - p^2 = 0.001 -> q = 1 - sqrt(0.999)
    q = allele_freq_from_incidence(0.001, "AD")
    assert q == pytest.approx(1.0 - (1.0 - 0.001) ** 0.5, abs=TOL)
    assert q == pytest.approx(0.0005, abs=1e-3)  # 近似 发病率/2


def test_xlr_incidence_to_q():
    assert allele_freq_from_incidence(0.0001, "XLR") == pytest.approx(0.0001, abs=TOL)


def test_carrier_frequency():
    # q=0.01 -> 2pq = 2 * 0.99 * 0.01 = 0.0198
    assert carrier_frequency(0.01) == pytest.approx(0.0198, abs=TOL)


def test_genotype_frequencies_sum_to_one():
    gf = genotype_frequencies(0.01)
    assert gf["NN"] == pytest.approx(0.9801, abs=TOL)
    assert gf["Na"] == pytest.approx(0.0198, abs=TOL)
    assert gf["aa"] == pytest.approx(0.0001, abs=TOL)
    assert sum(gf.values()) == pytest.approx(1.0, abs=TOL)


def test_invalid_incidence():
    for bad in (0.0, 1.0, -0.1, 1.5):
        with pytest.raises(ValueError, match="发病率"):
            allele_freq_from_incidence(bad, "AR")
