"""合成家系正向模拟器。

思路：先随机生成家系结构（世代数、婚配与生育数），再指定遗传模式做正向模拟——
founder 基因型按 Hardy-Weinberg 先验抽样，非 founder 按 inference.likelihood.transmit
逐代传递，表型由外显率赋予，最后可按 missing_rate 将部分表型置为未知。

每个生成家系保证至少 1 名患者（不满足则整体重抽，即简单拒绝采样）。
注意：AR 模式下若严格按真实等位基因频率 q 抽 founder，"双亲均为携带者"的概率约
(2q)^2，拒绝采样效率极低（实测平均需数百次重抽），故对 AR 的 founder 等位基因频率
做适度上调（ar_founder_allele_freq，默认 0.1）；该上调仅影响数据生成，不影响推断引擎。
"""
from __future__ import annotations

import random
from typing import Optional

from ..inference.likelihood import (
    ALL_PATTERNS,
    AR,
    founder_prior,
    genotypes_of,
    is_disease,
    transmit,
)
from ..models import AffectedStatus, Individual, Pedigree, Sex

_ROMAN = ["I", "II", "III", "IV"]


def _sample(dist: dict[str, float], rng: random.Random) -> str:
    """按离散分布抽一个基因型。"""
    r = rng.random()
    acc = 0.0
    last = ""
    for g, p in dist.items():
        acc += p
        last = g
        if r <= acc:
            return g
    return last


def _random_structure(
    rng: random.Random, n_generations: int
) -> dict[str, tuple[Sex, Optional[str], Optional[str]]]:
    """随机生成家系结构：{id: (sex, father_id, mother_id)}，总人数限定在 4–15。

    第 0 代为一对 founder 夫妇；其后每代由上一代各夫妇生育 1–3 名子女，
    非末代子女中约六成与新的 founder 配偶婚配（至少一对），继续生育下一代。
    结构不合法（人数越界）时整体重抽。
    """
    while True:
        members: dict[str, tuple[Sex, Optional[str], Optional[str]]] = {}
        counter = [0] * n_generations

        def new_id(g: int) -> str:
            counter[g] += 1
            return f"{_ROMAN[g]}-{counter[g]}"

        f0, m0 = new_id(0), new_id(0)
        members[f0] = (Sex.MALE, None, None)
        members[m0] = (Sex.FEMALE, None, None)
        couples = [(f0, m0)]  # 每对夫妇固定为 (父亲 id, 母亲 id)

        for g in range(1, n_generations):
            children_ids: list[str] = []
            for fa, mo in couples:
                for _ in range(rng.randint(1, 3)):
                    cid = new_id(g)
                    sex = rng.choice([Sex.MALE, Sex.FEMALE])
                    members[cid] = (sex, fa, mo)
                    children_ids.append(cid)
            if g == n_generations - 1:
                break
            # 随机部分子女婚配，配偶为新 founder（与该子女同代编号）
            rng.shuffle(children_ids)
            n_marry = max(1, round(len(children_ids) * 0.6))
            couples = []
            for cid in children_ids[:n_marry]:
                sp = new_id(g)
                if members[cid][0] == Sex.MALE:
                    members[sp] = (Sex.FEMALE, None, None)
                    couples.append((cid, sp))
                else:
                    members[sp] = (Sex.MALE, None, None)
                    couples.append((sp, cid))

        if 4 <= len(members) <= 15:
            return members


def generate_pedigree(
    pattern: str,
    seed: Optional[int] = None,
    *,
    allele_freq: float = 0.01,
    penetrance: float = 1.0,
    missing_rate: float = 0.0,
    mutation_rate: float = 0.0,
    n_generations: Optional[int] = None,
    ar_founder_allele_freq: float = 0.1,
    max_attempts: int = 2000,
    return_stats: bool = False,
):
    """生成一个指定遗传模式的合成家系。

    参数：
        pattern: 六种遗传模式之一（见 inference.likelihood.ALL_PATTERNS）
        seed: 随机种子，固定后结果完全可复现
        allele_freq: 致病等位基因频率 q（founder Hardy-Weinberg 先验）
        penetrance: 外显率，致病基因型以该概率表现为患病
        missing_rate: 表型缺失率，部分成员表型置为 unknown
        mutation_rate: 新生突变率（正向模拟传递时使用）
        n_generations: 世代数，None 时随机取 2–4
        ar_founder_allele_freq: AR 模式 founder 等位基因频率上调值（见模块 docstring）
        max_attempts: "至少 1 名患者"拒绝采样的最大重抽次数
        return_stats: 为 True 时返回 (Pedigree, 重抽次数)
    """
    if pattern not in ALL_PATTERNS:
        raise ValueError(f"未知遗传模式 '{pattern}'，支持 {ALL_PATTERNS}")
    rng = random.Random(seed)
    # AR 对 founder 携带概率做适度上调，保证拒绝采样效率
    founder_q = ar_founder_allele_freq if pattern == AR else allele_freq

    for attempt in range(1, max_attempts + 1):
        n_gen = n_generations if n_generations is not None else rng.randint(2, 4)
        structure = _random_structure(rng, n_gen)

        # 按世代顺序（父母先于子女）抽样基因型
        gen_of: dict[str, int] = {}
        for pid, (_, fa, _) in structure.items():
            gen_of[pid] = int(_ROMAN.index(pid.split("-")[0]))
        order = sorted(structure, key=lambda i: gen_of[i])

        gts: dict[str, str] = {}
        for pid in order:
            sex, fa, mo = structure[pid]
            if fa is None:
                dist = {
                    g: founder_prior(pattern, g, founder_q, sex)
                    for g in genotypes_of(pattern, sex)
                }
            else:
                dist = transmit(pattern, gts[fa], gts[mo], sex, mutation_rate)
            gts[pid] = _sample(dist, rng)

        # 由基因型赋表型（外显率），再按缺失率置 unknown
        members: dict[str, Individual] = {}
        n_affected = 0
        for pid in order:
            sex, fa, mo = structure[pid]
            disease = is_disease(pattern, gts[pid])
            if rng.random() < missing_rate:
                status = AffectedStatus.UNKNOWN
            elif disease and rng.random() < penetrance:
                status = AffectedStatus.AFFECTED
                n_affected += 1
            else:
                status = AffectedStatus.UNAFFECTED
            members[pid] = Individual(
                id=pid, sex=sex, affected=status,
                father_id=fa, mother_id=mo,
            )

        # 拒绝采样：必须至少有 1 名患者
        if n_affected < 1:
            continue

        # 随机指定一名患者为先证者
        affected_ids = [
            m.id for m in members.values() if m.affected == AffectedStatus.AFFECTED
        ]
        members[rng.choice(affected_ids)].is_proband = True

        ped = Pedigree(
            members=members,
            name=f"合成家系（{pattern}）",
            description=(
                f"正向模拟生成：模式={pattern}，q={allele_freq}，"
                f"外显率={penetrance}，缺失率={missing_rate}"
            ),
        )
        return (ped, attempt) if return_stats else ped

    raise RuntimeError(
        f"模式 {pattern} 重抽 {max_attempts} 次仍无法生成含患者的家系，"
        f"请调高 allele_freq 或检查参数"
    )


def generate_dataset(
    patterns: list[str],
    n_per_pattern: int,
    seed: int = 42,
    **kwargs,
) -> list[tuple[Pedigree, str]]:
    """批量生成带模式标签的数据集，返回 [(Pedigree, 模式标签)]。

    每个家系的种子由主种子派生，整体结果可复现。
    """
    rng = random.Random(seed)
    dataset: list[tuple[Pedigree, str]] = []
    for pattern in patterns:
        for _ in range(n_per_pattern):
            child_seed = rng.randrange(2**32)
            ped = generate_pedigree(pattern, seed=child_seed, **kwargs)
            dataset.append((ped, pattern))
    return dataset
