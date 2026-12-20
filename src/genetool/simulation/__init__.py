"""合成家系模拟模块：正向模拟生成带遗传模式标签的家系数据。"""
from .generator import generate_dataset, generate_pedigree

__all__ = ["generate_pedigree", "generate_dataset"]
