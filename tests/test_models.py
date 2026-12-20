"""models 校验测试：正例 + 各类反例。"""
import pytest

from genetool.models import Individual, Pedigree


def _valid_members():
    return {
        "I1": Individual(id="I1", sex="male", affected="affected"),
        "I2": Individual(id="I2", sex="female", affected="unaffected"),
        "II1": Individual(
            id="II1", sex="male", affected="unaffected", father_id="I1", mother_id="I2"
        ),
    }


def test_valid_pedigree_passes():
    ped = Pedigree(members=_valid_members())
    assert len(ped.members) == 3
    assert ped.generations() == {"I1": 0, "I2": 0, "II1": 1}
    assert ped.children("I1") == ["II1"]
    assert ped.couples() == [("I1", "I2")]


def test_dangling_parent_reference():
    m = _valid_members()
    m["II1"].father_id = "NOBODY"
    with pytest.raises(ValueError, match="悬空引用"):
        Pedigree(members=m)


def test_father_sex_conflict():
    m = _valid_members()
    m["I1"].sex = "female"
    with pytest.raises(ValueError, match="性别必须为 male"):
        Pedigree(members=m)


def test_mother_sex_conflict():
    m = _valid_members()
    m["I2"].sex = "male"
    with pytest.raises(ValueError, match="性别必须为 female"):
        Pedigree(members=m)


def test_single_parent_rejected():
    m = _valid_members()
    m["II1"].mother_id = None  # 仅提供父亲
    with pytest.raises(ValueError, match="同时提供或同时缺失"):
        Pedigree(members=m)


def test_same_person_as_both_parents():
    m = _valid_members()
    m["II1"].mother_id = "I1"  # 父母同一人
    with pytest.raises(ValueError, match="不能为同一人"):
        Pedigree(members=m)


def test_self_as_parent():
    m = _valid_members()
    m["II1"].father_id = "II1"
    with pytest.raises(ValueError, match="自己的父母"):
        Pedigree(members=m)


def test_cycle_detected():
    # A 的父亲是 B，B 的父亲是 A，构成环
    members = {
        "C": Individual(id="C", sex="female"),
        "D": Individual(id="D", sex="female"),
        "A": Individual(id="A", sex="male", father_id="B", mother_id="C"),
        "B": Individual(id="B", sex="male", father_id="A", mother_id="D"),
    }
    with pytest.raises(ValueError, match="环"):
        Pedigree(members=members)


def test_key_id_mismatch():
    m = _valid_members()
    m["X"] = m.pop("I1")  # 键与 id 不一致
    with pytest.raises(ValueError, match="不一致"):
        Pedigree(members=m)
