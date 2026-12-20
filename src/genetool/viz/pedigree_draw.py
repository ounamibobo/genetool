"""matplotlib 系谱图绘制：方=男、圆=女、菱形=未知，实心=患病，箭头=先证者。

按世代分层布局：自底向上，先确定最底层位置，父母居中于子女上方，
同代内配偶相邻排列。

多疾病模式（diseases 参数）：符号按疾病分区着色——方形用竖条、圆形用饼形
扇区、菱形用内切圆扇区；患病=该病颜色，未患=白，未知=灰，附图例。
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # 无显示环境（headless）下也能绘图

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, Patch, Polygon, Rectangle, Wedge

from ..models import AffectedStatus, Pedigree, Sex


def _set_cjk_font() -> None:
    """选择系统中可用的中文字体，避免中文 id / 标题在图中显示为方块。"""
    candidates = [
        "Microsoft YaHei",  # Windows
        "SimHei",  # Windows 备选
        "PingFang SC",  # macOS
        "Noto Sans CJK SC",  # Linux
        "WenQuanYi Zen Hei",  # Linux 备选
    ]
    available = {f.name for f in font_manager.fontManager.ttflist}
    for name in candidates:
        if name in available:
            # 保留 DejaVu Sans 兜底西文/符号
            plt.rcParams["font.sans-serif"] = [name, "DejaVu Sans"]
            return


_set_cjk_font()

SYMBOL_R = 0.3  # 符号半径/半边长
GEN_GAP = 1.6  # 世代纵向间距
UNIT_GAP = 0.8  # 同代不同家庭单元间的横向间隔


def _layout(ped: Pedigree) -> dict[str, tuple[float, float]]:
    """世代分层布局，返回 {id: (x, y)}（y 向下为负，顶层世代为 0）。

    同代内有共同子女的配偶并入同一"家庭单元"（一人多配偶时以该人为中心、
    配偶分列两侧，避免夫妻连线穿越他人）；单元按其子女的均值 x 排序，
    并尽量居中于子女上方（与父母竖线对齐），重叠时向右平移。
    """
    gens = ped.generations()
    max_gen = max(gens.values())
    children = {i: [] for i in ped.members}
    partners = {i: set() for i in ped.members}
    for m in ped.members.values():
        if m.father_id is not None:
            children[m.father_id].append(m.id)
            children[m.mother_id].append(m.id)
    for f, m_ in ped.couples():
        partners[f].add(m_)
        partners[m_].add(f)

    def _order_unit(unit: list[str]) -> list[str]:
        """单元内排序：普通夫妇男性在左；多配偶时枢纽成员居中。"""
        if len(unit) <= 2:
            return sorted(unit, key=lambda i: 0 if ped.members[i].sex == Sex.MALE else 1)
        # 枢纽 = 单元内配偶最多的人（一人多配偶情形）
        hub = max(unit, key=lambda i: len(partners[i] & set(unit)))
        rest = sorted(
            (i for i in unit if i != hub),
            key=lambda i: 0 if ped.members[i].sex == Sex.MALE else 1,
        )
        half = len(rest) // 2
        return rest[:half] + [hub] + rest[half:]

    x: dict[str, float] = {}
    for g in range(max_gen, -1, -1):  # 自底向上
        row = [i for i in ped.members if gens[i] == g]
        # 组单元：同代配偶连通分量（一人多配偶也并入同一单元）
        units: list[list[str]] = []
        seen: set[str] = set()
        for i in row:
            if i in seen:
                continue
            unit = [i]
            seen.add(i)
            stack = [i]
            while stack:
                for p in partners[stack.pop()]:
                    if gens.get(p) == g and p not in seen:
                        seen.add(p)
                        unit.append(p)
                        stack.append(p)
            units.append(_order_unit(unit))

        # 单元排序键：其子女（已定位）的均值 x，无子女的排在右侧
        def key(unit: list[str]) -> float:
            xs = [x[c] for u in unit for c in children[u] if c in x]
            return sum(xs) / len(xs) if xs else float("inf")

        units.sort(key=key)
        # 定位：有子女的单元尽量居中于子女上方，重叠时向右顺延
        cursor = 0.0
        for unit in units:
            kid_xs = [x[c] for u in unit for c in children[u] if c in x]
            if kid_xs:
                start = sum(kid_xs) / len(kid_xs) - (len(unit) - 1) / 2
            else:
                start = cursor
            start = max(start, cursor)
            for j, i in enumerate(unit):
                x[i] = start + j
            cursor = start + len(unit) + UNIT_GAP
    return {i: (x[i], -gens[i] * GEN_GAP) for i in ped.members}


def _draw_multi_symbol(ax, m, x0: float, y0: float, diseases: list[str], colors: dict) -> None:
    """多疾病模式：符号按疾病分区着色（患病=该病颜色，未患=白，未知=灰）。"""

    def fill(i: int) -> str:
        st = m.status(diseases[i])
        if st == AffectedStatus.AFFECTED:
            return colors[diseases[i]]
        if st == AffectedStatus.UNKNOWN:
            return "lightgray"
        return "white"

    n = len(diseases)
    if m.sex == Sex.MALE:
        # 竖条分区
        w = 2 * SYMBOL_R / n
        for i in range(n):
            ax.add_patch(
                Rectangle(
                    (x0 - SYMBOL_R + i * w, y0 - SYMBOL_R), w, 2 * SYMBOL_R,
                    facecolor=fill(i), edgecolor="none", zorder=3,
                )
            )
        ax.add_patch(
            Rectangle(
                (x0 - SYMBOL_R, y0 - SYMBOL_R), 2 * SYMBOL_R, 2 * SYMBOL_R,
                facecolor="none", edgecolor="black", lw=1.2, zorder=3.5,
            )
        )
    elif m.sex == Sex.FEMALE:
        # 饼形扇区
        for i in range(n):
            ax.add_patch(
                Wedge(
                    (x0, y0), SYMBOL_R, i * 360.0 / n, (i + 1) * 360.0 / n,
                    facecolor=fill(i), edgecolor="none", zorder=3,
                )
            )
        ax.add_patch(
            Circle((x0, y0), SYMBOL_R, facecolor="none", edgecolor="black", lw=1.2, zorder=3.5)
        )
    else:
        # 菱形：内切圆扇区 + 菱形轮廓
        d = SYMBOL_R * 1.15
        r_in = d / 2**0.5
        for i in range(n):
            ax.add_patch(
                Wedge(
                    (x0, y0), r_in, i * 360.0 / n, (i + 1) * 360.0 / n,
                    facecolor=fill(i), edgecolor="none", zorder=3,
                )
            )
        ax.add_patch(
            Polygon(
                [(x0, y0 + d), (x0 + d, y0), (x0, y0 - d), (x0 - d, y0)],
                facecolor="none", edgecolor="black", lw=1.2, zorder=3.5,
            )
        )


def draw_pedigree(
    ped: Pedigree, title: str = "", diseases: list[str] | None = None
) -> plt.Figure:
    """绘制系谱图并返回 matplotlib Figure（供 st.pyplot 使用）。

    diseases 为 None 时按单疾病视图绘制（黑白实心=患病，要求成员 affected 为标量）；
    传入疾病列表时按多疾病模式分区着色并附图例。
    """
    pos = _layout(ped)
    width = max(6.0, 1.2 * len(ped.members) / max(1, max(g for g in ped.generations().values()) + 1))
    fig, ax = plt.subplots(figsize=(width, 1.8 * (max(ped.generations().values()) + 1) + 1.5))

    # 配偶连线 + 同胞线
    for f, m_ in ped.couples():
        fx, fy = pos[f]
        mx, my = pos[m_]
        kids = [
            m.id
            for m in ped.members.values()
            if m.father_id == f and m.mother_id == m_
        ]
        ax.plot([fx, mx], [fy, my], color="black", lw=1.2, zorder=1)
        if not kids:
            continue
        cx = (fx + mx) / 2.0
        cy = min(fy, my)
        sib_y = (cy + max(pos[k][1] for k in kids)) / 2.0  # 同胞横线高度
        ax.plot([cx, cx], [cy, sib_y], color="black", lw=1.2, zorder=1)
        kxs = [pos[k][0] for k in kids]
        ax.plot([min(kxs), max(kxs)], [sib_y, sib_y], color="black", lw=1.2, zorder=1)
        for k in kids:
            kx, ky = pos[k]
            ax.plot([kx, kx], [sib_y, ky + SYMBOL_R], color="black", lw=1.2, zorder=1)

    # 成员符号
    if diseases is not None and not diseases:
        diseases = None  # 空列表按单疾病处理
    if diseases is not None:
        cmap = plt.colormaps["tab10"]
        colors = {d: matplotlib.colors.to_hex(cmap(i % 10)) for i, d in enumerate(diseases)}
    for m in ped.members.values():
        x0, y0 = pos[m.id]
        if diseases is not None:
            _draw_multi_symbol(ax, m, x0, y0, diseases, colors)
        else:
            fill = "black" if m.affected == AffectedStatus.AFFECTED else "white"
            if m.sex == Sex.MALE:
                ax.add_patch(
                    Rectangle(
                        (x0 - SYMBOL_R, y0 - SYMBOL_R), 2 * SYMBOL_R, 2 * SYMBOL_R,
                        facecolor=fill, edgecolor="black", lw=1.2, zorder=3,
                    )
                )
            elif m.sex == Sex.FEMALE:
                ax.add_patch(
                    Circle((x0, y0), SYMBOL_R, facecolor=fill, edgecolor="black", lw=1.2, zorder=3)
                )
            else:
                d = SYMBOL_R * 1.15
                ax.add_patch(
                    Polygon(
                        [(x0, y0 + d), (x0 + d, y0), (x0, y0 - d), (x0 - d, y0)],
                        facecolor=fill, edgecolor="black", lw=1.2, zorder=3,
                    )
                )
            if m.affected == AffectedStatus.UNKNOWN:
                ax.text(x0, y0, "?", ha="center", va="center", fontsize=9, zorder=4)
        ax.text(x0, y0 - SYMBOL_R - 0.16, m.id, ha="center", va="top", fontsize=8, zorder=4)
        if m.is_proband:
            ax.annotate(
                "",
                xy=(x0 - SYMBOL_R - 0.06, y0 - SYMBOL_R - 0.06),
                xytext=(x0 - 0.95, y0 - 0.95),
                arrowprops=dict(arrowstyle="->", color="black", lw=1.4),
                zorder=4,
            )

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    ax.set_xlim(min(xs) - 1.4, max(xs) + 1.4)
    ax.set_ylim(min(ys) - 1.6, max(ys) + 1.0)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title)
    if diseases is not None:
        handles = [Patch(facecolor=colors[d], edgecolor="black", label=d) for d in diseases]
        handles.append(Patch(facecolor="lightgray", edgecolor="black", label="未知"))
        ax.legend(handles=handles, loc="upper right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    return fig
