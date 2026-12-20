"""Hardy-Weinberg 平衡工具：发病率 <-> 等位基因频率 <-> 携带者频率。

供风险引擎提供 founder 基因型先验。
"""
from __future__ import annotations

import math


def allele_freq_from_incidence(incidence: float, pattern: str = "AR") -> float:
    """由群体发病率反推致病等位基因频率 q。

    - AR：q^2 = 发病率
    - AD：1 - p^2 = 发病率（近似 2pq，q 很小时 q ≈ 发病率/2）
    - XLR：男性发病率 = q
    - XLD：近似 q ≈ 发病率/2
    """
    if not 0.0 < incidence < 1.0:
        raise ValueError(f"发病率需在 (0, 1) 区间内，实际为 {incidence}")
    if pattern == "AR":
        return math.sqrt(incidence)
    if pattern == "AD":
        return 1.0 - math.sqrt(1.0 - incidence)
    if pattern == "XLR":
        return incidence
    if pattern == "XLD":
        return incidence / 2.0
    raise ValueError(f"不支持的模式: {pattern}")


def carrier_frequency(q: float) -> float:
    """携带者频率 2pq。"""
    if not 0.0 <= q <= 1.0:
        raise ValueError(f"等位基因频率需在 [0, 1] 区间内，实际为 {q}")
    return 2.0 * q * (1.0 - q)


def genotype_frequencies(q: float) -> dict[str, float]:
    """Hardy-Weinberg 基因型频率：p^2 / 2pq / q^2。"""
    if not 0.0 <= q <= 1.0:
        raise ValueError(f"等位基因频率需在 [0, 1] 区间内，实际为 {q}")
    p = 1.0 - q
    return {"NN": p * p, "Na": 2.0 * p * q, "aa": q * q}
