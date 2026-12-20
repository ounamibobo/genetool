"""风险计算对拍：经典教科书答案，容差 1e-6。"""
import pytest

from genetool.models import AffectedStatus, Individual, Pedigree
from genetool.risk.bayes import member_risks, offspring_risk

TOL = 1e-6


def _ped(rows) -> Pedigree:
    """rows: (id, sex, affected, father_id, mother_id)"""
    return Pedigree(
        members={
            r[0]: Individual(id=r[0], sex=r[1], affected=r[2], father_id=r[3], mother_id=r[4])
            for r in rows
        }
    )


def test_ar_carrier_couple_recurrence():
    """AR：患儿(aa)的父母必为携带者(Na x Na)，再发风险 = 1/4。"""
    ped = _ped(
        [
            ("F", "male", "unaffected", None, None),
            ("M", "female", "unaffected", None, None),
            ("C", "male", "affected", "F", "M"),
        ]
    )
    r = offspring_risk(ped, "AR", "F", "M")
    assert r.disease_risk == pytest.approx(0.25, abs=TOL)
    assert r.carrier_prob == pytest.approx(0.5, abs=TOL)  # Na x Na -> 1/2 携带者


def test_ar_affected_x_carrier():
    """AR：患者(aa) x 已知携带者(Na，其父为患者故必然携带) -> 子女患病 1/2。"""
    ped = _ped(
        [
            ("GF", "male", "affected", None, None),
            ("GM", "female", "unaffected", None, None),
            ("M", "female", "unaffected", "GF", "GM"),  # 必然 Na
            ("F", "male", "affected", None, None),  # aa
        ]
    )
    r = offspring_risk(ped, "AR", "F", "M")
    assert r.disease_risk == pytest.approx(0.5, abs=TOL)


def test_xlr_carrier_mother_son_daughter():
    """XLR：携带者母亲 + 正常父亲 -> 儿子患病 1/2，女儿患病 0（1/2 为携带者）。"""
    ped = _ped(
        [
            ("GF", "male", "affected", None, None),  # XaY
            ("GM", "female", "unaffected", None, None),
            ("M", "female", "unaffected", "GF", "GM"),  # 必然携带者 XNXa
            ("F", "male", "unaffected", None, None),  # XNY
        ]
    )
    son = offspring_risk(ped, "XLR", "F", "M", child_sex="male")
    assert son.disease_risk == pytest.approx(0.5, abs=TOL)
    daughter = offspring_risk(ped, "XLR", "F", "M", child_sex="female")
    assert daughter.disease_risk == pytest.approx(0.0, abs=TOL)
    assert daughter.carrier_prob == pytest.approx(0.5, abs=TOL)
    # 母亲携带者后验应为 1
    risks = {r.id: r for r in member_risks(ped, "XLR")}
    assert risks["M"].carrier_prob == pytest.approx(1.0, abs=TOL)


def test_ad_full_penetrance():
    """AD（完全外显）：杂合患者(Na) x 正常(NN) -> 子女风险 1/2。

    先证者之父患病、母正常 => 先证者必为 Na，再发风险恰为 0.5。
    """
    ped = _ped(
        [
            ("GF", "male", "affected", None, None),
            ("GM", "female", "unaffected", None, None),
            ("F", "male", "affected", "GF", "GM"),  # 必然 Na
            ("M", "female", "unaffected", None, None),  # NN
        ]
    )
    r = offspring_risk(ped, "AD", "F", "M")
    assert r.disease_risk == pytest.approx(0.5, abs=TOL)


def test_xlr_bayes_consultand_with_four_normal_sons():
    """经典血友病贝叶斯例题（手工推导）：

    外祖父 I1 患血友病(XaY) -> 母亲 II1 为必然携带者(XNXa)；
    咨询者 III1 表型正常，其为携带者的先验 = 1/2。
    她连生 4 个正常儿子：
      P(4子均正常 | 携带者) = (1/2)^4 = 1/16
      P(4子均正常 | 非携带者) = 1
    贝叶斯后验：
      P(携带者 | 4子均正常) = (1/2 * 1/16) / (1/2 * 1/16 + 1/2 * 1) = 1/17
    下一胎儿子患病风险 = 1/17 * 1/2 = 1/34；女儿患病风险 = 0。
    """
    rows = [
        ("I1", "male", "affected", None, None),
        ("I2", "female", "unaffected", None, None),
        ("II1", "female", "unaffected", "I1", "I2"),
        ("II2", "male", "unaffected", None, None),
        ("III1", "female", "unaffected", "II2", "II1"),
        ("III2", "male", "unaffected", None, None),
    ] + [
        (f"IV{i}", "male", "unaffected", "III2", "III1") for i in range(1, 5)
    ]
    ped = _ped(rows)
    risks = {r.id: r for r in member_risks(ped, "XLR")}
    assert risks["III1"].carrier_prob == pytest.approx(1.0 / 17.0, abs=TOL)

    son = offspring_risk(ped, "XLR", "III2", "III1", child_sex="male")
    assert son.disease_risk == pytest.approx(1.0 / 34.0, abs=TOL)
    daughter = offspring_risk(ped, "XLR", "III2", "III1", child_sex="female")
    assert daughter.disease_risk == pytest.approx(0.0, abs=TOL)


def test_impossible_pattern_raises():
    """模式下家系似然为 0（如 AD 完全外显下正常父母生患儿）应报错。"""
    ped = _ped(
        [
            ("F", "male", "unaffected", None, None),
            ("M", "female", "unaffected", None, None),
            ("C", "male", "affected", "F", "M"),
        ]
    )
    with pytest.raises(ValueError, match="似然为 0"):
        member_risks(ped, "AD")


def test_offspring_bad_sex_arg():
    ped = _ped(
        [
            ("F", "male", "unaffected", None, None),
            ("M", "female", "unaffected", None, None),
        ]
    )
    with pytest.raises(ValueError, match="child_sex"):
        offspring_risk(ped, "AR", "F", "M", child_sex="alien")


def _ar_carrier_family() -> Pedigree:
    """AR 家系：正常父母 F x M 生患儿 C => F、M 必为携带者(Na)。"""
    return _ped(
        [
            ("F", "male", "unaffected", None, None),
            ("M", "female", "unaffected", None, None),
            ("C", "male", "affected", "F", "M"),
        ]
    )


def test_offspring_external_unaffected_spouse():
    """AR：必然携带者(Na) x 外系正常女性（q=0.01，完全外显）。

    外系女性基因型后验：P(Na | 正常) = 2pq / (p² + 2pq)（排除 aa）。
    子女患病风险 = P(Na) × 1/4 ≈ 0.0049505；
    携带者概率 = 1/2（Na x Na 与 Na x NN 的子女携带者比例均为 1/2）。
    """
    ped = _ar_carrier_family()
    p, q = 0.99, 0.01
    p_na = 2 * p * q / (p * p + 2 * p * q)
    r = offspring_risk(
        ped, "AR", "F", None, mother_status=AffectedStatus.UNAFFECTED
    )
    assert r.disease_risk == pytest.approx(p_na * 0.25, abs=TOL)
    assert r.carrier_prob == pytest.approx(0.5, abs=TOL)
    assert r.mother_id == "外系"
    # 外系母亲的基因型分布应只含 NN / Na
    assert set(r.mother_genotypes) == {"NN", "Na"}


def test_offspring_external_affected_spouse():
    """AR：必然携带者(Na) x 外系患病女性（必为 aa）-> 子女患病 1/2、携带 1/2。"""
    ped = _ar_carrier_family()
    r = offspring_risk(ped, "AR", "F", None, mother_status=AffectedStatus.AFFECTED)
    assert r.disease_risk == pytest.approx(0.5, abs=TOL)
    assert r.carrier_prob == pytest.approx(0.5, abs=TOL)
    assert r.mother_genotypes == {"aa": 1.0}


def test_offspring_external_father():
    """AD（完全外显）：外系患病父亲（Na 或 aa）x 家系正常母亲(NN)。

    外系患病男性后验：P(Na|患病) = 2pq/(2pq+q²)，P(aa|患病) = q²/(2pq+q²)。
    子女患病风险 = P(Na)×1/2 + P(aa)×1。
    """
    ped = _ped([("M", "female", "unaffected", None, None)])
    p, q = 0.99, 0.01
    denom = 2 * p * q + q * q
    expect = (2 * p * q / denom) * 0.5 + (q * q / denom) * 1.0
    r = offspring_risk(
        ped, "AD", None, "M", father_status=AffectedStatus.AFFECTED
    )
    assert r.disease_risk == pytest.approx(expect, abs=TOL)
    assert r.father_id == "外系"


def test_offspring_both_external_raises():
    ped = _ar_carrier_family()
    with pytest.raises(ValueError, match="至少一方"):
        offspring_risk(
            ped, "AR", None, None,
            father_status=AffectedStatus.UNAFFECTED,
            mother_status=AffectedStatus.UNAFFECTED,
        )


def test_offspring_external_impossible_phenotype():
    """伴 Y 遗传下外系患病母亲不可能（女性无 Y 染色体），应报错。"""
    ped = _ped([("F", "male", "affected", None, None)])
    with pytest.raises(ValueError, match="不可能"):
        offspring_risk(
            ped, "Y-linked", "F", None, mother_status=AffectedStatus.AFFECTED
        )
