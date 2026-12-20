"""遗传模式推断顶层接口：规则通道(默认 0.4) + 似然后验通道(默认 0.6) 融合。"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from ..models import Pedigree
from .likelihood import ALL_PATTERNS, pattern_posteriors
from .pattern_rules import score_patterns


class PatternResult(BaseModel):
    """单个模式的推断结果。"""

    pattern: str
    confidence: float  # 综合置信度（各模式之和为 1）
    rule_score: float  # 规则原始得分
    posterior: float  # 似然通道后验概率
    reasons: list[str]  # 规则命中理由


def infer_inheritance_pattern(
    ped: Pedigree,
    penetrance: float = 1.0,
    mutation_rate: float = 0.0,
    allele_freq: float = 0.01,
    rule_weight: float = 0.4,
    disease: Optional[str] = None,
) -> list[PatternResult]:
    """融合双通道输出按置信度降序排列的 PatternResult 列表。

    disease：多疾病家系时指定要判断的疾病（内部先提取该疾病的单疾病视图）；
    None 时要求 ped 本身为单疾病（标量 affected）家系。
    """
    if disease is not None:
        ped = ped.disease_view(disease)
    rule_scores, reasons = score_patterns(ped)
    posts = pattern_posteriors(ped, penetrance, mutation_rate, allele_freq)

    # 规则得分做最小值平移后归一化到 [0,1] 分布
    lo = min(rule_scores.values())
    shifted = {p: s - lo for p, s in rule_scores.items()}
    tot = sum(shifted.values())
    rule_norm = {
        p: (v / tot if tot > 0 else 1.0 / len(ALL_PATTERNS)) for p, v in shifted.items()
    }

    results = [
        PatternResult(
            pattern=p,
            confidence=rule_weight * rule_norm[p] + (1.0 - rule_weight) * posts[p],
            rule_score=rule_scores[p],
            posterior=posts[p],
            reasons=reasons[p],
        )
        for p in ALL_PATTERNS
    ]
    results.sort(key=lambda r: r.confidence, reverse=True)
    return results
