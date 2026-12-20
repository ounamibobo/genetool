"""基于随机森林的遗传模式分类器（ML 基线，用于与规则+似然引擎对比）。"""
from __future__ import annotations

from typing import Any, Optional

from sklearn.ensemble import RandomForestClassifier

from .features import FEATURE_NAMES


class PatternRFClassifier:
    """随机森林模式分类器：输入特征向量 + 模式标签进行训练/预测。

    class_weight="balanced" 以应对各类样本数不均衡。
    """

    def __init__(self, n_estimators: int = 300, random_state: Optional[int] = 42):
        self.clf = RandomForestClassifier(
            n_estimators=n_estimators,
            class_weight="balanced",
            random_state=random_state,
        )
        self.feature_names = list(FEATURE_NAMES)

    def fit(self, X: list[list[float]], y: list[str]) -> "PatternRFClassifier":
        self.clf.fit(X, y)
        return self

    def predict(self, X: list[list[float]]) -> list[str]:
        return list(self.clf.predict(X))

    def predict_scores(self, X: list[list[float]]) -> list[dict[str, float]]:
        """每个样本的 {模式: 概率} 得分映射，供 top-k 与校准指标使用。"""
        probas = self.clf.predict_proba(X)
        classes = list(self.clf.classes_)
        return [
            {c: float(p) for c, p in zip(classes, row)} for row in probas
        ]

    def feature_importances(self) -> dict[str, float]:
        """特征重要性（{特征名: 重要性}，降序），供可解释性分析。"""
        imp = zip(self.feature_names, self.clf.feature_importances_)
        return dict(sorted(imp, key=lambda kv: kv[1], reverse=True))
