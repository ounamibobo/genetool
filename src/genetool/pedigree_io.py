"""家系 JSON / CSV 读写。

JSON 支持多疾病格式：顶层可选 "diseases" 列表，成员 affected 为标量（单疾病）
或 {疾病名: 状态} 字典。CSV 除 affected 列（默认疾病）外支持 affected:<疾病名> 列。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Union

from .models import Individual, Pedigree

PathLike = Union[str, Path]

CSV_FIELDS = ["id", "sex", "affected", "is_proband", "father_id", "mother_id"]
CSV_DISEASE_PREFIX = "affected:"


def load_json(path: PathLike) -> Pedigree:
    """从 JSON 文件加载家系（兼容单疾病标量与多疾病字典两种 affected 格式）。"""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    members = {m["id"]: Individual(**m) for m in data["members"]}
    return Pedigree(
        members=members,
        name=data.get("name", ""),
        description=data.get("description", ""),
        diseases=data.get("diseases", []),
    )


def save_json(ped: Pedigree, path: PathLike) -> None:
    """保存家系为 JSON 文件。"""
    data = {
        "name": ped.name,
        "description": ped.description,
        "diseases": ped.disease_names(),
        "members": [m.model_dump(mode="json") for m in ped.members.values()],
    }
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_csv(path: PathLike) -> Pedigree:
    """从 CSV 文件加载家系。

    基础列：id,sex,is_proband,father_id,mother_id；患病状态列为
    affected（单疾病/默认疾病）或若干 affected:<疾病名> 列（多疾病）。
    """
    members: dict[str, Individual] = {}
    diseases: list[str] = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        has_base = "affected" in fieldnames
        extra = [c for c in fieldnames if c.startswith(CSV_DISEASE_PREFIX)]
        for row in reader:
            if extra:
                affected: Union[str, dict] = {}
                if has_base:
                    affected["default"] = (row.get("affected") or "unknown").strip() or "unknown"
                for col in extra:
                    name = col.split(":", 1)[1].strip()
                    affected[name] = (row.get(col) or "unknown").strip() or "unknown"
                    if name not in diseases:
                        diseases.append(name)
            else:
                affected = (row.get("affected") or "unknown").strip() or "unknown"
            members[row["id"]] = Individual(
                id=row["id"].strip(),
                sex=(row.get("sex") or "unknown").strip(),
                affected=affected,
                is_proband=(row.get("is_proband") or "").strip().lower() in ("1", "true", "yes"),
                father_id=(row.get("father_id") or "").strip() or None,
                mother_id=(row.get("mother_id") or "").strip() or None,
            )
    return Pedigree(members=members, diseases=diseases)


def save_csv(ped: Pedigree, path: PathLike) -> None:
    """保存家系为 CSV 文件。

    单疾病（default）：只写 affected 列；多疾病：每个非 default 疾病一列
    affected:<疾病名>，default 与其他疾病并存时保留 affected 列。
    """
    diseases = ped.disease_names()
    fields = [f for f in CSV_FIELDS if f != "affected"]
    if diseases == ["default"] or "default" in diseases:
        fields = CSV_FIELDS
    fields = fields + [CSV_DISEASE_PREFIX + d for d in diseases if d != "default"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for m in ped.members.values():
            row = {
                "id": m.id,
                "sex": m.sex.value,
                "is_proband": str(m.is_proband),
                "father_id": m.father_id or "",
                "mother_id": m.mother_id or "",
            }
            if "affected" in fields:
                row["affected"] = m.status("default").value
            for d in diseases:
                if d != "default":
                    row[CSV_DISEASE_PREFIX + d] = m.status(d).value
            writer.writerow(row)
