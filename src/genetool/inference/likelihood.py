"""贝叶斯似然通道：枚举家系全部基因型赋值，计算 P(家系表型 | 遗传模式)。

假设：无表型模拟（phenocopy），即非致病基因型不会表现为患病；
新生突变仅考虑 正常等位基因 -> 致病等位基因 方向。
伴 Y 与线粒体采用简化单因子模型。
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from itertools import product
from typing import Optional

from ..models import AffectedStatus, Pedigree, Sex

# 遗传模式常量
AD = "AD"
AR = "AR"
XLD = "XLD"
XLR = "XLR"
Y_LINKED = "Y-linked"
MITO = "mitochondrial"
ALL_PATTERNS = [AD, AR, XLD, XLR, Y_LINKED, MITO]

MAX_MEMBERS = 15  # 枚举法成员数上限
MAX_ENUM = 2_000_000  # 基因型组合数上限


# ---------- 基因型工具 ----------

def genotypes_of(pattern: str, sex: Sex) -> list[str]:
    """该模式、该性别下全部可能基因型。"""
    if pattern in (AD, AR):
        return ["NN", "Na", "aa"]
    if pattern in (XLD, XLR):
        if sex == Sex.MALE:
            return ["XNY", "XaY"]
        if sex == Sex.FEMALE:
            return ["XNXN", "XNXa", "XaXa"]
        return ["XNY", "XaY", "XNXN", "XNXa", "XaXa"]  # 未知性别取并集
    if pattern == Y_LINKED:
        if sex == Sex.FEMALE:
            return ["XX"]
        if sex == Sex.MALE:
            return ["Y", "Ym"]
        return ["Y", "Ym", "XX"]
    return ["N", "M"]  # 线粒体：N 正常 / M 突变


def is_disease(pattern: str, g: str) -> bool:
    """是否致病基因型。"""
    if pattern == AD:
        return g in ("Na", "aa")
    if pattern == AR:
        return g == "aa"
    if pattern == XLD:
        return g in ("XNXa", "XaXa", "XaY")
    if pattern == XLR:
        return g in ("XaY", "XaXa")
    if pattern == Y_LINKED:
        return g == "Ym"
    return g == "M"


def is_carrier(pattern: str, g: str) -> bool:
    """是否携带者（不患病的杂合子；AD/XLD/Y/线粒体无此概念）。"""
    if pattern == AR:
        return g == "Na"
    if pattern == XLR:
        return g == "XNXa"
    return False


def founder_prior(pattern: str, g: str, q: float, sex: Sex) -> float:
    """founder 基因型先验（Hardy-Weinberg），q 为致病等位基因频率。"""
    p = 1.0 - q
    if pattern in (AD, AR):
        return {"NN": p * p, "Na": 2 * p * q, "aa": q * q}[g]
    if pattern in (XLD, XLR):
        male = {"XNY": p, "XaY": q}
        female = {"XNXN": p * p, "XNXa": 2 * p * q, "XaXa": q * q}
        if sex == Sex.MALE:
            return male[g]
        if sex == Sex.FEMALE:
            return female[g]
        return 0.5 * male.get(g, 0.0) + 0.5 * female.get(g, 0.0)
    if pattern == Y_LINKED:
        if g == "XX":
            return 1.0 if sex == Sex.FEMALE else (0.5 if sex == Sex.UNKNOWN else 0.0)
        male = {"Y": p, "Ym": q}
        if sex == Sex.MALE:
            return male[g]
        return 0.5 * male[g]  # 未知性别
    return {"N": p, "M": q}[g]


def _mutate(allele: str, mu: float) -> dict[str, float]:
    """配子等位基因经新生突变后的分布（仅 N -> a 方向）。"""
    if allele == "N":
        return {"N": 1.0 - mu, "a": mu}
    return {"a": 1.0}


def _norm_auto(pair: str) -> str:
    """常染色体基因型规范化：'aN' -> 'Na'。"""
    return "Na" if pair == "aN" else pair


def _norm_x(pair: str) -> str:
    """X 连锁女性基因型规范化：'aN' -> 'XNXa'。"""
    return "XNXa" if pair == "aN" else "X" + pair[0] + "X" + pair[1]


def transmit(pattern: str, father_g: str, mother_g: str, child_sex: Sex, mu: float) -> dict[str, float]:
    """父母基因型 -> 子女基因型分布（条件于子女性别，含新生突变率 mu）。"""
    if pattern in (AD, AR):
        dist: dict[str, float] = defaultdict(float)
        for fa in (father_g[0], father_g[1]):
            for ma in (mother_g[0], mother_g[1]):
                for fa2, pf in _mutate(fa, mu).items():
                    for ma2, pm in _mutate(ma, mu).items():
                        dist[_norm_auto(fa2 + ma2)] += 0.25 * pf * pm
        return dict(dist)

    if pattern in (XLD, XLR):
        male: dict[str, float] = defaultdict(float)
        female: dict[str, float] = defaultdict(float)
        fx = father_g[1]  # 父亲唯一的 X 等位基因
        for ma in (mother_g[1], mother_g[3]):
            for ma2, pm in _mutate(ma, mu).items():
                # 儿子：得父亲 Y + 母亲一枚 X
                male["X" + ma2 + "Y"] += 0.5 * pm
                # 女儿：得父亲 X + 母亲一枚 X
                for fx2, pf in _mutate(fx, mu).items():
                    female[_norm_x(fx2 + ma2)] += 0.5 * pm * pf
        if child_sex == Sex.MALE:
            return dict(male)
        if child_sex == Sex.FEMALE:
            return dict(female)
        out = {g: 0.5 * v for g, v in male.items()}
        for g, v in female.items():
            out[g] = out.get(g, 0.0) + 0.5 * v
        return out

    if pattern == Y_LINKED:
        if child_sex == Sex.FEMALE:
            return {"XX": 1.0}
        male = {"Y": 1.0 - mu, "Ym": mu} if father_g == "Y" else {"Ym": 1.0}
        if child_sex == Sex.MALE:
            return male
        out = {g: 0.5 * v for g, v in male.items()}
        out["XX"] = out.get("XX", 0.0) + 0.5
        return out

    # 线粒体：仅母系传递
    if mother_g == "M":
        return {"M": 1.0}
    return {"N": 1.0 - mu, "M": mu}


def phenotype_lik(status: AffectedStatus, pattern: str, g: str, penetrance: float) -> float:
    """表型似然：P(表型 | 基因型)，无表型模拟假设。"""
    if status == AffectedStatus.UNKNOWN:
        return 1.0
    disease = is_disease(pattern, g)
    if status == AffectedStatus.AFFECTED:
        return penetrance if disease else 0.0
    return (1.0 - penetrance) if disease else 1.0


# ---------- 枚举核心 ----------

@dataclass
class EnumerationResult:
    """枚举结果：总似然 + 各成员基因型边际权重 + 指定夫妇联合权重。"""

    total: float = 0.0
    marginals: dict[str, dict[str, float]] = field(default_factory=dict)
    pair: Optional[dict[tuple[str, str], float]] = None


def enumerate_pedigree(
    ped: Pedigree,
    pattern: str,
    penetrance: float = 1.0,
    mutation_rate: float = 0.0,
    allele_freq: float = 0.01,
    couple: Optional[tuple[str, str]] = None,
) -> EnumerationResult:
    """枚举全部基因型赋值并加权求和。

    couple=(father_id, mother_id) 时，同时累积该夫妇基因型对的联合权重，
    供后代再发风险计算使用。
    """
    n = len(ped.members)
    if n > MAX_MEMBERS:
        raise ValueError(
            f"家系成员数 {n} 超过枚举上限 {MAX_MEMBERS} 人，请缩小家系或改用近似方法"
        )
    gens = ped.generations()
    order = sorted(ped.members, key=lambda i: gens[i])  # 父母先于子女

    # 依据表型裁剪候选基因型（外显率=1 时正常者排除致病基因型）
    cands: dict[str, list[str]] = {}
    for m in ped.members.values():
        opts = genotypes_of(pattern, m.sex)
        if m.affected == AffectedStatus.AFFECTED:
            opts = [g for g in opts if is_disease(pattern, g)]
        elif m.affected == AffectedStatus.UNAFFECTED and penetrance >= 1.0:
            opts = [g for g in opts if not is_disease(pattern, g)]
        if not opts:  # 该模式下表型不可能，似然为 0
            return EnumerationResult(
                total=0.0,
                marginals={i: {} for i in ped.members},
                pair=defaultdict(float) if couple else None,
            )
        cands[m.id] = opts

    size = 1
    for opts in cands.values():
        size *= len(opts)
    if size > MAX_ENUM:
        raise ValueError(
            f"基因型组合数 {size} 超过上限 {MAX_ENUM}，请将外显率设为 1.0 或缩小家系规模"
        )

    marginals: dict[str, dict[str, float]] = {i: defaultdict(float) for i in ped.members}
    pair: Optional[dict] = defaultdict(float) if couple else None
    total = 0.0
    for combo in product(*(cands[i] for i in order)):
        assign = dict(zip(order, combo))
        w = 1.0
        for i in order:
            m = ped.members[i]
            g = assign[i]
            if m.father_id is None:
                w *= founder_prior(pattern, g, allele_freq, m.sex)
            else:
                trans = transmit(pattern, assign[m.father_id], assign[m.mother_id], m.sex, mutation_rate)
                w *= trans.get(g, 0.0)
            if w == 0.0:
                break
            w *= phenotype_lik(m.affected, pattern, g, penetrance)
            if w == 0.0:
                break
        if w == 0.0:
            continue
        total += w
        for i in order:
            marginals[i][assign[i]] += w
        if pair is not None:
            pair[(assign[couple[0]], assign[couple[1]])] += w
    return EnumerationResult(total=total, marginals=marginals, pair=pair)


def pattern_likelihoods(
    ped: Pedigree, penetrance: float = 1.0, mutation_rate: float = 0.0, allele_freq: float = 0.01
) -> dict[str, float]:
    """各模式下 P(家系表型 | 模式)。"""
    return {
        p: enumerate_pedigree(ped, p, penetrance, mutation_rate, allele_freq).total
        for p in ALL_PATTERNS
    }


def pattern_posteriors(
    ped: Pedigree, penetrance: float = 1.0, mutation_rate: float = 0.0, allele_freq: float = 0.01
) -> dict[str, float]:
    """均匀模式先验下归一化得到后验概率。"""
    lik = pattern_likelihoods(ped, penetrance, mutation_rate, allele_freq)
    s = sum(lik.values())
    if s <= 0:
        raise ValueError("所有遗传模式下家系似然均为 0，请检查表型数据与参数设置")
    return {p: v / s for p, v in lik.items()}
