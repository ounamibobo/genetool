"""评估指标：top-k 准确率、每类 precision/recall、置信度校准分桶。"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


def topk_accuracy(
    y_true: Sequence[Any], y_scores: Sequence[Mapping[Any, float]], k: int
) -> float:
    """top-k 准确率：真实标签落入得分最高前 k 个标签即算命中。

    y_scores 中每个元素为 {标签: 得分} 映射（得分越大排名越靠前）。
    """
    if k < 1:
        raise ValueError("k 必须 >= 1")
    if len(y_true) != len(y_scores):
        raise ValueError("y_true 与 y_scores 长度不一致")
    if not y_true:
        raise ValueError("输入为空")
    hits = 0
    for true, scores in zip(y_true, y_scores):
        topk = sorted(scores, key=lambda lb: scores[lb], reverse=True)[:k]
        if true in topk:
            hits += 1
    return hits / len(y_true)


def per_class_pr(
    y_true: Sequence[Any], y_pred: Sequence[Any]
) -> dict[Any, dict[str, float]]:
    """每类 precision / recall / support（宏平均可自行对各类取均值）。

    返回 {标签: {"precision":, "recall":, "support":}}；某类无预测或无真实样本时
    对应指标为 0.0。
    """
    if len(y_true) != len(y_pred):
        raise ValueError("y_true 与 y_pred 长度不一致")
    labels = sorted(set(y_true) | set(y_pred), key=str)
    out: dict[Any, dict[str, float]] = {}
    for lb in labels:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == lb and p == lb)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != lb and p == lb)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == lb and p != lb)
        support = sum(1 for t in y_true if t == lb)
        out[lb] = {
            "precision": tp / (tp + fp) if tp + fp > 0 else 0.0,
            "recall": tp / (tp + fn) if tp + fn > 0 else 0.0,
            "support": float(support),
        }
    return out


def macro_f1(y_true: Sequence[Any], y_pred: Sequence[Any]) -> float:
    """宏平均 F1（各类 F1 的算术平均）。"""
    pr = per_class_pr(y_true, y_pred)
    f1s = []
    for lb, m in pr.items():
        p, r = m["precision"], m["recall"]
        f1s.append(2 * p * r / (p + r) if p + r > 0 else 0.0)
    return sum(f1s) / len(f1s) if f1s else 0.0


def calibration_bins(
    y_true: Sequence[bool], confidences: Sequence[float], n_bins: int = 10
) -> list[dict[str, float]]:
    """置信度校准分桶（可靠性分析数据）。

    y_true 为每次预测是否正确的布尔序列，confidences 为对应的 top-1 置信度。
    按置信度等宽分为 n_bins 桶，返回每桶的平均置信度、经验准确率与样本数；
    空桶的 mean_confidence / accuracy 为 None。
    """
    if len(y_true) != len(confidences):
        raise ValueError("y_true 与 confidences 长度不一致")
    if n_bins < 1:
        raise ValueError("n_bins 必须 >= 1")
    for c in confidences:
        if not 0.0 <= c <= 1.0:
            raise ValueError(f"置信度 {c} 超出 [0,1] 范围")

    buckets: list[list[tuple[bool, float]]] = [[] for _ in range(n_bins)]
    for correct, conf in zip(y_true, confidences):
        idx = min(int(conf * n_bins), n_bins - 1)  # 置信度 1.0 归入最后一桶
        buckets[idx].append((correct, conf))

    result = []
    for i, bucket in enumerate(buckets):
        lo, hi = i / n_bins, (i + 1) / n_bins
        if bucket:
            mean_conf = sum(c for _, c in bucket) / len(bucket)
            acc = sum(1 for ok, _ in bucket if ok) / len(bucket)
            result.append(
                {
                    "bin_lo": lo,
                    "bin_hi": hi,
                    "count": float(len(bucket)),
                    "mean_confidence": mean_conf,
                    "accuracy": acc,
                }
            )
        else:
            result.append(
                {
                    "bin_lo": lo,
                    "bin_hi": hi,
                    "count": 0.0,
                    "mean_confidence": None,
                    "accuracy": None,
                }
            )
    return result
