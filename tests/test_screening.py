"""初筛问卷引擎测试。"""
from genetool.screening import NO, QUESTIONS, UNSURE, YES, evaluate_screening


def _answers(**kw):
    """构造答案：未指定的题按不确定处理。"""
    return {q.id: kw.get(q.id, UNSURE) for q in QUESTIONS}


def test_typical_monogenic_family_is_high():
    """典型单基因病家系（聚集、跨代、表型一致、早发、近孟德尔比例）→ 高。"""
    res = evaluate_screening(_answers(
        cluster=YES, multi_gen=YES, similar=YES, early_onset=YES,
        mendelian_ratio=YES, environment=NO,
    ))
    assert res.level == "high"
    assert res.label == "高"
    assert res.score >= 6
    assert res.reasons  # 有命中理由


def test_no_cluster_caps_low():
    """无血亲聚集时，即使其他线索全肯定也封顶为低。"""
    res = evaluate_screening(_answers(
        cluster=NO, multi_gen=YES, similar=YES, early_onset=YES,
        sex_bias=YES, mendelian_ratio=YES, consanguinity=YES, rare=YES,
    ))
    assert res.level == "low"
    assert any("无血亲聚集" in n for n in res.notes)


def test_environment_exposure_lowers_score():
    """共同环境暴露是强反向证据（−3 分）。"""
    clean = evaluate_screening(_answers(
        cluster=YES, multi_gen=YES, similar=YES, early_onset=YES,
        mendelian_ratio=YES, environment=NO,
    ))
    exposed = evaluate_screening(_answers(
        cluster=YES, multi_gen=YES, similar=YES, early_onset=YES,
        mendelian_ratio=YES, environment=YES,
    ))
    assert exposed.score == clean.score - 3
    assert any("环境暴露" in r for r in exposed.reasons)


def test_mostly_unsure_flags_low_reliability():
    """大量“不确定”应提示结果可靠性低，且不得给出“高”。"""
    res = evaluate_screening(_answers(cluster=YES))
    assert res.level != "high"
    assert any("可靠性较低" in n for n in res.notes)


def test_empty_answers_is_low():
    res = evaluate_screening({})
    assert res.level == "low"
    assert res.score == 0.0


def test_missing_question_treated_as_unsure():
    res = evaluate_screening({"cluster": YES, "multi_gen": YES})
    assert res.score == 5.0  # 3 + 2，缺题不计分
    assert res.level == "medium"
