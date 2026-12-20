"""可复现的对比实验：规则+似然融合引擎 vs 随机森林，在合成家系数据集上评估。

流程：
  1. 用 simulation.generate_dataset 生成六种模式各 200 个合成家系（共 1200）；
  2. 按 8:2 分层划分训练/测试集（随机森林仅在训练集上训练）；
  3. 在测试集上分别评估：(a) infer_inheritance_pattern（规则+似然融合引擎，
     其基于全枚举、计算较慢，实测测试集全量评估约需数十秒，可以接受）；
     (b) 随机森林分类器；
  4. 输出 top-1 / top-2 准确率、宏 F1、每模式 precision/recall 与混淆矩阵，
     结果保存到 results/comparison_metrics.json 与 results/comparison_report.md。

用法：PYTHONPATH=src .venv/Scripts/python -m genetool.experiment.run_comparison
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from sklearn.model_selection import train_test_split

from ..inference import infer_inheritance_pattern
from ..inference.likelihood import ALL_PATTERNS
from ..metrics import macro_f1, per_class_pr, topk_accuracy
from ..simulation import generate_dataset
from .features import extract_features, extract_labeled
from .ml_classifier import PatternRFClassifier

ROOT = Path(__file__).resolve().parents[3]
RESULTS_DIR = ROOT / "results"

# 全局可复现种子
GEN_SEED = 42      # 数据集生成种子
SPLIT_SEED = 43    # 训练/测试划分种子
RF_SEED = 44       # 随机森林种子
N_PER_PATTERN = 200
# 合成数据生成参数（与推断默认参数一致：完全外显、无新生突变、q=0.01）
GEN_KWARGS = {"allele_freq": 0.01, "penetrance": 1.0, "missing_rate": 0.0}


def _confusion(y_true: list[str], y_pred: list[str]) -> dict[str, dict[str, int]]:
    """混淆矩阵（行=真实，列=预测），仅保留非零单元。"""
    mat: dict[str, dict[str, int]] = {p: {} for p in ALL_PATTERNS}
    for t, p in zip(y_true, y_pred):
        mat[t][p] = mat[t].get(p, 0) + 1
    return mat


def _top_confusions(mat: dict[str, dict[str, int]], n: int = 5) -> list[dict]:
    """主要混淆对（真实 -> 预测 的错误计数，降序取前 n）。"""
    pairs = [
        {"true": t, "pred": p, "count": c}
        for t, row in mat.items()
        for p, c in row.items()
        if p != t
    ]
    pairs.sort(key=lambda d: d["count"], reverse=True)
    return pairs[:n]


def _evaluate(name: str, y_true, y_pred, y_scores) -> dict:
    return {
        "engine": name,
        "n_samples": len(y_true),
        "top1_accuracy": topk_accuracy(y_true, y_scores, 1),
        "top2_accuracy": topk_accuracy(y_true, y_scores, 2),
        "macro_f1": macro_f1(y_true, y_pred),
        "per_class": per_class_pr(y_true, y_pred),
        "confusion_matrix": _confusion(y_true, y_pred),
    }


def run() -> dict:
    t_start = time.time()
    print(f"[1/4] 生成合成数据集：{len(ALL_PATTERNS)} 种模式 x {N_PER_PATTERN} ...")
    dataset = generate_dataset(ALL_PATTERNS, N_PER_PATTERN, seed=GEN_SEED, **GEN_KWARGS)
    X, y = extract_labeled(dataset)

    print("[2/4] 8:2 分层划分训练/测试集 ...")
    idx_train, idx_test = train_test_split(
        list(range(len(dataset))), test_size=0.2, random_state=SPLIT_SEED, stratify=y
    )
    X_train = [X[i] for i in idx_train]
    X_test = [X[i] for i in idx_test]
    y_train = [y[i] for i in idx_train]
    y_test = [y[i] for i in idx_test]
    # 测试集家系对象（供规则+似然引擎评估）
    test_peds = [dataset[i][0] for i in idx_test]

    print("[3/4] 训练并评估随机森林 ...")
    t0 = time.time()
    rf = PatternRFClassifier(random_state=RF_SEED).fit(X_train, y_train)
    rf_pred = rf.predict(X_test)
    rf_scores = rf.predict_scores(X_test)
    rf_metrics = _evaluate("random_forest", y_test, rf_pred, rf_scores)
    rf_metrics["elapsed_sec"] = round(time.time() - t0, 2)
    rf_metrics["feature_importances"] = rf.feature_importances()

    print(f"[4/4] 评估规则+似然融合引擎（{len(y_test)} 个家系，全枚举，较慢）...")
    t0 = time.time()
    eng_pred, eng_scores = [], []
    errors = 0
    for ped in test_peds:
        try:
            results = infer_inheritance_pattern(ped)
            eng_pred.append(results[0].pattern)
            eng_scores.append({r.pattern: r.confidence for r in results})
        except Exception:  # noqa: BLE001  # 个别家系（如全零似然）记为预测失败
            errors += 1
            eng_pred.append("__error__")
            eng_scores.append({p: 0.0 for p in ALL_PATTERNS})
    eng_metrics = _evaluate("rule_likelihood_fusion", y_test, eng_pred, eng_scores)
    eng_metrics["elapsed_sec"] = round(time.time() - t0, 2)
    eng_metrics["errors"] = errors

    summary = {
        "dataset": {
            "patterns": ALL_PATTERNS,
            "n_per_pattern": N_PER_PATTERN,
            "total": len(dataset),
            "gen_seed": GEN_SEED,
            "gen_kwargs": GEN_KWARGS,
        },
        "split": {
            "test_ratio": 0.2,
            "train": len(y_train),
            "test": len(y_test),
            "split_seed": SPLIT_SEED,
            "rf_seed": RF_SEED,
        },
        "engines": {
            "rule_likelihood_fusion": eng_metrics,
            "random_forest": rf_metrics,
        },
        "total_elapsed_sec": round(time.time() - t_start, 2),
    }
    return summary


def _fmt_pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def write_outputs(summary: dict) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "comparison_metrics.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    eng = summary["engines"]["rule_likelihood_fusion"]
    rf = summary["engines"]["random_forest"]

    lines = [
        "# 合成家系对比实验报告",
        "",
        "## 实验设置",
        "",
        f"- 数据集：六种遗传模式各 {summary['dataset']['n_per_pattern']} 个合成家系"
        f"（共 {summary['dataset']['total']} 个），生成种子 {summary['dataset']['gen_seed']}，"
        f"参数 {summary['dataset']['gen_kwargs']}",
        f"- 划分：8:2 分层（训练 {summary['split']['train']} / 测试 {summary['split']['test']}，"
        f"划分种子 {summary['split']['split_seed']}，随机森林种子 {summary['split']['rf_seed']}）",
        "- 参评引擎：(a) 规则+似然融合引擎 `infer_inheritance_pattern`；(b) 随机森林"
        "（17 维结构特征，class_weight 均衡，300 棵树）",
        "",
        "## 总体指标（测试集）",
        "",
        "| 引擎 | top-1 准确率 | top-2 准确率 | 宏 F1 | 耗时 |",
        "|---|---|---|---|---|",
        f"| 规则+似然融合 | {_fmt_pct(eng['top1_accuracy'])} | {_fmt_pct(eng['top2_accuracy'])}"
        f" | {_fmt_pct(eng['macro_f1'])} | {eng['elapsed_sec']} s |",
        f"| 随机森林 | {_fmt_pct(rf['top1_accuracy'])} | {_fmt_pct(rf['top2_accuracy'])}"
        f" | {_fmt_pct(rf['macro_f1'])} | {rf['elapsed_sec']} s |",
        "",
    ]
    for tag, m in (("规则+似然融合引擎", eng), ("随机森林", rf)):
        lines += [
            f"## {tag}：每模式 precision / recall",
            "",
            "| 模式 | precision | recall | support |",
            "|---|---|---|---|",
        ]
        for p in summary["dataset"]["patterns"]:
            c = m["per_class"].get(p, {"precision": 0, "recall": 0, "support": 0})
            lines.append(
                f"| {p} | {_fmt_pct(c['precision'])} | {_fmt_pct(c['recall'])}"
                f" | {int(c['support'])} |"
            )
        lines += ["", "### 混淆矩阵（行=真实，列=预测）", ""]
        header = "| 真实 \\ 预测 | " + " | ".join(summary["dataset"]["patterns"]) + " |"
        lines += [header, "|---" * (len(summary["dataset"]["patterns"]) + 1) + "|"]
        for t in summary["dataset"]["patterns"]:
            row = m["confusion_matrix"].get(t, {})
            cells = [str(row.get(p, 0)) for p in summary["dataset"]["patterns"]]
            lines.append(f"| {t} | " + " | ".join(cells) + " |")
        lines += ["", "### 主要混淆对（错误计数降序）", ""]
        tops = _top_confusions(m["confusion_matrix"])
        if tops:
            for d in tops:
                lines.append(f"- {d['true']} -> {d['pred']}：{d['count']} 次")
        else:
            lines.append("- 无混淆")
        lines.append("")

    lines += [
        "## 随机森林特征重要性（降序）",
        "",
        "| 特征 | 重要性 |",
        "|---|---|",
    ]
    for name, imp in rf["feature_importances"].items():
        lines.append(f"| {name} | {imp:.4f} |")
    lines += [
        "",
        f"（规则+似然引擎评估失败样本数：{eng['errors']}；"
        f"实验总耗时 {summary['total_elapsed_sec']} s）",
    ]
    (RESULTS_DIR / "comparison_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


def main() -> None:
    summary = run()
    write_outputs(summary)
    eng = summary["engines"]["rule_likelihood_fusion"]
    rf = summary["engines"]["random_forest"]
    print("\n===== 对比结果（测试集）=====")
    for m in (eng, rf):
        print(
            f"{m['engine']:<26} top1={_fmt_pct(m['top1_accuracy'])}"
            f" top2={_fmt_pct(m['top2_accuracy'])} macroF1={_fmt_pct(m['macro_f1'])}"
        )
    print(f"结果已保存到 {RESULTS_DIR}")


if __name__ == "__main__":
    main()
