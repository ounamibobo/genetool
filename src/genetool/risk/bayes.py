"""贝叶斯风险计算引擎：基因型联合后验 -> 患病风险 / 携带者概率 / 再发风险。

原理：P(基因型组合 | 家系表型) ∝ P(家系表型, 基因型组合 | 模式)，
由 inference.likelihood.enumerate_pedigree 枚举求得，再边缘化到单个成员
或指定夫妇，结合外显率得到风险。
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional

from ..inference.likelihood import (
    enumerate_pedigree,
    founder_prior,
    genotypes_of,
    is_carrier,
    is_disease,
    phenotype_lik,
    transmit,
)
from ..models import AffectedStatus, Pedigree, Sex

_SEX_MAP = {"male": Sex.MALE, "female": Sex.FEMALE, "unknown": Sex.UNKNOWN}


@dataclass
class MemberRisk:
    """单个成员的风险结果。"""

    id: str
    disease_risk: float  # 患病风险 = sum_g P(g|表型) * 外显率(g)
    carrier_prob: float  # 携带者概率（无携带者概念的模式恒为 0）
    genotype_probs: dict[str, float] = field(default_factory=dict)


@dataclass
class OffspringRisk:
    """指定夫妇后代（再发）风险结果。"""

    father_id: str
    mother_id: str
    child_sex: str  # male / female / unknown
    disease_risk: float
    carrier_prob: float
    father_genotypes: dict[str, float] = field(default_factory=dict)
    mother_genotypes: dict[str, float] = field(default_factory=dict)


def member_risks(
    ped: Pedigree,
    pattern: str,
    penetrance: float = 1.0,
    mutation_rate: float = 0.0,
    allele_freq: float = 0.01,
    disease: Optional[str] = None,
) -> list[MemberRisk]:
    """每成员患病风险与携带者概率。

    disease：多疾病家系时指定要计算的疾病（内部先提取该疾病的单疾病视图）。
    """
    if disease is not None:
        ped = ped.disease_view(disease)
    res = enumerate_pedigree(ped, pattern, penetrance, mutation_rate, allele_freq)
    if res.total <= 0:
        raise ValueError(f"模式 {pattern} 下家系似然为 0，无法计算风险")
    risks = []
    for pid, dist in res.marginals.items():
        gp = {g: w / res.total for g, w in dist.items()}
        drisk = sum(
            p * (penetrance if is_disease(pattern, g) else 0.0) for g, p in gp.items()
        )
        carrier = sum(p for g, p in gp.items() if is_carrier(pattern, g))
        risks.append(MemberRisk(pid, drisk, carrier, gp))
    return risks


def _external_genotype_dist(
    pattern: str,
    sex: Sex,
    status: AffectedStatus,
    penetrance: float,
    allele_freq: float,
    label: str,
) -> dict[str, float]:
    """外系配偶的基因型分布：founder Hardy-Weinberg 先验按其表型条件化（贝叶斯归一化）。

    外系人员与家系无亲缘关系，假设其与家系基因型独立。
    """
    dist: dict[str, float] = {}
    for g in genotypes_of(pattern, sex):
        w = founder_prior(pattern, g, allele_freq, sex) * phenotype_lik(
            status, pattern, g, penetrance
        )
        if w > 0.0:
            dist[g] = w
    total = sum(dist.values())
    if total <= 0.0:
        raise ValueError(
            f"外系{label}的表型在模式 {pattern} 下不可能（如伴 Y 遗传的患病女性）"
        )
    return {g: w / total for g, w in dist.items()}


def offspring_risk(
    ped: Pedigree,
    pattern: str,
    father_id: Optional[str],
    mother_id: Optional[str],
    child_sex: str = "unknown",
    penetrance: float = 1.0,
    mutation_rate: float = 0.0,
    allele_freq: float = 0.01,
    father_status: Optional[AffectedStatus] = None,
    mother_status: Optional[AffectedStatus] = None,
    disease: Optional[str] = None,
) -> OffspringRisk:
    """指定夫妇后代的再发风险；child_sex 取 male/female/unknown（X 连锁下结果不同）。

    father_id / mother_id 传 None 表示该方为外系配偶（非家系成员），此时必须用
    对应的 father_status / mother_status 指定其表型；外系配偶基因型按群体先验
    结合表型估计，并假设与家系独立。
    disease：多疾病家系时指定要计算的疾病（内部先提取该疾病的单疾病视图）。
    """
    if disease is not None:
        ped = ped.disease_view(disease)
    if father_id is None and mother_id is None:
        raise ValueError("夫妇至少一方需为家系成员")
    for pid, label in ((father_id, "父亲"), (mother_id, "母亲")):
        if pid is not None and pid not in ped.members:
            raise ValueError(f"{label} '{pid}' 不存在于家系中")
    if father_id is None and father_status is None:
        raise ValueError("外系父亲需指定表型（father_status）")
    if mother_id is None and mother_status is None:
        raise ValueError("外系母亲需指定表型（mother_status）")
    if child_sex not in _SEX_MAP:
        raise ValueError(f"child_sex 仅支持 {sorted(_SEX_MAP)}，实际为 '{child_sex}'")

    if father_id is not None and mother_id is not None:
        # 双方均为家系成员：枚举个体的基因型联合后验（夫妇间可能相关，不可拆成边际乘积）
        res = enumerate_pedigree(
            ped, pattern, penetrance, mutation_rate, allele_freq,
            couple=(father_id, mother_id),
        )
        if res.total <= 0:
            raise ValueError(f"模式 {pattern} 下家系似然为 0，无法计算风险")
        joint = {(fg, mg): w / res.total for (fg, mg), w in res.pair.items()}
    else:
        # 含外系配偶：家系内一方取边际后验，外系一方取条件化群体先验，二者独立
        res = enumerate_pedigree(ped, pattern, penetrance, mutation_rate, allele_freq)
        if res.total <= 0:
            raise ValueError(f"模式 {pattern} 下家系似然为 0，无法计算风险")
        fg_dist = (
            {g: w / res.total for g, w in res.marginals[father_id].items()}
            if father_id is not None
            else _external_genotype_dist(
                pattern, Sex.MALE, father_status, penetrance, allele_freq, "父亲"
            )
        )
        mg_dist = (
            {g: w / res.total for g, w in res.marginals[mother_id].items()}
            if mother_id is not None
            else _external_genotype_dist(
                pattern, Sex.FEMALE, mother_status, penetrance, allele_freq, "母亲"
            )
        )
        joint = {(fg, mg): pf * pm for fg, pf in fg_dist.items() for mg, pm in mg_dist.items()}

    disease = 0.0
    carrier = 0.0
    fg_dist: dict[str, float] = defaultdict(float)
    mg_dist: dict[str, float] = defaultdict(float)
    for (fg, mg), pw in joint.items():
        fg_dist[fg] += pw
        mg_dist[mg] += pw
        child = transmit(pattern, fg, mg, _SEX_MAP[child_sex], mutation_rate)
        disease += pw * sum(
            p * (penetrance if is_disease(pattern, g) else 0.0) for g, p in child.items()
        )
        carrier += pw * sum(p for g, p in child.items() if is_carrier(pattern, g))
    return OffspringRisk(
        father_id or "外系",
        mother_id or "外系",
        child_sex,
        disease,
        carrier,
        dict(fg_dist),
        dict(mg_dist),
    )
