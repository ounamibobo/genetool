# -*- coding: utf-8 -*-
"""生成《引用文献概括》Word 文档：汇总开题报告、论文、结题报告中引用的全部文献。"""
import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

OUT_DIR = r"D:\kt\【课题呈现】\综\成果"
OUT = os.path.join(OUT_DIR, "引用文献概括.docx")

# (编号, 文献条目, 概括, 与本课题的关系, 引用于)
REFS = [
    (1,
     "Elston R C, Stewart J. A general model for the genetic analysis of pedigree data[J]. Human Heredity, 1971, 21(6): 523-542.",
     "系谱分析领域的奠基性文献。首次提出用于家系数据遗传分析的通用模型（后被称为 Elston-Stewart peeling 算法），"
     "通过在家系树上递归“剥离”计算，使大家系在多位点模型下的似然计算在计算上首次可行，奠定了现代连锁分析与"
     "家系风险计算的算法基础。",
     "本课题似然通道的基因型枚举与似然计算思想即源于此；文中同时指出其指数复杂度限制，这是本工具将家系规模限制在"
     "15 人以内、并在展望中提出引入因子图/变量消元的直接原因。",
     "论文、开题报告、结题报告"),
    (2,
     "Murphy E A, Mutalik G S. The application of Bayesian methods in genetic counselling[J]. Human Heredity, 1969, 19(2): 126-151.",
     "首次系统地将贝叶斯方法引入遗传咨询，建立了“先验概率 + 家系新信息（如已生育正常子女）→ 后验概率”的再发风险"
     "评估范式，使携带者概率与再发风险可以随家系证据的积累而动态更新，成为此后遗传咨询风险计算的标准方法。",
     "本课题风险引擎的贝叶斯后验框架即遵循该范式；论文中血友病家系携带者后验 1/17、下一胎儿子风险 1/34 的经典对拍"
     "案例正是贝叶斯更新的标准例题。",
     "论文、开题报告、结题报告"),
    (3,
     "Hardy G H. Mendelian proportions in a mixed population[J]. Science, 1908, 28(706): 49-50.",
     "群体遗传学的开山之作。证明了在随机交配的理想群体中，等位基因频率 p、q 与基因型频率 p²、2pq、q² 保持稳定"
     "（Hardy-Weinberg 平衡），为群体水平上致病等位基因频率与携带者频率的估算提供了理论基石。",
     "本课题用其为家系中的 founder（婚入成员）与外系配偶构造基因型先验：由群体发病率反推等位基因频率 q，"
     "携带者频率按 2pq 计算。",
     "论文"),
    (4,
     "Thompson M W, McInnes R R, Willard H F. Thompson & Thompson Genetics in Medicine[M]. 8th ed. Philadelphia: Elsevier, 2016.",
     "国际通行的医学遗传学权威教材，系统阐述单基因遗传病的六种孟德尔遗传模式、系谱分析规范（标准系谱图符号）、"
     "贝叶斯风险计算与遗传咨询流程，配有大量典型家系例题与标准答案。",
     "本课题六种遗传模式的判别要点、系谱图绘制规范与多个对拍用例（如血友病家系）均取自该教材体系，"
     "是工具“可与教科书答案对拍”的基准来源。",
     "论文、开题报告、结题报告"),
    (5,
     "Amberger J S, Bocchini C A, Scott A F, et al. OMIM.org: leveraging knowledge across phenotype-gene relationships[J]. Nucleic Acids Research, 2019, 47(D1): D1038-D1043.",
     "介绍在线人类孟德尔遗传数据库（OMIM）的建设进展。OMIM 系统收录了单基因病的表型描述、致病基因及表型-基因"
     "对应关系，是单基因遗传病知识最权威的公共资源，收录病种已逾七千种。",
     "论文引言中“单基因遗传病已发现超过7000种”的数据来源；也是本课题展望中“接入 OMIM 注释的变异致病性信息”"
     "这一二期扩展方向所依托的数据基础。",
     "论文"),
    (6,
     "Landrum M J, Lee J M, Benson M, et al. ClinVar: improving access to variant interpretations and supporting evidence[J]. Nucleic Acids Research, 2018, 46(D1): D1062-D1067.",
     "介绍 NCBI 的 ClinVar 数据库——收录人类基因变异与表型/疾病关系的公共档案库，汇总各实验室提交的变异致病性"
     "解读及其证据，是临床变异解读的核心基础设施。",
     "本课题展望中“接入 ClinVar 注释的变异致病性预测模块”的依据；当前版本不依赖测序数据，ClinVar 是未来接入真实"
     "基因数据时的主要信息源。",
     "论文"),
    (7,
     "Lange K. Mathematical and Statistical Methods for Genetic Analysis[M]. 2nd ed. New York: Springer, 2002.",
     "遗传分析数学与统计方法的经典专著，在 Elston-Stewart 算法基础上系统发展了因子图、变量消元、MCMC 等家系"
     "似然计算的改进方法，并给出了严格的概率论处理。",
     "为本课题似然计算提供数学方法论支撑；其变量消元与近似推断方法是本工具突破 15 人家系规模限制的三期扩展方向。",
     "论文、结题报告"),
    (8,
     "傅松滨. 医学生物学[M]. 9版. 北京: 人民卫生出版社, 2018.",
     "国内医学院校主流教材，涵盖遗传的分子与细胞基础、单基因与多基因遗传病、群体遗传学等内容，"
     "对 Hardy-Weinberg 平衡及我国常见遗传病流行情况有结合教学实际的阐述。",
     "为本课题群体遗传学先验的设定（发病率反推等位基因频率、携带率估算）提供中文教材依据。",
     "论文、结题报告"),
    (9,
     "左伋. 医学遗传学[M]. 7版. 北京: 人民卫生出版社, 2018.",
     "国内医学遗传学权威教材，系统讲解六种单基因遗传模式的系谱特征、再发风险计算与遗传咨询原则，"
     "附有大量符合我国教学体系的典型家系案例。",
     "本课题规则通道各模式判别规则（如 X 连锁隐性的“患者几乎全为男性”“无父传子”）的主要归纳来源，"
     "示例家系的构造也参照了该教材的典型系谱。",
     "论文、开题报告、结题报告"),
    (10,
     "Hwang E E, et al. Deep learning detection of retinitis pigmentosa inheritance forms through synthetic data expansion of a rare disease dataset[J]. Translational Vision Science & Technology, 2025.",
     "首个用深度学习判断遗传方式的代表性工作（RP-ViT）：以视觉 Transformer 分析视网膜色素变性患者的眼底照片，"
     "并借助 VAE 生成合成数据扩增罕见病小样本。在仅 132 张照片上达到约 0.79 的 AUC，且模型决策不可解释。",
     "从反面印证了本课题技术路线的价值：在数据稀缺的罕见病/家系场景，深度模型优势无从发挥且不可解释，"
     "而可解释的规则+贝叶斯符号引擎更适合；其“用领域模型生成合成数据”的思路被本课题借鉴用于合成家系模拟器。",
     "论文、开题报告、结题报告"),
    (11,
     "Ficorella L, et al. Adapting the BOADICEA breast and ovarian cancer risk models for the ethnically diverse UK population[J]. British Journal of Cancer, 2025.",
     "对乳腺癌/卵巢癌家系风险金标准模型 BOADICEA 的最新更新：针对英国多族裔人群完成模型适配与校准，"
     "提升了风险预测在不同族裔中的公平性与准确性。BOADICEA 依赖完整家族史采集与前瞻队列校准，仅覆盖特定癌种。",
     "论文相关工作中“家系贝叶斯风险模型”路线的对标对象：本工具与其“家系→贝叶斯风险→Web”的架构同构，"
     "但面向通用六模式教学场景、免测序、轻量可解释，与其临床专科定位形成互补。",
     "论文"),
    (12,
     "Carver T, et al. CanRisk Tool—a web interface for the prediction of breast and ovarian cancer risk[J]. Cancer Epidemiology, Biomarkers & Prevention, 2021, 30(3): 469-473.",
     "介绍 BOADICEA 模型的 Web 接口 CanRisk：供临床医生在线录入家系与风险因素、计算乳腺癌/卵巢癌患病风险，"
     "是家系风险模型工程化、界面化的成熟范本。",
     "本课题 Web 界面（家系录入→模式判断→风险计算）的直接参照；对比之下，CanRisk 依赖详细临床信息且限于特定癌种，"
     "本工具仅需家系表型即可工作，面向教学与基层。",
     "论文、开题报告、结题报告"),
    (13,
     "Alsentzer E, et al. Few shot learning for phenotype-driven diagnosis of patients with rare genetic diseases[J]. npj Digital Medicine, 2025, 8: 380.",
     "表型驱动罕见病智能诊断的代表工作（AMELIE）：利用标准化的人类表型本体（HPO）术语，以小样本学习匹配患者的"
     "表型组合与候选致病基因/疾病，在罕见病辅助诊断上取得较好效果，但通常需要配合基因测序数据。",
     "代表“病种诊断”路线，与本课题“家系遗传模式判断+再发风险量化”的任务定位不同；其 HPO 表型匹配思路被列为"
     "本工具三期扩展方向之一。",
     "论文"),
    (14,
     "Hsieh T C, et al. GestaltMatcher facilitates rare disease matching using facial phenotype descriptors[J]. Nature Genetics, 2022, 54: 349-357.",
     "利用深度学习从患者面部照片提取特征描述子，在“面部表型空间”中匹配相似罕见病患者，辅助具有面部特征的"
     "遗传性罕见病的诊断，发表于 Nature Genetics。",
     "同属表型驱动的罕见病 AI 诊断路线（以影像为输入），用于论文相关工作对比：本工具不依赖影像与测序数据，"
     "聚焦可解释的家系层面分析。",
     "论文"),
    (15,
     "Ramaswamy M, et al. Leveraging machine learning for risk assessment and prediction of inheriting genetic disorders[J]. 2025.",
     "探讨将机器学习方法用于遗传病遗传风险评估与预测的近期研究，总结了特征工程、常用分类器及其在遗传病风险"
     "预测中的应用前景与局限。",
     "为本课题设置随机森林机器学习基线提供方法论参照；实验中融合引擎优于该基线的结果，也说明在小家系场景下"
     "符号算法相对通用机器学习路线的优势。",
     "论文"),
]


def style_run(r, size=12, bold=False, font_cn="宋体"):
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font_cn)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = RGBColor(0, 0, 0)


def para(doc, text, indent=True, size=12, bold=False, font_cn="宋体"):
    p = doc.add_paragraph()
    r = p.add_run(text)
    style_run(r, size=size, bold=bold, font_cn=font_cn)
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5
    return p


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("引用文献概括")
    style_run(r, size=16, bold=True, font_cn="黑体")

    para(doc, "课题名称：基于家系分析的遗传病类型判断与发病率预测工具的设计与实现", indent=False)
    para(doc, "说明：本文档汇总开题报告、论文、结题报告三份材料中引用的全部文献，共15篇（三份材料的参考文献"
              "互相包含，此处取并集，编号与论文参考文献一致）。每篇文献给出内容概括及其与本课题的关系，"
              "并标注被哪些材料引用。", indent=False)
    doc.add_paragraph()

    groups = [
        ("一、经典理论与教材（遗传分析算法基础）", [1, 2, 3, 4, 7, 8, 9]),
        ("二、公共数据库资源", [5, 6]),
        ("三、近年代表性研究（相关工作对比）", [10, 11, 12, 13, 14, 15]),
    ]
    by_id = {r[0]: r for r in REFS}
    for gtitle, ids in groups:
        para(doc, gtitle, indent=False, bold=True, font_cn="黑体", size=14)
        for i in ids:
            _, entry, summary, relation, cited = by_id[i]
            para(doc, f"[{i}] {entry}", indent=False, bold=True)
            para(doc, f"内容概括：{summary}")
            para(doc, f"与本课题的关系：{relation}")
            para(doc, f"引用于：{cited}。", size=10.5)
            doc.add_paragraph()

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
