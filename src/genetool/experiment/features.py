"""从 Pedigree 提取结构特征向量，供机器学习分类器使用。

特征为纯数值（float），不依赖任何遗传模式假设，仅刻画家系表型的统计结构；
与规则引擎 pattern_rules._features 的思路呼应，但全部量化以便 ML 模型训练。
"""
from __future__ import annotations

from ..models import AffectedStatus, Pedigree, Sex

# 特征名（英文蛇形命名），顺序即特征向量维度顺序
FEATURE_NAMES = [
    "n_members",                        # 家系总人数
    "n_affected",                       # 患者总数
    "affected_ratio",                   # 患者占总人数比例
    "male_affected_ratio",              # 患者中男性占比（无患者时为 0）
    "n_generations",                    # 世代数
    "affected_generations_ratio",       # 有患者的世代数占总世代比例
    "affected_gen_span",                # 患者跨越的世代宽度 / (总世代数-1)，衡量代代相传
    "n_father_to_son",                  # 父传子实例数（患病父亲 -> 患病儿子）
    "n_father_to_daughter",             # 父传女实例数（患病父亲 -> 患病女儿）
    "n_mother_to_son",                  # 母传子实例数（患病母亲 -> 患病儿子）
    "n_mother_to_daughter",             # 母传女实例数（患病母亲 -> 患病女儿）
    "has_unaffected_couple_affected_child",  # 是否存在"双亲正常却有患儿"
    "affected_mother_all_children_affected",  # 是否存在"患病母亲子女全患病"
    "all_affected_male",                # 患者是否全为男性
    "only_male_affected_with_father_to_son",  # 是否仅男性受累且存在父传子
    "affected_father_no_affected_child",      # 是否存在"患病父亲子女全正常"
    "n_unknown_affected",               # 表型未知的成员数（衡量信息缺失程度）
]

_A = AffectedStatus.AFFECTED
_U = AffectedStatus.UNAFFECTED


def extract_features(ped: Pedigree) -> list[float]:
    """提取固定维度的家系结构特征向量（顺序与 FEATURE_NAMES 一致）。"""
    members = list(ped.members.values())
    aff = [m for m in members if m.affected == _A]
    n = len(members)
    n_aff = len(aff)
    n_aff_m = sum(1 for m in aff if m.sex == Sex.MALE)

    gens = ped.generations()
    n_gen = max(gens.values()) + 1
    aff_gens = {gens[m.id] for m in aff}
    if len(aff_gens) >= 2 and n_gen > 1:
        span = (max(aff_gens) - min(aff_gens)) / (n_gen - 1)
    else:
        span = 0.0

    def _st(pid: str) -> AffectedStatus:
        return ped.members[pid].affected

    # 亲->子 传递实例计数（父母均患病、子女患病的组合各计一次）
    n_f2s = n_f2d = n_m2s = n_m2d = 0
    for m in aff:
        if m.father_id is None:
            continue
        if _st(m.father_id) == _A:
            if m.sex == Sex.MALE:
                n_f2s += 1
            elif m.sex == Sex.FEMALE:
                n_f2d += 1
        if _st(m.mother_id) == _A:
            if m.sex == Sex.MALE:
                n_m2s += 1
            elif m.sex == Sex.FEMALE:
                n_m2d += 1

    una_couple_aff_kid = any(
        m.affected == _A
        and m.father_id
        and _st(m.father_id) == _U
        and _st(m.mother_id) == _U
        for m in members
    )
    mom_all_aff = any(
        m.sex == Sex.FEMALE
        and ped.children(m.id)
        and all(_st(c) == _A for c in ped.children(m.id))
        for m in aff
    )
    all_male = n_aff > 0 and n_aff_m == n_aff
    dad_no_aff = any(
        m.sex == Sex.MALE
        and ped.children(m.id)
        and all(_st(c) != _A for c in ped.children(m.id))
        for m in aff
    )

    return [
        float(n),
        float(n_aff),
        n_aff / n,
        (n_aff_m / n_aff) if n_aff else 0.0,
        float(n_gen),
        len(aff_gens) / n_gen,
        span,
        float(n_f2s),
        float(n_f2d),
        float(n_m2s),
        float(n_m2d),
        float(una_couple_aff_kid),
        float(mom_all_aff),
        float(all_male),
        float(all_male and n_f2s > 0),
        float(dad_no_aff),
        float(sum(1 for m in members if m.affected == AffectedStatus.UNKNOWN)),
    ]


def extract_labeled(
    dataset: list[tuple[Pedigree, str]],
) -> tuple[list[list[float]], list[str]]:
    """对带标签数据集批量提取特征，返回 (X, y)。"""
    X = [extract_features(ped) for ped, _ in dataset]
    y = [label for _, label in dataset]
    return X, y
