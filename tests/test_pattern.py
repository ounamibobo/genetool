"""模式推断对拍：六种遗传模式的教科书式典型家系，断言 top-1 正确。"""
from pathlib import Path

import pytest

from genetool.inference import infer_inheritance_pattern
from genetool.pedigree_io import load_json

EXAMPLE_DIR = Path(__file__).parent.parent / "data" / "examples"

# (文件, 疾病名或 None=该文件唯一疾病, 期望 top-1 模式)
CASES = [
    ("two_diseases.json", "甲病（类亨廷顿病）", "AD"),
    ("two_diseases.json", "乙病（类白化病）", "AR"),
    ("xld.json", None, "XLD"),
    ("xlr.json", None, "XLR"),
    ("ylinked.json", None, "Y-linked"),
    ("mitochondrial.json", None, "mitochondrial"),
]


@pytest.mark.parametrize("filename,disease,expected", CASES)
def test_top1_pattern(filename, disease, expected):
    ped = load_json(EXAMPLE_DIR / filename)
    disease = disease or ped.disease_names()[0]
    results = infer_inheritance_pattern(ped, disease=disease)
    assert results[0].pattern == expected, (
        f"{filename}[{disease}]: top-1 应为 {expected}，实际排序 "
        f"{[(r.pattern, round(r.confidence, 4)) for r in results]}"
    )
    # 置信度降序且总和约为 1
    confs = [r.confidence for r in results]
    assert confs == sorted(confs, reverse=True)
    assert abs(sum(confs) - 1.0) < 1e-9


def test_member_limit_error():
    from genetool.models import Individual, Pedigree

    members = {
        f"P{i:02d}": Individual(id=f"P{i:02d}", sex="male", affected="unaffected")
        for i in range(16)
    }
    ped = Pedigree(members=members)
    with pytest.raises(ValueError, match="超过枚举上限"):
        infer_inheritance_pattern(ped)
