"""系谱图绘制冒烟测试：返回 Figure 且不抛异常。"""
from matplotlib.figure import Figure

from genetool.pedigree_io import load_json
from genetool.viz.pedigree_draw import draw_pedigree
from pathlib import Path

EXAMPLE_DIR = Path(__file__).parent.parent / "data" / "examples"


def test_draw_all_examples():
    for f in sorted(EXAMPLE_DIR.glob("*.json")):
        ped = load_json(f)
        for d in ped.disease_names():
            fig = draw_pedigree(ped.disease_view(d), title=f"{f.stem}-{d}")
            assert isinstance(fig, Figure)


def test_draw_multi_disease_overlay():
    """多疾病叠加模式：直接对多疾病家系出图，附图例。"""
    ped = load_json(EXAMPLE_DIR / "two_diseases.json")
    fig = draw_pedigree(ped, title="多疾病", diseases=ped.disease_names())
    assert isinstance(fig, Figure)
    assert fig.axes[0].get_legend() is not None
