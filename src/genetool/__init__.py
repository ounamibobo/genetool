"""genetool：遗传病类型判断与发病率预测工具（仅供教学科研演示）。"""
from .inference import PatternResult, infer_inheritance_pattern
from .models import AffectedStatus, Individual, Pedigree, Sex
from .risk.bayes import MemberRisk, OffspringRisk, member_risks, offspring_risk

__version__ = "0.1.0"
__all__ = [
    "AffectedStatus",
    "Individual",
    "MemberRisk",
    "OffspringRisk",
    "PatternResult",
    "Pedigree",
    "Sex",
    "infer_inheritance_pattern",
    "member_risks",
    "offspring_risk",
]
