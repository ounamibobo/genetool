"""特征提取测试：示例家系特征维度一致，ML 分类器冒烟。"""
from pathlib import Path

import pytest

from genetool.experiment.features import FEATURE_NAMES, extract_features
from genetool.experiment.ml_classifier import PatternRFClassifier
from genetool.inference.likelihood import ALL_PATTERNS
from genetool.pedigree_io import load_json
from genetool.simulation import generate_dataset

EXAMPLE_DIR = Path(__file__).parent.parent / "data" / "examples"


@pytest.mark.parametrize("path", sorted(EXAMPLE_DIR.glob("*.json")), ids=lambda p: p.name)
def test_example_pedigrees_feature_dim(path):
    """示例家系每个疾病的视图均能提取出维度一致、全数值的特征向量。"""
    ped = load_json(path)
    for d in ped.disease_names():
        vec = extract_features(ped.disease_view(d))
        assert len(vec) == len(FEATURE_NAMES)
        assert all(isinstance(v, float) for v in vec)


def test_feature_values_known_case():
    """已知答案用例：two_diseases 示例甲病（AD）视图的关键特征值。"""
    ped = load_json(EXAMPLE_DIR / "two_diseases.json")
    vec = dict(zip(FEATURE_NAMES, extract_features(ped.disease_view("甲病（类亨廷顿病）"))))
    assert vec["n_members"] == 10.0
    assert vec["n_affected"] == 4.0
    assert vec["n_father_to_son"] == 2.0  # I-1->II-1、II-1->III-1
    assert vec["has_unaffected_couple_affected_child"] == 0.0
    assert vec["all_affected_male"] == 0.0  # 有女性患者 III-2


def test_ml_classifier_smoke():
    """冒烟：随机森林在小数据集上能 fit/predict，且输出分布对齐六模式。"""
    dataset = generate_dataset(ALL_PATTERNS, 5, seed=7)
    X = [extract_features(ped) for ped, _ in dataset]
    y = [label for _, label in dataset]
    clf = PatternRFClassifier(n_estimators=20, random_state=0).fit(X, y)
    pred = clf.predict(X[:3])
    assert len(pred) == 3
    assert all(p in ALL_PATTERNS for p in pred)
    scores = clf.predict_scores(X[:2])
    assert len(scores) == 2
    for s in scores:
        assert abs(sum(s.values()) - 1.0) < 1e-6
