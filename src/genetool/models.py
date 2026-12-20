"""家系数据模型与结构校验（pydantic）。

支持多疾病：Individual.affected 既可以是标量（单疾病，旧格式），也可以是
{疾病名: 状态} 字典（多疾病）。引擎只处理单疾病标量，多疾病家系需先经
Pedigree.disease_view(疾病名) 提取单疾病视图。
"""
from __future__ import annotations

from enum import Enum
from typing import Optional, Union

from pydantic import BaseModel, model_validator


class Sex(str, Enum):
    """性别。"""

    MALE = "male"
    FEMALE = "female"
    UNKNOWN = "unknown"


class AffectedStatus(str, Enum):
    """患病状态。"""

    AFFECTED = "affected"
    UNAFFECTED = "unaffected"
    UNKNOWN = "unknown"


class Individual(BaseModel):
    """家系成员。affected 为标量（单疾病）或 {疾病名: 状态} 字典（多疾病）。"""

    id: str
    sex: Sex = Sex.UNKNOWN
    affected: Union[AffectedStatus, dict[str, AffectedStatus]] = AffectedStatus.UNKNOWN
    is_proband: bool = False
    father_id: Optional[str] = None
    mother_id: Optional[str] = None

    def status(self, disease: str = "default") -> AffectedStatus:
        """某疾病的患病状态；字典形式缺少该疾病键时视为 unknown。"""
        if isinstance(self.affected, dict):
            return self.affected.get(disease, AffectedStatus.UNKNOWN)
        return self.affected


class Pedigree(BaseModel):
    """家系：成员字典 + 结构校验。diseases 为可选的多疾病声明列表。"""

    members: dict[str, Individual]
    name: str = ""
    description: str = ""
    diseases: list[str] = []

    @model_validator(mode="after")
    def _validate_structure(self) -> "Pedigree":
        # 字典键与成员 id 一致（等价于保证 id 唯一）
        for key, ind in self.members.items():
            if key != ind.id:
                raise ValueError(f"成员键 '{key}' 与 id '{ind.id}' 不一致")
        for ind in self.members.values():
            fid, mid = ind.father_id, ind.mother_id
            if (fid is None) != (mid is None):
                raise ValueError(f"成员 {ind.id}：父亲与母亲信息需同时提供或同时缺失")
            if fid is not None and fid == mid:
                raise ValueError(f"成员 {ind.id}：父亲与母亲不能为同一人")
            if fid == ind.id or mid == ind.id:
                raise ValueError(f"成员 {ind.id}：不能作为自己的父母")
            for pid, label, expect in ((fid, "父亲", Sex.MALE), (mid, "母亲", Sex.FEMALE)):
                if pid is None:
                    continue
                if pid not in self.members:
                    raise ValueError(f"成员 {ind.id}：{label} '{pid}' 不存在（悬空引用）")
                psex = self.members[pid].sex
                if psex != expect:
                    # 兼容绕过校验直接赋值为裸字符串的情况
                    psex_val = psex.value if isinstance(psex, Sex) else str(psex)
                    raise ValueError(
                        f"成员 {ind.id}：{label} '{pid}' 的性别必须为 {expect.value}，"
                        f"实际为 {psex_val}"
                    )
        # 多疾病：成员 affected 字典键必须属于已声明的疾病列表
        if self.diseases:
            declared = set(self.diseases)
            for ind in self.members.values():
                if isinstance(ind.affected, dict):
                    for d in ind.affected:
                        if d not in declared:
                            raise ValueError(
                                f"成员 {ind.id}：疾病 '{d}' 未在 diseases 中声明（现有：{self.diseases}）"
                            )
        self._check_acyclic()
        return self

    def _check_acyclic(self) -> None:
        """沿父母边做三色 DFS，检测家系环。"""
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {i: WHITE for i in self.members}

        def dfs(node: str, stack: list[str]) -> None:
            color[node] = GRAY
            for parent in (self.members[node].father_id, self.members[node].mother_id):
                if parent is None:
                    continue
                if color[parent] == GRAY:
                    raise ValueError(f"家系存在环：{' -> '.join(stack + [parent])}")
                if color[parent] == WHITE:
                    dfs(parent, stack + [parent])
            color[node] = BLACK

        for pid in self.members:
            if color[pid] == WHITE:
                dfs(pid, [pid])

    # ---- 便捷查询 ----
    def is_founder(self, pid: str) -> bool:
        """是否 founder（无父母记录）。"""
        return self.members[pid].father_id is None

    def disease_names(self) -> list[str]:
        """疾病列表：优先顶层 diseases 声明；否则从成员 affected 字典键推导
        （标量 affected 的成员贡献 'default'）。"""
        if self.diseases:
            return list(self.diseases)
        names: list[str] = []
        for m in self.members.values():
            if isinstance(m.affected, dict):
                for k in m.affected:
                    if k not in names:
                        names.append(k)
            elif "default" not in names:
                names.append("default")
        return names

    def disease_view(self, disease: str) -> "Pedigree":
        """提取单一疾病视图：每成员 affected 替换为该疾病的标量状态。

        视图是普通的单疾病 Pedigree，可直接交给推断/风险/绘图引擎。
        """
        names = self.disease_names()
        if disease not in names:
            raise ValueError(f"疾病 '{disease}' 不存在于家系中（现有：{names}）")
        members = {
            i: Individual(
                id=m.id,
                sex=m.sex,
                affected=m.status(disease),
                is_proband=m.is_proband,
                father_id=m.father_id,
                mother_id=m.mother_id,
            )
            for i, m in self.members.items()
        }
        return Pedigree(members=members, name=self.name, description=self.description)

    def founders(self) -> list[str]:
        return [i for i in self.members if self.is_founder(i)]

    def children(self, pid: str) -> list[str]:
        """某成员的全部子女 id。"""
        return [m.id for m in self.members.values() if pid in (m.father_id, m.mother_id)]

    def couples(self) -> list[tuple[str, str]]:
        """有共同子女的夫妇 (father_id, mother_id) 列表。"""
        seen: set[tuple[str, str]] = set()
        for m in self.members.values():
            if m.father_id is not None:
                seen.add((m.father_id, m.mother_id))
        return sorted(seen)

    def generations(self) -> dict[str, int]:
        """世代号：子女 = max(父母世代) + 1。

        founder 初始记为 0；其中有子女的 founder（婚入的配偶）随后提升到
        最小子女世代 - 1，与配偶同代，避免系谱图中全部堆在第 0 代。
        """
        gen: dict[str, int] = {}
        while len(gen) < len(self.members):
            progress = False
            for m in self.members.values():
                if m.id in gen:
                    continue
                if m.father_id is None:
                    gen[m.id] = 0
                    progress = True
                elif m.father_id in gen and m.mother_id in gen:
                    gen[m.id] = max(gen[m.father_id], gen[m.mother_id]) + 1
                    progress = True
            if not progress:
                raise ValueError("无法计算世代（家系可能存在环）")
        # 有子女的 founder 与其配偶同代（子女最小世代 - 1，仍先于全部子女）
        for m in self.members.values():
            if m.father_id is None:
                kids = self.children(m.id)
                if kids:
                    gen[m.id] = min(gen[c] for c in kids) - 1
        return gen
