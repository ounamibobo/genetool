"""规则打分引擎：每种遗传模式一组启发式规则，命中加分、违背减分。"""
from __future__ import annotations

from ..models import AffectedStatus, Pedigree, Sex
from .likelihood import AD, ALL_PATTERNS, AR, MITO, XLD, XLR, Y_LINKED

_A = AffectedStatus.AFFECTED
_U = AffectedStatus.UNAFFECTED


def _features(ped: Pedigree) -> dict:
    """提取家系表型结构特征，供各模式规则使用。"""
    members = list(ped.members.values())
    aff = [m for m in members if m.affected == _A]
    n_aff_m = sum(1 for m in aff if m.sex == Sex.MALE)
    n_aff_f = sum(1 for m in aff if m.sex == Sex.FEMALE)
    gens = ped.generations()
    aff_gens = sorted({gens[m.id] for m in aff})
    # 患者是否连续多代出现（跨 >=2 代且无断代）
    full_span = (
        len(aff_gens) >= 2 and len(aff_gens) == aff_gens[-1] - aff_gens[0] + 1
    )

    def _st(pid: str):
        return ped.members[pid].affected

    # 父传子（男-男传递）
    m2m = any(
        m.sex == Sex.MALE and m.father_id and _st(m.father_id) == _A for m in aff
    )
    # 双亲正常却有患儿
    una_couple_aff_kid = any(
        m.affected == _A
        and m.father_id
        and _st(m.father_id) == _U
        and _st(m.mother_id) == _U
        for m in members
    )
    # 垂直传递：存在父母-子女均患病
    vertical = any(
        m.father_id and (_st(m.father_id) == _A or _st(m.mother_id) == _A) for m in aff
    )
    # 经表型正常的母亲传递（存在母亲正常的男性患者）
    via_una_mother = any(
        m.sex == Sex.MALE and m.mother_id and _st(m.mother_id) == _U for m in aff
    )

    # 患病父亲的子女表型分布
    aff_fathers = [m for m in aff if m.sex == Sex.MALE and ped.children(m.id)]
    xld_dad_pattern = False  # 男患者女儿全患病、儿子全正常
    for f in aff_fathers:
        dau = [c for c in ped.children(f.id) if ped.members[c].sex == Sex.FEMALE]
        son = [c for c in ped.children(f.id) if ped.members[c].sex == Sex.MALE]
        if (
            dau
            and all(_st(c) == _A for c in dau)
            and all(_st(c) == _U for c in son)
        ):
            xld_dad_pattern = True
    # 伴 Y：所有有儿子的患病父亲，其儿子全部患病
    dads_with_sons = [
        f
        for f in aff_fathers
        if any(ped.members[c].sex == Sex.MALE for c in ped.children(f.id))
    ]
    y_pattern = bool(dads_with_sons) and all(
        all(
            _st(c) == _A
            for c in ped.children(f.id)
            if ped.members[c].sex == Sex.MALE
        )
        for f in dads_with_sons
    )

    # 线粒体特征
    mito_mom = any(
        m.sex == Sex.FEMALE
        and len(ped.children(m.id)) >= 2
        and all(_st(c) == _A for c in ped.children(m.id))
        for m in aff
    )
    mito_dad_no = any(
        m.sex == Sex.MALE
        and ped.children(m.id)
        and all(_st(c) != _A for c in ped.children(m.id))
        for m in aff
    )
    mito_dad_yes = any(
        m.sex == Sex.MALE and any(_st(c) == _A for c in ped.children(m.id))
        for m in aff
    )

    return {
        "n_aff_m": n_aff_m,
        "n_aff_f": n_aff_f,
        "both_sex": n_aff_m > 0 and n_aff_f > 0,
        "all_male": n_aff_m > 0 and n_aff_f == 0,
        "full_span": full_span,
        "single_gen": len(aff_gens) == 1,
        "m2m": m2m,
        "una_couple_aff_kid": una_couple_aff_kid,
        "vertical": vertical,
        "via_una_mother": via_una_mother,
        "xld_dad_pattern": xld_dad_pattern,
        "y_pattern": y_pattern,
        "mito_mom": mito_mom,
        "mito_dad_no": mito_dad_no,
        "mito_dad_yes": mito_dad_yes,
    }


def score_patterns(ped: Pedigree) -> tuple[dict[str, float], dict[str, list[str]]]:
    """对六种模式打分，返回 (得分, 命中理由)。"""
    f = _features(ped)
    scores = {p: 0.0 for p in ALL_PATTERNS}
    reasons: dict[str, list[str]] = {p: [] for p in ALL_PATTERNS}

    def add(pattern: str, delta: float, reason: str, cond: bool = True) -> None:
        if cond:
            scores[pattern] += delta
            reasons[pattern].append(reason)

    # ---- 常染色体显性 AD ----
    add(AD, 2, "男女均有患者", f["both_sex"])
    add(AD, 2, "患者连续多代出现（代代相传）", f["full_span"])
    add(AD, 2, "存在父传子（男-男传递）", f["m2m"])
    add(AD, 1, "存在垂直传递", f["vertical"])
    add(AD, -3, "双亲正常却出现患儿（不支持AD）", f["una_couple_aff_kid"])

    # ---- 常染色体隐性 AR ----
    add(AR, 3, "双亲正常却有患儿", f["una_couple_aff_kid"])
    add(AR, 1, "男女均可受累、比例约 1:1", f["both_sex"])
    add(AR, 1, "患者集中于同一代（散发/同胞聚集）", f["single_gen"])
    add(AR, -2, "患者连续多代出现（不支持AR）", f["full_span"])

    # ---- X 连锁隐性 XLR ----
    add(XLR, 3, "患者几乎全为男性", f["all_male"])
    add(XLR, 2, "经表型正常的母亲（携带者）传递", f["via_una_mother"])
    add(XLR, -4, "存在父传子（不支持XLR）", f["m2m"])
    add(XLR, -2, "存在女性患者（不支持XLR）", f["n_aff_f"] > 0)

    # ---- X 连锁显性 XLD ----
    add(XLD, 1, "男女均有患者", f["both_sex"])
    add(XLD, 1, "女性患者多于男性", f["n_aff_f"] > f["n_aff_m"] > 0)
    add(XLD, 3, "男患者女儿全患病、儿子全正常", f["xld_dad_pattern"])
    add(XLD, 1, "患者连续多代出现", f["full_span"])
    add(XLD, -4, "存在父传子（不支持XLD）", f["m2m"])

    # ---- 伴 Y 遗传 ----
    add(Y_LINKED, 2, "仅男性受累", f["all_male"])
    add(Y_LINKED, 3, "父传子且患者儿子均受累", f["y_pattern"])
    add(Y_LINKED, -5, "存在女性患者（排除伴Y）", f["n_aff_f"] > 0)

    # ---- 线粒体/母系遗传 ----
    add(MITO, 3, "患病母亲传给全部子女", f["mito_mom"])
    add(MITO, 2, "患病父亲不传递", f["mito_dad_no"])
    add(MITO, -3, "患病父亲有患儿（不支持线粒体）", f["mito_dad_yes"])
    add(MITO, 1, "男女均可受累", f["both_sex"])

    return scores, reasons
