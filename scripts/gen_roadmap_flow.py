# -*- coding: utf-8 -*-
"""生成开题报告“技术路线”流程图 PNG。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = r"D:\kt\【课题呈现】\综\成果\技术路线流程图.png"

# 中文字体回退（Windows 微软雅黑/黑体优先）
for name in ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC"]:
    if any(f.name == name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

STAGES = [
    ("需求分析与文献调研", "查阅教材与经典文献\n明确六种遗传模式判别要点"),
    ("总体方案设计", "Kimi Code 计划模式\n形成设计文档"),
    ("家系数据模型设计", "成员/表型/亲缘关系\n一致性校验"),
    ("核心算法实现", "遗传模式判断（规则+贝叶斯双通道）\n风险计算引擎"),
    ("可视化与界面开发", "标准系谱图绘制\nStreamlit Web 界面"),
    ("实验验证", "教科书家系对拍（容差1e-6）\n合成家系规模对比实验"),
    ("总结与论文撰写", "整理结果\n完成论文与结题"),
]

fig, ax = plt.subplots(figsize=(8, 12))
ax.set_xlim(0, 10)
ax.set_ylim(0, len(STAGES) * 2 + 1)
ax.axis("off")

box_w, box_h, cx = 5.6, 1.3, 4.2
colors = ["#E8F0FE"] * len(STAGES)

for i, (title, sub) in enumerate(STAGES):
    y = (len(STAGES) - i) * 2 - 1.2
    box = FancyBboxPatch((cx - box_w / 2, y - box_h / 2), box_w, box_h,
                         boxstyle="round,pad=0.12", linewidth=1.4,
                         edgecolor="#3b6ea5", facecolor=colors[i])
    ax.add_patch(box)
    ax.text(cx, y + 0.22, f"{i+1}. {title}", ha="center", va="center",
            fontsize=13, fontweight="bold")
    ax.text(cx, y - 0.32, sub, ha="center", va="center", fontsize=9.5, color="#444444")
    if i < len(STAGES) - 1:
        arrow = FancyArrowPatch((cx, y - box_h / 2 - 0.12), (cx, y - 2 + box_h / 2 + 0.12),
                                arrowstyle="-|>", mutation_scale=18,
                                linewidth=1.4, color="#3b6ea5")
        ax.add_patch(arrow)

ax.text(cx, len(STAGES) * 2 + 0.35, "技术路线流程图", ha="center", va="center",
        fontsize=17, fontweight="bold")

fig.savefig(OUT, dpi=200, bbox_inches="tight", facecolor="white")
print("saved:", OUT)
