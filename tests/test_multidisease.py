"""多疾病（多组单基因位点）支持测试。"""
from pathlib import Path

import pytest

from genetool.inference import infer_inheritance_pattern
from genetool.models import AffectedStatus, Individual, Pedigree
from genetool.pedigree_io import load_json, save_json
from genetool.risk.bayes import member_risks

EXAMPLE_DIR = Path(__file__).parent.parent / "data" / "examples"

JIA = "甲病（类亨廷顿病）"
YI = "乙病（类白化病）"


def _two_disease_ped() -> Pedigree:
    return Pedigree(
        diseases=["甲病", "乙病"],
        members={
            "F": Individual(id="F", sex="male", affected={"甲病": "affected", "乙病": "unaffected"}),
            "M": Individual(id="M", sex="female", affected={"甲病": "unaffected", "乙病": "unaffected"}),
            "C": Individual(
                id="C", sex="male",
                affected={"甲病": "affected", "乙病": "affected"},
                father_id="F", mother_id="M",
            ),
        },
    )


def test_scalar_affected_backward_compatible():
    """旧标量格式仍可构造，疾病列表为 default。"""
    ped = Pedigree(members={"A": Individual(id="A", sex="male", affected="affected")})
    assert ped.disease_names() == ["default"]
    assert ped.members["A"].status() == AffectedStatus.AFFECTED


def test_disease_names_from_member_keys():
    """未声明 diseases 时从成员字典键推导。"""
    ped = Pedigree(
        members={
            "A": Individual(id="A", sex="male", affected={"甲病": "affected"}),
            "B": Individual(id="B", sex="female", affected={"乙病": "unknown"}),
        }
    )
    assert ped.disease_names() == ["甲病", "乙病"]


def test_undeclared_disease_rejected():
    """成员出现未声明的疾病名 → 中文报错。"""
    with pytest.raises(ValueError, match="未在 diseases 中声明"):
        Pedigree(
            diseases=["甲病"],
            members={"A": Individual(id="A", sex="male", affected={"丙病": "affected"})},
        )


def test_status_missing_disease_is_unknown():
    ind = Individual(id="A", sex="male", affected={"甲病": "affected"})
    assert ind.status("乙病") == AffectedStatus.UNKNOWN
    assert ind.status("甲病") == AffectedStatus.AFFECTED


def test_disease_view():
    ped = _two_disease_ped()
    view = ped.disease_view("甲病")
    # 视图是标量单疾病家系
    assert view.disease_names() == ["default"]
    assert view.members["F"].affected == AffectedStatus.AFFECTED
    assert view.members["M"].affected == AffectedStatus.UNAFFECTED
    assert view.members["C"].affected == AffectedStatus.AFFECTED
    # 结构保留
    assert view.members["C"].father_id == "F"
    with pytest.raises(ValueError, match="不存在"):
        ped.disease_view("丙病")


def test_two_diseases_example_top1():
    """双疾病示例：甲病判 AD、乙病判 AR，互不干扰。"""
    ped = load_json(EXAMPLE_DIR / "two_diseases.json")
    assert ped.disease_names() == [JIA, YI]
    assert infer_inheritance_pattern(ped, disease=JIA)[0].pattern == "AD"
    assert infer_inheritance_pattern(ped, disease=YI)[0].pattern == "AR"


def test_risk_per_disease():
    """同一成员在不同疾病下的风险独立：II-1 甲病必患病、乙病风险另算。"""
    ped = load_json(EXAMPLE_DIR / "two_diseases.json")
    jia = {r.id: r for r in member_risks(ped, "AD", disease=JIA)}
    assert jia["II-1"].disease_risk == pytest.approx(1.0)  # 已患病
    yi = {r.id: r for r in member_risks(ped, "AR", disease=YI)}
    # III-4：患儿 III-3 的同胞，父母均必为携带者 -> 2/3 携带者
    assert yi["III-4"].carrier_prob == pytest.approx(2 / 3)
    assert yi["III-4"].disease_risk == pytest.approx(0.0)  # 表型正常


def test_json_round_trip_multidisease(tmp_path):
    ped = _two_disease_ped()
    out = tmp_path / "ped.json"
    save_json(ped, out)
    back = load_json(out)
    assert back.disease_names() == ["甲病", "乙病"]
    assert back.members["C"].affected == ped.members["C"].affected
