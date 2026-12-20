"""metrics 模块单元测试：top-k 准确率、每类 precision/recall、校准分桶的已知答案用例。"""
import pytest

from genetool.metrics import calibration_bins, macro_f1, per_class_pr, topk_accuracy


class TestTopKAccuracy:
    def test_known_answer(self):
        y_true = ["AD", "AR", "XLR"]
        y_scores = [
            {"AD": 0.7, "AR": 0.2, "XLR": 0.1},   # top1 命中
            {"AD": 0.6, "AR": 0.3, "XLR": 0.1},   # top1 不中、top2 命中
            {"AD": 0.5, "AR": 0.4, "XLR": 0.1},   # top2 也不中
        ]
        assert topk_accuracy(y_true, y_scores, 1) == pytest.approx(1 / 3)
        assert topk_accuracy(y_true, y_scores, 2) == pytest.approx(2 / 3)
        assert topk_accuracy(y_true, y_scores, 3) == pytest.approx(1.0)

    def test_perfect(self):
        y_true = ["A", "B"]
        y_scores = [{"A": 1.0, "B": 0.0}, {"A": 0.1, "B": 0.9}]
        assert topk_accuracy(y_true, y_scores, 1) == 1.0

    def test_invalid_input(self):
        with pytest.raises(ValueError):
            topk_accuracy([], [], 1)
        with pytest.raises(ValueError):
            topk_accuracy(["A"], [], 1)
        with pytest.raises(ValueError):
            topk_accuracy(["A"], [{"A": 1.0}], 0)


class TestPerClassPR:
    def test_known_answer(self):
        # A: tp=1, fp=1 -> P=0.5；A 真实 2 个 -> R=0.5
        # B: tp=1, fp=1 -> P=0.5；B 真实 2 个 -> R=0.5
        y_true = ["A", "A", "B", "B"]
        y_pred = ["A", "B", "B", "A"]
        pr = per_class_pr(y_true, y_pred)
        assert pr["A"]["precision"] == pytest.approx(0.5)
        assert pr["A"]["recall"] == pytest.approx(0.5)
        assert pr["A"]["support"] == 2.0
        assert pr["B"]["precision"] == pytest.approx(0.5)
        assert pr["B"]["recall"] == pytest.approx(0.5)

    def test_perfect(self):
        y = ["A", "B", "C"]
        pr = per_class_pr(y, y)
        for m in pr.values():
            assert m["precision"] == 1.0
            assert m["recall"] == 1.0

    def test_zero_division_safe(self):
        # C 从未被预测、也从未出现：precision/recall 应为 0 而非报错
        pr = per_class_pr(["A"], ["A"])
        assert set(pr) == {"A"}

    def test_macro_f1(self):
        y_true = ["A", "A", "B", "B"]
        y_pred = ["A", "B", "B", "A"]
        # 两类 F1 均为 0.5，宏 F1 = 0.5
        assert macro_f1(y_true, y_pred) == pytest.approx(0.5)


class TestCalibrationBins:
    def test_known_answer(self):
        # 4 个样本：2 个落入 [0.5,0.75) 桶，2 个落入 [0.75,1.0] 桶
        y_true = [True, False, True, True]
        confs = [0.6, 0.7, 0.8, 1.0]
        bins = calibration_bins(y_true, confs, n_bins=4)
        assert len(bins) == 4
        assert bins[0]["count"] == 0.0 and bins[0]["accuracy"] is None
        assert bins[1]["count"] == 0.0
        # 桶 [0.5, 0.75)：置信度 0.6, 0.7，命中 1/2
        assert bins[2]["count"] == 2.0
        assert bins[2]["mean_confidence"] == pytest.approx(0.65)
        assert bins[2]["accuracy"] == pytest.approx(0.5)
        # 桶 [0.75, 1.0]：置信度 0.8, 1.0（1.0 归入最后一桶），命中 2/2
        assert bins[3]["count"] == 2.0
        assert bins[3]["mean_confidence"] == pytest.approx(0.9)
        assert bins[3]["accuracy"] == pytest.approx(1.0)

    def test_invalid_confidence(self):
        with pytest.raises(ValueError):
            calibration_bins([True], [1.5])
        with pytest.raises(ValueError):
            calibration_bins([True], [0.5], n_bins=0)
