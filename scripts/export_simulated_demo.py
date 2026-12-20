"""导出演示用合成家系数据集到 data/simulated_demo/（每种遗传模式 20 个，JSON）。

用法：.venv/Scripts/python scripts/export_simulated_demo.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from genetool.inference.likelihood import ALL_PATTERNS  # noqa: E402
from genetool.pedigree_io import save_json  # noqa: E402
from genetool.simulation import generate_pedigree  # noqa: E402

OUT_DIR = ROOT / "data" / "simulated_demo"
N_PER_PATTERN = 20
SEED = 2026


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for pattern in ALL_PATTERNS:
        for i in range(N_PER_PATTERN):
            ped = generate_pedigree(pattern, seed=SEED * 1000 + i)
            ped.name = f"合成演示家系 {pattern}-{i + 1:02d}"
            filename = f"{pattern.replace('-', '').lower()}_{i + 1:02d}.json"
            save_json(ped, OUT_DIR / filename)
        print(f"{pattern}: {N_PER_PATTERN} 个已导出")
    print(f"完成，输出目录：{OUT_DIR}")


if __name__ == "__main__":
    main()
