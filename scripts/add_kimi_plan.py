# -*- coding: utf-8 -*-
"""向成果目录下的三份 docx 中插入“Kimi Code plan 模式辅助设计与实现”相关内容。"""
import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn

DIR = r"C:\Users\lilya\Desktop\王钧晨\研究课题材料\综\成果"


def style_run(r, size=12, bold=False, font_cn="宋体"):
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font_cn)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = RGBColor(0, 0, 0)


def find_idx(doc, prefix):
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith(prefix):
            return i
    raise ValueError(f"anchor not found: {prefix}")


def insert_after(doc, anchor_prefix, text):
    idx = find_idx(doc, anchor_prefix)
    anchor = doc.paragraphs[idx]
    if idx + 1 < len(doc.paragraphs):
        new_p = doc.paragraphs[idx + 1].insert_paragraph_before("")
    else:
        new_p = doc.add_paragraph("")
    r = new_p.add_run(text)
    style_run(r)
    new_p.paragraph_format.first_line_indent = Pt(24)
    new_p.paragraph_format.line_spacing = 1.5
    return new_p


def replace_text(doc, anchor_prefix, new_text):
    idx = find_idx(doc, anchor_prefix)
    p = doc.paragraphs[idx]
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    r = p.add_run(new_text)
    style_run(r)


METHOD_ITEM = ("5. AI辅助设计开发：使用Kimi Code的计划（plan）模式辅助算法设计与实现——在编写代码前先由AI协助"
               "梳理需求、明确关键设计决策并生成完整设计文档，经确认后再按文档实现，开发过程中的重要讨论与决策均留痕存档。")

DEV_PARA = ("（6）AI辅助的开发流程。本课题的算法设计全程借助Kimi Code的计划（plan）模式完成。具体做法是：在编写任何代码"
            "之前先进入计划模式，由AI协助梳理需求并提出四个关键设计决策点——输入数据类型（采用家系/系谱数据，可解释且无需"
            "真实测序数据）、疾病范围（限定单基因孟德尔遗传病六种模式，有教科书标准答案可对拍验证）、技术栈（Python 3.12"
            " + pydantic + matplotlib + Streamlit + pytest）、交付程度（演示级：核心算法+示例+界面+测试评估）；"
            "决策确定后生成完整的设计文档（含总体架构、各模块设计、算法数学说明、测试与验证方案、已知限制），经确认后再严格"
            "按设计文档实现。开发过程中的重要讨论与决策均记录存档，后续功能迭代（多疾病支持、初筛问卷等）同样遵循"
            "“先规划、后实现”的方式：先形成升级规划文档，再逐期实施。这种方式保证了系统架构清晰、各模块职责明确、"
            "每一步修改都有据可查，初版实现即达到33项自动化测试全部通过、六种模式教科书家系判断全部正确。")

SUMMARY_PARA = ("在开发方式上，本课题全程采用Kimi Code计划模式辅助设计与实现。“先规划、后实现”的工作方式显著降低了返工"
                "成本，设计文档与讨论记录也成为课题档案的有机组成部分，体现了AI工具对中学生科研训练的实际价值。")

KAITI_METHOD_ITEM = ("5. AI辅助设计开发法：使用Kimi Code的计划（plan）模式辅助算法设计——在编写代码前，先由AI协助梳理"
                     "需求、明确关键设计决策（输入数据类型、疾病范围、技术栈、交付程度），形成完整设计文档，经确认后再按文档"
                     "实现与验证。")

JIETI_DEV_PARA = ("开发方式：本课题全程使用Kimi Code的计划（plan）模式辅助算法设计与实现。编写代码之前先进入计划模式，"
                  "由AI协助梳理需求、明确输入数据类型、疾病范围、技术栈与交付程度四个关键设计决策，生成包含总体架构、模块设计、"
                  "算法数学说明与测试验证方案的完整设计文档，经确认后再按文档实现；开发过程中的重要讨论与决策均记录存档，"
                  "后续功能迭代同样遵循“先规划、后实现”的方式。初版实现即达到33项自动化测试全部通过、六种模式教科书家系"
                  "判断全部正确。")

JIETI_XINDE_PARA = ("此外，本次研究也是我学习使用AI编程工具的过程。通过Kimi Code的计划模式，我体会到“先规划、后实现”的"
                    "价值：设计文档让算法结构在动手之前就清晰可见，讨论记录让每一次重要决策都有据可查。AI显著提升了开发效率，"
                    "但算法的正确性最终仍需依靠教科书对拍与自动化测试来保证——工具越强大，验证越不能省略。")


def edit_lunwen():
    path = os.path.join(DIR, "论文.docx")
    doc = Document(path)
    insert_after(doc, "4. 合成数据模拟实验", METHOD_ITEM)
    insert_after(doc, "（5）前置初筛模块", DEV_PARA)
    insert_after(doc, "本研究完成了从文献调研", SUMMARY_PARA)
    doc.save(path)
    return path


def edit_kaiti():
    path = os.path.join(DIR, "开题报告.docx")
    doc = Document(path)
    insert_after(doc, "4. 合成数据模拟实验", KAITI_METHOD_ITEM)
    replace_text(doc, "技术路线：",
                 "技术路线：需求分析与文献调研 → 总体方案设计（使用Kimi Code计划模式形成设计文档）→ 家系数据模型设计 → "
                 "模式判断与风险计算核心算法实现 → 系谱图可视化与Web界面开发 → 典型家系对拍验证与合成数据规模实验 → "
                 "总结撰写论文。")
    doc.save(path)
    return path


def edit_jieti():
    path = os.path.join(DIR, "结题报告.docx")
    doc = Document(path)
    insert_after(doc, "研究方案（技术路线）", JIETI_DEV_PARA)
    insert_after(doc, "研究中最大的困难是风险计算引擎的调试", JIETI_XINDE_PARA)
    doc.save(path)
    return path


if __name__ == "__main__":
    for p in (edit_lunwen(), edit_kaiti(), edit_jieti()):
        print("updated:", p)
