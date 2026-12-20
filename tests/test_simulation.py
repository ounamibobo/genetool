"""合成家系生成器测试：可复现性、校验通过、模式覆盖、有患者约束。"""
import pytest

from genetool.inference.likelihood import ALL_PATTERNS
from genetool.models import AffectedStatus, Pedigree
from genetool.simulation import generate_dataset, generate_pedigree


def test_reproducible_with_fixed_seed():
    """固定种子的生成结果完全可复现。"""
    p1 = generate_pedigree("AD", seed=123)
    p2 = generate_pedigree("AD", seed=123)
    assert p1.model_dump() == p2.model_dump()


def test_different_seeds_differ():
    p1 = generate_pedigree("AD", seed=1)
    p2 = generate_pedigree("AD", seed=2)
    assert p1.model_dump() != p2.model_dump()


@pytest.mark.parametrize("pattern", ALL_PATTERNS)
def test_each_pattern_generates_valid_pedigree(pattern):
    """每种模式均能生成通过 models 全部校验的家系，且规模、世代数在约定范围内。"""
    ped = generate_pedigree(pattern, seed=7)
    assert isinstance(ped, Pedigree)  # 构造即通过全部结构校验
    assert 4 <= len(ped.members) <= 15
    gens = ped.generations()
    assert 2 <= max(gens.values()) + 1 <= 4


@pytest.mark.parametrize("pattern", ALL_PATTERNS)
def test_at_least_one_affected(pattern):
    """有患者约束：连续生成多个家系均至少有 1 名患者。"""
    for i in range(10):
        ped = generate_pedigree(pattern, seed=100 + i)
        n_aff = sum(
            1 for m in ped.members.values() if m.affected == AffectedStatus.AFFECTED
        )
        assert n_aff >= 1


def test_missing_rate_sets_unknown():
    """missing_rate=1 时仅保留约束所需患者之外全部置 unknown 的能力：

    这里验证缺失机制生效——高缺失率下 unknown 成员显著存在。
    """
    ped = generate_pedigree("AD", seed=5, missing_rate=0.5)
    statuses = {m.affected for m in ped.members.values()}
    assert AffectedStatus.UNKNOWN in statuses


def test_invalid_pattern_rejected():
    with pytest.raises(ValueError, match="未知遗传模式"):
        generate_pedigree("NOT_A_PATTERN", seed=1)


def test_generate_dataset_labels():
    """generate_dataset 返回带标签数据集，数量与标签正确且整体可复现。"""
    ds1 = generate_dataset(["AD", "AR"], 5, seed=42)
    ds2 = generate_dataset(["AD", "AR"], 5, seed=42)
    assert len(ds1) == 10
    assert [lb for _, lb in ds1] == ["AD"] * 5 + ["AR"] * 5
    assert [p.model_dump() for p, _ in ds1] == [p.model_dump() for p, _ in ds2]
