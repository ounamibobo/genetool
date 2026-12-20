"""单基因病初筛问卷：录入家系前，评估家系情况是否符合单基因遗传病特征。

问卷答案为用户主观判断，打分采用与规则引擎一致的"命中加分 / 违背减分"
启发式；输出仅为"可能性分级 + 理由 + 建议"，不构成诊断结论。
仅供教学科研演示，不用于临床诊断。
"""
from __future__ import annotations

from dataclasses import dataclass, field

YES, NO, UNSURE = "yes", "no", "unsure"
ANSWER_LABELS = {YES: "是", NO: "否", UNSURE: "不确定"}


@dataclass(frozen=True)
class Question:
    """一道初筛题：回答"是"加 yes 分、"否"加 no 分（可为负）、"不确定"计 0 分。"""

    id: str
    text: str
    yes: float = 0.0
    no: float = 0.0
    reason_yes: str = ""
    reason_no: str = ""


QUESTIONS: list[Question] = [
    Question(
        "cluster",
        "家系中是否有 2 名及以上血亲患有相同或相似的疾病？",
        yes=3, no=-2,
        reason_yes="多名血亲受累（家系聚集）",
        reason_no="无血亲聚集，单基因病难以确认",
    ),
    Question(
        "multi_gen",
        "患者是否分布在两代人及以上？",
        yes=2,
        reason_yes="疾病跨代出现",
    ),
    Question(
        "similar",
        "受累亲属的症状是否高度相似（累及同一器官/系统）？",
        yes=2, no=-2,
        reason_yes="受累亲属表型一致",
        reason_no="患者间症状差异大（不像同一种遗传病）",
    ),
    Question(
        "early_onset",
        "疾病是否为先天或儿童期发病，且病情相对稳定？",
        yes=2,
        reason_yes="先天/儿童期发病",
    ),
    Question(
        "sex_bias",
        "患者是否存在明显的性别偏向（如几乎全为男性）？",
        yes=2,
        reason_yes="患者有明显性别偏向（提示性连锁可能）",
    ),
    Question(
        "mendelian_ratio",
        "同胞中的受累比例是否接近 1/2 或 1/4？",
        yes=2,
        reason_yes="同胞受累比例接近孟德尔比例",
    ),
    Question(
        "consanguinity",
        "患者的父母是否存在近亲婚配？",
        yes=1,
        reason_yes="近亲婚配（隐性遗传病风险升高）",
    ),
    Question(
        "rare",
        "该疾病是否为人群中的罕见病？",
        yes=1,
        reason_yes="罕见病（常见病的家族聚集更可能源于多基因/环境）",
    ),
    Question(
        "environment",
        "家族成员是否存在可解释发病的共同环境暴露（地方病、饮食、职业暴露等）？",
        yes=-3,
        reason_yes="存在可解释聚集的共同环境暴露（反向证据）",
    ),
    Question(
        "single_late",
        "是否仅有 1 例患者，且为成年或晚年发病？",
        yes=-2,
        reason_yes="单病例晚发（可能为散发或新生突变）",
    ),
]

# 分级阈值（问卷满分 15）
HIGH_MIN = 6.0
MEDIUM_MIN = 2.0

_LABELS = {"high": "高", "medium": "中", "low": "低"}
_SUGGESTIONS = {
    "high": "家系特征高度提示单基因遗传病。建议录入家系数据进行遗传模式判断，"
            "并前往正规医院遗传咨询门诊做专业评估。",
    "medium": "存在单基因遗传病的可能，但证据尚不充分。建议补充更多亲属的"
              "表型信息后再做家系分析，必要时咨询临床医生。",
    "low": "单基因遗传病的证据不足，更可能为散发病例、多基因遗传或环境因素。"
           "仍可录入家系数据辅助分析，但结论需谨慎解读。",
}


@dataclass
class ScreeningResult:
    """初筛结果：分级 + 得分 + 理由 + 提示。"""

    score: float
    level: str  # high / medium / low
    label: str  # 中文分级（高/中/低）
    reasons: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    suggestion: str = ""


def evaluate_screening(answers: dict[str, str]) -> ScreeningResult:
    """根据问卷答案评估单基因病可能性。

    answers: {题目 id: "yes" / "no" / "unsure"}，缺题按"不确定"处理。
    """
    score = 0.0
    reasons: list[str] = []
    n_unsure = 0
    for q in QUESTIONS:
        ans = answers.get(q.id, UNSURE)
        if ans == YES:
            score += q.yes
            if q.reason_yes:
                reasons.append(q.reason_yes)
        elif ans == NO:
            score += q.no
            if q.reason_no:
                reasons.append(q.reason_no)
        else:
            n_unsure += 1

    if score >= HIGH_MIN:
        level = "high"
    elif score >= MEDIUM_MIN:
        level = "medium"
    else:
        level = "low"

    notes: list[str] = []
    # 无血亲聚集时封顶为"低"：单病例也可能是新生突变，无法确认单基因病
    if answers.get("cluster") == NO and level != "low":
        level = "low"
        notes.append("无血亲聚集：即使其他线索较多，单病例也可能为新生突变或散发")
    if n_unsure > len(QUESTIONS) / 3:
        notes.append(
            f"有 {n_unsure}/{len(QUESTIONS)} 题回答“不确定”，结果可靠性较低，"
            "建议补充了解亲属情况后再评估"
        )
    if answers.get("cluster") == UNSURE:
        notes.append("血亲患病情况不明是初筛的关键缺口，建议优先向亲属核实")

    return ScreeningResult(
        score=score,
        level=level,
        label=_LABELS[level],
        reasons=reasons,
        notes=notes,
        suggestion=_SUGGESTIONS[level],
    )
