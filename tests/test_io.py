"""IO 读写 round-trip 测试。"""
from pathlib import Path

from genetool.pedigree_io import load_csv, load_json, save_csv, save_json

EXAMPLE_DIR = Path(__file__).parent.parent / "data" / "examples"


def _dump(ped):
    return {
        "name": ped.name,
        "description": ped.description,
        "members": {k: v.model_dump(mode="json") for k, v in ped.members.items()},
    }


def test_json_round_trip(tmp_path):
    ped = load_json(EXAMPLE_DIR / "two_diseases.json")
    out = tmp_path / "out.json"
    save_json(ped, out)
    assert _dump(load_json(out)) == _dump(ped)


def test_csv_round_trip(tmp_path):
    ped = load_json(EXAMPLE_DIR / "xlr.json")
    out = tmp_path / "out.csv"
    save_csv(ped, out)
    back = load_csv(out)
    assert {k: v.model_dump(mode="json") for k, v in back.members.items()} == {
        k: v.model_dump(mode="json") for k, v in ped.members.items()
    }


def test_load_all_examples():
    for f in sorted(EXAMPLE_DIR.glob("*.json")):
        ped = load_json(f)
        assert len(ped.members) > 0
