# -*- coding: utf-8 -*-
"""根据模板生成开题报告、论文、结题报告三份 docx。"""
import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

OUT = r"C:\Users\lilya\Desktop\王钧晨\研究课题材料\综"
TITLE = "基于家系分析的遗传病类型判断与发病率预测工具的设计与实现"
STUDENT = "王钧晨"
SCHOOL = "上海交通大学附属中学嘉定分校"


def base_doc():
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    return doc


def _style_run(r, font_cn="宋体", size=12, bold=False):
    r.font.name = "Times New Roman"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font_cn)
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = RGBColor(0, 0, 0)


def h(doc, text, size=14):
    p = doc.add_paragraph()
    r = p.add_run(text)
    _style_run(r, font_cn="黑体", size=size, bold=True)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(6)
    return p


def para(doc, text, indent=True, bold=False, size=12):
    p = doc.add_paragraph()
    r = p.add_run(text)
    _style_run(r, size=size, bold=bold)
    if indent:
        p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5
    return p


def center(doc, text, size=12, bold=False, font_cn="宋体"):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    _style_run(r, font_cn=font_cn, size=size, bold=bold)
    return p


def table(doc, rows, header=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            c = t.cell(i, j)
            c.text = ""
            r = c.paragraphs[0].add_run(str(cell))
            _style_run(r, size=10.5, bold=(header and i == 0))
    return t


def cover(doc, kind):
    center(doc, "上海交通大学附属中学嘉定分校", size=16, bold=True, font_cn="黑体")
    center(doc, f"学生{kind}报告书(暂行)", size=16, bold=True, font_cn="黑体")
    doc.add_paragraph()
    doc.add_paragraph()
    for label, value in [("课题名称", TITLE), ("学生姓名", STUDENT),
                         ("指导教师姓名", ""), ("所在学校", SCHOOL)]:
        p = center(doc, f"{label}：{value}", size=14)
        p.paragraph_format.space_after = Pt(10)
    center(doc, "时间：      年      月      日", size=14)
    doc.add_page_break()
    para(doc, f"课题名称：{TITLE}", indent=False, bold=True)


# ============================================================
# 一、开题报告
# ============================================================
def build_kaiti():
    doc = base_doc()
    cover(doc, "开题")

    h(doc, "一、课题来源（选题依据）")
    para(doc, "本课题由我在生物课堂学习与日常生活观察的基础上独立提出。在高中生物学课程中学习孟德尔遗传定律时，"
              "我注意到一个现实问题：单基因遗传病迄今已发现超过7000种，虽然单一病种发病率低，但综合人群发病率约为1%，"
              "是出生缺陷和儿童死亡的重要原因之一。对遗传病家系进行系谱分析、判断遗传模式并量化家庭成员的患病与再发风险，"
              "是遗传咨询的第一步，也是后续基因检测、产前诊断和生育决策的依据。")
    para(doc, "然而，这一分析过程在现实中存在三个突出矛盾：一是专业门槛高，遗传模式判断需要系统掌握孟德尔定律、"
              "X连锁遗传的交叉遗传特征、线粒体遗传的母系传递规律等知识，贝叶斯再发风险计算更是以繁琐易错著称；"
              "二是资源分布不均，遗传咨询医师集中在大城市三甲医院，基层和偏远地区群众难以获得规范服务；"
              "三是教学实践脱节，医学遗传学课程中学生对抽象的概率计算缺乏直观工具，难以将公式与真实家系对应起来。")
    para(doc, "我长期对编程与生物学交叉领域感兴趣，希望将课堂上学到的遗传学知识与程序设计能力结合起来，"
              "开发一个输入简单（只需录入家系结构与表型）、输出可解释（给出判断理由与风险数值）、"
              "算法可验证（能与教科书答案对拍）的遗传病分析工具，这就是本课题的来源。")

    h(doc, "二、课题研究的目的和意义")
    para(doc, "研究目的：设计并实现一个基于家系（系谱）数据的遗传病分析工具，以家系成员表型与亲缘关系为输入，"
              "自动判断六种孟德尔遗传模式（常染色体显性、常染色体隐性、X连锁显性、X连锁隐性、伴Y遗传、线粒体遗传），"
              "并计算家系成员的患病风险、携带者概率及夫妇后代的再发风险，同时提供标准系谱图可视化与Web交互界面。")
    para(doc, "研究意义体现在三个层面：")
    para(doc, "1. 辅助遗传咨询：为基层医务人员提供遗传模式的初步筛查与风险量化参考，缩小基层与专科之间的能力差距，"
              "帮助识别需要转诊至上级医院做基因检测的高风险家系；")
    para(doc, "2. 服务医学教育：将教科书中的孟德尔定律与贝叶斯公式转化为可交互的计算过程，学生可以修改家系结构与参数"
              "观察结果变化，实现“做中学”；")
    para(doc, "3. 支撑公众科普：以可视化系谱图和百分比风险替代抽象术语，帮助患者家庭理解“为什么会遗传”"
              "“下一胎风险有多大”等核心问题，促进优生优育知识的传播。")

    h(doc, "三、相关研究的国内外研究现状、发展水平以及存在的问题（附参考文献）")
    para(doc, "系谱分析的算法基础可追溯至Elston与Stewart于1971年提出的peeling算法，该算法首次使大家系的似然计算"
              "在计算上可行；Lange等人后续发展了因子图与变量消元等改进方法。在风险计算方面，贝叶斯方法自Murphy等人"
              "将其系统引入遗传咨询以来，已成为再发风险评估的标准范式。群体层面的携带者频率估算则基于Hardy-Weinberg"
              "平衡定律。")
    para(doc, "现有软件方面，Cyrillic、Proband等系谱绘制工具侧重绘图而缺乏风险计算；MERLIN、LINKAGE等连锁分析软件"
              "面向科研人群，学习成本高；商业遗传咨询平台则多不开源且依赖真实基因检测数据。近年的代表性研究方面："
              "BOADICEA及其Web接口CanRisk是乳腺癌/卵巢癌家系风险评估的金标准，但仅覆盖特定癌种、模型复杂，"
              "不适用于通用遗传模式的教学演示；RP-ViT尝试用视觉Transformer结合合成数据扩增判断视网膜色素变性的"
              "遗传方式，但样本量小且模型决策不可解释；AMELIE、GestaltMatcher等工作利用表型或面部特征匹配罕见病，"
              "但均以基因测序/影像数据为前提，且关注“病种诊断”而非“家系遗传模式判断与再发风险量化”。")
    para(doc, "存在的问题：面向教学场景、仅需家系表型数据、算法透明可验证的轻量级开源工具仍属空白，"
              "这正是本课题的切入点。")
    para(doc, "参考文献：", indent=False, bold=True)
    for ref in [
        "[1] Elston R C, Stewart J. A general model for the genetic analysis of pedigree data[J]. Human Heredity, 1971, 21(6): 523-542.",
        "[2] Murphy E A, Mutalik G S. The application of Bayesian methods in genetic counselling[J]. Human Heredity, 1969, 19(2): 126-151.",
        "[3] Thompson M W, McInnes R R, Willard H F. Thompson & Thompson Genetics in Medicine[M]. 8th ed. Philadelphia: Elsevier, 2016.",
        "[4] 左伋. 医学遗传学[M]. 7版. 北京: 人民卫生出版社, 2018.",
        "[5] Carver T, et al. CanRisk Tool—a web interface for the prediction of breast and ovarian cancer risk[J]. Cancer Epidemiology, Biomarkers & Prevention, 2021, 30(3): 469-473.",
        "[6] Hwang E E, et al. Deep learning detection of retinitis pigmentosa inheritance forms through synthetic data expansion of a rare disease dataset[J]. Translational Vision Science & Technology, 2025.",
    ]:
        para(doc, ref, indent=False, size=10.5)

    h(doc, "四、研究内容和拟解决的关键问题")
    para(doc, "研究内容：")
    para(doc, "1. 家系数据模型设计：定义成员、性别、表型、亲缘关系等数据结构，实现严格的一致性校验"
              "（标识唯一、父母引用存在、父亲为男性母亲为女性、家系无环等）；")
    para(doc, "2. 遗传模式判断算法：采用“启发式规则打分+贝叶斯似然后验”双通道融合算法判断六种孟德尔遗传模式，"
              "规则通道提供可解释的判别理由，似然通道提供概率严谨性；")
    para(doc, "3. 风险计算引擎：基于基因型枚举的边缘后验，计算成员患病风险、携带者概率及夫妇后代再发风险"
              "（含配偶为家系外人员的情形）；")
    para(doc, "4. 可视化与交互界面：按人类遗传学标准规范绘制系谱图，构建Web交互界面；")
    para(doc, "5. 实验验证：用教科书典型家系与经典案例对拍验证，并构建合成家系数据集开展规模实验。")
    para(doc, "拟解决的关键问题：")
    para(doc, "1. 小家系、少患者情形下判别信息量有限，如何提高遗传模式判断的准确性与置信度标定的合理性；")
    para(doc, "2. 基因型枚举的计算复杂度随家系规模指数增长，如何在保证精度的前提下控制计算规模；")
    para(doc, "3. 如何在保证算法可解释性的同时取得不逊于机器学习方法的判断性能。")

    h(doc, "五、拟采取的研究方法、技术路线")
    para(doc, "研究方法：")
    para(doc, "1. 文献研究法：查阅医学遗传学教材与系谱分析经典文献，梳理六种遗传模式的判别要点与贝叶斯风险计算范式；")
    para(doc, "2. 算法设计与实现：使用Python语言，pydantic数据校验、matplotlib可视化、Streamlit界面，模块化开发；")
    para(doc, "3. 对拍验证法：以教科书经典例题（如血友病家系携带者后验概率1/17）为基准，断言容差1e-6精确验证；")
    para(doc, "4. 合成数据模拟实验：实现正向家系模拟器生成各模式家系，开展规模化对比实验（以随机森林为机器学习基线）。")
    para(doc, "技术路线：需求分析与文献调研 → 家系数据模型设计 → 模式判断与风险计算核心算法实现 → "
              "系谱图可视化与Web界面开发 → 典型家系对拍验证与合成数据规模实验 → 总结撰写论文。")

    h(doc, "六、预期的研究成果和创新点")
    para(doc, "预期成果：一个可运行的开源遗传病分析工具（含Web界面、示例家系数据与自动化测试），以及一篇研究论文。")
    para(doc, "创新点：")
    para(doc, "1. 提出“规则+贝叶斯似然”双通道融合的遗传模式判断算法，兼顾可解释性与概率严谨性；")
    para(doc, "2. 工具免测序、仅输入家系表型即可工作，输出判别理由与基因型后验分布，全程透明可验证，"
              "填补面向教学的轻量级系谱分析工具空白；")
    para(doc, "3. 支持同一家系多种单基因疾病的独立分析与彩色分区系谱图叠加展示，并支持外系配偶的再发风险计算；")
    para(doc, "4. 以正向模拟合成家系数据集解决罕见病真实家系难以规模获取的评估瓶颈。")

    h(doc, "七、研究进度安排")
    table(doc, [
        ["阶段", "时间", "主要任务"],
        ["1", "2025年9月—10月", "文献调研、需求分析、总体方案设计，完成开题报告"],
        ["2", "2025年10月—12月", "家系数据模型与校验、遗传模式判断算法（规则+贝叶斯双通道）实现"],
        ["3", "2026年1月—3月", "风险计算引擎、系谱图可视化与Web界面开发"],
        ["4", "2026年3月—5月", "多疾病支持、初筛问卷模块、典型家系对拍与合成数据规模实验"],
        ["5", "2026年5月—6月", "论文撰写、测试完善、结题答辩准备"],
    ])

    h(doc, "八、指导教师对选题报告的意见")
    para(doc, "指导教师意见：", indent=False)
    for _ in range(4):
        doc.add_paragraph()
    para(doc, "签名：                     日期：", indent=False)
    doc.add_paragraph()
    para(doc, "学校委员会意见：", indent=False)
    for _ in range(4):
        doc.add_paragraph()
    para(doc, "日期：", indent=False)

    path = os.path.join(OUT, "开题报告.docx")
    doc.save(path)
    return path


# ============================================================
# 二、论文
# ============================================================
def build_lunwen():
    doc = base_doc()
    # 封面
    for _ in range(3):
        doc.add_paragraph()
    center(doc, TITLE, size=18, bold=True, font_cn="黑体")
    for _ in range(4):
        doc.add_paragraph()
    center(doc, f"作者姓名：  {STUDENT}", size=14)
    center(doc, "指导老师：  ", size=14)
    center(doc, f"所属学校：  {SCHOOL}", size=14)
    doc.add_page_break()

    # 摘要
    h(doc, "摘要")
    para(doc, "遗传病的早期识别与再发风险评估是遗传咨询和优生优育工作中的核心环节。传统遗传咨询高度依赖临床遗传医师的"
              "经验，基层医疗机构普遍缺乏相应专业人才，导致大量单基因遗传病家系无法得到及时、规范的遗传模式分析与风险"
              "量化。针对这一现实问题，本文设计并实现了一个基于家系（系谱）数据的遗传病分析工具。工具以家系成员表型与"
              "亲缘关系为输入，采用“启发式规则打分+贝叶斯似然后验”双通道融合算法判断六种孟德尔遗传模式（常染色体显性、"
              "常染色体隐性、X连锁显性、X连锁隐性、伴Y遗传、线粒体遗传），并基于基因型枚举的边缘后验计算家系成员的患病"
              "风险、携带者概率及夫妇后代的再发风险（配偶可为家系外人员，其基因型按群体先验结合表型条件化估计），同时"
              "提供标准系谱图可视化与Web交互界面。工具进一步支持同一家系携带多种单基因疾病的情形：各疾病经“单疾病视图”"
              "机制复用同一引擎独立分析，并可叠加为彩色分区系谱图；录入家系前还设有单基因病初筛问卷，帮助用户评估家系"
              "聚集是否符合单基因病特征。实验采用五个教科书式典型示例家系（覆盖六种遗传模式）进行对拍验证，遗传模式判断"
              "的top-1准确率达到100%，风险计算结果与经典贝叶斯手工推导值完全一致（误差小于1e-6），包括血友病家系携带者"
              "后验概率恰为1/17的经典案例。进一步地，本文构建了正向模拟的合成家系数据集（六种模式各200个、共1200个家系）"
              "开展规模实验，融合引擎在合成测试集上的top-1/top-2准确率为55.4%/82.5%，优于随机森林机器学习基线"
              "（50.8%/77.5%）。结果表明，该工具能够准确、可解释地完成遗传病类型判断与发病率预测，对辅助基层遗传咨询、"
              "医学遗传学教学与科普均具有现实意义。")
    para(doc, "关键词：遗传病；系谱分析；孟德尔遗传；贝叶斯推断；再发风险", indent=False, bold=True)
    doc.add_page_break()

    # 目录
    h(doc, "目录")
    for line in [
        "摘要", "1 绪论", "  1.1 课题来源", "  1.2 研究目的", "  1.3 研究方法",
        "2 研究过程", "  2.1 系统设计（实验设计）", "  2.2 实验与数据分析", "  2.3 结论",
        "3 总结", "  3.1 研究总结", "  3.2 反思", "  3.3 应用与展望", "参考文献", "附录",
    ]:
        para(doc, line, indent=False)
    doc.add_page_break()

    # 1 绪论
    h(doc, "1 绪论", size=16)
    h(doc, "1.1 课题来源")
    para(doc, "本课题源于我在生物课堂学习孟德尔遗传定律时的思考与对现实问题的观察。单基因遗传病迄今已发现超过7000种，"
              "综合人群发病率约为1%，是出生缺陷和儿童死亡的重要原因之一。对遗传病家系进行系谱分析、判断遗传模式并量化"
              "患病与再发风险，是遗传咨询的第一步。然而这一过程专业门槛高、优质咨询资源集中在大城市三甲医院、"
              "医学教学中学生又缺乏直观工具，开发一个输入简单、输出可解释、算法可验证的遗传病分析工具具有明确的现实需求。")
    h(doc, "1.2 研究目的")
    para(doc, "本研究旨在设计并实现一个基于家系数据的遗传病类型判断与发病率预测工具：用户只需录入家系结构与表型，"
              "工具即可判断六种孟德尔遗传模式并给出判别理由，精确计算成员患病风险、携带者概率与后代再发风险，"
              "并以标准系谱图直观展示。工具同时支持同一家系多种单基因疾病的分析，并以前置初筛问卷引导非专业用户。")
    h(doc, "1.3 研究方法")
    para(doc, "1. 文献研究法：查阅医学遗传学教材与系谱分析经典文献（Elston-Stewart算法、贝叶斯遗传咨询方法、"
              "Hardy-Weinberg平衡等），梳理六种遗传模式的判别要点；")
    para(doc, "2. 算法设计与实现：以Python实现“启发式规则打分+贝叶斯似然后验”双通道融合判断算法与基因型枚举风险"
              "计算引擎，配套pydantic数据校验、matplotlib系谱图与Streamlit Web界面；")
    para(doc, "3. 对拍验证法：以教科书经典例题（如血友病家系携带者后验1/17）为基准精确验证，断言容差1e-6；")
    para(doc, "4. 合成数据模拟实验：实现正向家系模拟器，生成六种模式共1200个合成家系，与随机森林机器学习基线对比评估。")

    # 2 研究过程
    h(doc, "2 研究过程", size=16)
    h(doc, "2.1 系统设计（实验设计）")
    para(doc, "（1）总体架构。系统采用四层架构：数据层基于pydantic的家系数据模型，负责一致性校验（标识唯一、"
              "父母引用存在、父亲为男性母亲为女性、基于三色深度优先搜索的家系环检测等）；算法层包括单基因病初筛问卷引擎、"
              "遗传模式推断引擎与贝叶斯风险计算引擎；应用层负责分析流程编排；界面层为Streamlit Web应用，"
              "提供初筛问卷、家系录入、模式判断、风险计算与系谱图展示功能页。")
    para(doc, "（2）遗传模式判断：双通道融合。规则通道将遗传医师的系谱判别经验形式化为六组启发式规则，"
              "例如常染色体显性模式的“男女均有患者”“连续多代出现”“存在父传子”，X连锁隐性模式的“患者几乎全为男性”"
              "“无父传子”等，命中加减分并记录中文理由。似然通道对每种候选模式M枚举家系全部基因型赋值组合G，"
              "计算家系表型Φ的似然 L(M)=P(Φ|M)=Σ_G P(Φ|G,M)·P(G|M)，再作贝叶斯归一化得到各模式后验。"
              "两通道按权重0.4:0.6融合，输出按置信度降序的模式列表。")
    para(doc, "（3）风险计算。复用似然通道的基因型枚举框架，对联合后验 P(G|Φ,M)=P(Φ|G,M)·P(G|M)/P(Φ,M) 边缘化，"
              "得到任意成员的基因型后验，进而计算患病风险 R=Σ_g P(G_i=g|Φ,M)·f(g)（f为外显率）、携带者概率与夫妇后代"
              "再发风险；配偶可为家系外人员，其基因型按Hardy-Weinberg群体先验结合表型条件化估计，并假设与家系独立。")
    para(doc, "（4）多疾病支持与可视化。成员患病状态支持以疾病名为键的字典，模型提供“单疾病视图”机制将多疾病家系投影为"
              "单疾病家系复用同一引擎；系谱图遵循人类遗传学标准绘图规范（方形男性、圆形女性、实心为患者、箭头指示先证者），"
              "多疾病家系以彩色分区图叠加展示（每种疾病一种颜色，成员符号按疾病分区着色并附图例）。")
    para(doc, "（5）前置初筛模块。录入家系前，10题初筛问卷按“命中加分/违背减分”评估家系聚集是否符合单基因病特征，"
              "输出高/中/低三级可能性与理由，并设保护性规则（无血亲聚集时结论封顶为“低”），声明结果不构成医学诊断。")

    h(doc, "2.2 实验与数据分析")
    para(doc, "（1）遗传模式判断对拍实验。构造五个教科书式典型示例家系覆盖六种遗传模式（参考疾病为亨廷顿病、白化病、"
              "抗维生素D佝偻病、血友病、外耳道多毛症、Leber遗传性视神经病变），其中一个家系同时携带两种单基因病。"
              "结果如表1所示，六个判定实例top-1全部正确，且正确模式置信度与次优模式拉开明显差距；"
              "双疾病家系经单疾病视图分离后两种模式均被准确判出。", indent=True)
    table(doc, [
        ["示例家系（疾病）", "期望模式", "top-1判断", "置信度", "是否正确"],
        ["双疾病家系（甲病，类亨廷顿病）", "常染色体显性", "AD", "82.0%", "✓"],
        ["双疾病家系（乙病，类白化病）", "常染色体隐性", "AR", "75.0%", "✓"],
        ["类抗维生素D佝偻病家系", "X连锁显性", "XLD", "62.4%", "✓"],
        ["类血友病家系", "X连锁隐性", "XLR", "71.8%", "✓"],
        ["外耳道多毛症样家系", "伴Y遗传", "Y-linked", "73.5%", "✓"],
        ["类Leber视神经病变家系", "线粒体遗传", "mitochondrial", "71.6%", "✓"],
    ])
    para(doc, "表1 典型家系的模式判断结果", indent=False, size=10.5)
    para(doc, "（2）风险计算精度对拍实验。以经典教科书答案为基准（断言容差1e-6）：双亲均为携带者时常染色体隐性病后代"
              "患病风险恰为25%；携带者母亲与正常父亲的X连锁隐性家系中儿子患病风险恰为50%、女儿为0；血友病家系中表型正常"
              "女性生育正常儿子后携带者后验恰为1/17、下一胎儿子患病风险恰为1/34，与教材手工推导完全一致。双疾病家系中"
              "还正确输出“双亲表型正常但必为携带者（后验100%）”“正常同胞携带者概率2/3”等经典结论。")
    para(doc, "（3）合成家系规模实验。实现正向模拟器：随机生成2—4代、4—15人的家系结构，founder基因型按Hardy-Weinberg"
              "先验抽样（q=0.01），非founder按孟德尔传递，外显率1.0，拒绝采样保证至少1名患者。六种模式各200个共1200个家系，"
              "按8:2分层划分训练/测试集。融合引擎与随机森林基线（17维结构特征、300棵树）在240个测试家系上的结果如表2。")
    table(doc, [
        ["引擎", "top-1准确率", "top-2准确率", "宏F1"],
        ["规则+似然融合引擎", "55.4%", "82.5%", "53.5%"],
        ["随机森林基线", "50.8%", "77.5%", "50.8%"],
    ])
    para(doc, "表2 合成家系测试集（240个）上两个引擎的模式判断性能", indent=False, size=10.5)
    para(doc, "分析：55.4%的top-1准确率低于教科书家系上的100%，因为教科书家系是刻意构造的典型家系，而随机合成的小家系"
              "（平均不足10人、患者常仅1—2人）判别信息量天然有限——例如线粒体小家系若患者恰好全为男性，其表型结构与X连锁"
              "隐性几乎不可区分，这正是最大混淆对的成因。融合引擎仍稳定优于随机森林基线，且top-2准确率达82.5%，"
              "表明信息不足时引擎能将正确模式收敛到前两位候选，配合可解释判别理由仍具参考价值。随机森林特征重要性显示"
              "患者占比、家系规模、“双亲正常却有患儿”等最具判别力，与规则引擎的人工经验一致，从侧面验证了规则设计的合理性。")
    para(doc, "（4）工程验证。全部86项自动化测试通过，覆盖数据模型正反用例、六种模式判断对拍、风险数值对拍、IO往返一致性、"
              "多疾病视图、外系配偶再发风险解析解对拍、初筛问卷分级与保护性规则等；Web界面端到端流程无报错。")

    h(doc, "2.3 结论")
    para(doc, "本研究得到以下结论：")
    para(doc, "1. “规则+贝叶斯似然”双通道融合算法在覆盖六种遗传模式的典型家系上判断准确率100%，风险数值与教科书经典"
              "答案完全一致（误差<1e-6），将经典遗传学理论形式化为透明、可验证的算法工具是可行的；")
    para(doc, "2. 在小家系、少患者的一般情形下，融合引擎（top-1 55.4%、top-2 82.5%）稳定优于随机森林机器学习基线"
              "（50.8%/77.5%），且提供判别理由，综合可用性更优；")
    para(doc, "3. “单疾病视图”机制使多疾病家系的独立分析与彩色分区叠加展示得以实现，前置初筛问卷可有效引导非专业用户；")
    para(doc, "4. 正向模拟合成数据是解决罕见病真实家系难以规模获取这一评估瓶颈的可行路径。")

    # 3 总结
    h(doc, "3 总结", size=16)
    h(doc, "3.1 研究总结")
    para(doc, "本研究完成了从文献调研、算法设计、系统实现到实验验证的完整过程。最终实现了一个基于家系分析的遗传病类型"
              "判断与发病率预测工具：以“规则+贝叶斯似然”双通道融合算法判断六种孟德尔遗传模式，以基因型枚举边缘后验精确"
              "计算患病与再发风险（含外系配偶情形），支持同一家系多种单基因疾病的独立分析与彩色分区系谱图叠加展示，"
              "并以前置初筛问卷引导非专业用户。工具配套五个示例家系与86项自动化测试，代码开源、结果可复现。")
    h(doc, "3.2 反思")
    para(doc, "研究存在的不足：其一，风险引擎采用基因型全枚举，计算复杂度随家系规模指数增长，当前限制家系不超过15人，"
              "超出时需引入因子图/变量消元或MCMC近似推断；其二，外显率与新生突变率为全局参数，尚未支持逐基因型、逐年龄的"
              "差异化外显模型；其三，输入依赖人工整理的家系表型，初筛问卷仅作可能性提示，不能替代专业评估；"
              "其四，多疾病支持基于位点间独立分配假设，未考虑连锁与上位效应，且仍限于单基因病范畴。"
              "此外，合成数据基于理想化假设，评估结论不能直接外推到真实家系。")
    h(doc, "3.3 应用与展望")
    para(doc, "本工具可用于基层遗传咨询的初步筛查与风险量化参考、医学遗传学课程的交互式教学演示，以及面向公众的优生优育"
              "科普。后续研究方向：接入ClinVar/OMIM注释的变异致病性预测模块；基于GWAS汇总统计量实现多基因风险评分（PRS）；"
              "引入年龄相关外显率曲线；以前瞻收集的真实家系队列做外部验证。需要强调的是，本工具定位为教学与科研演示系统，"
              "输出结果仅供学习参考，不构成临床诊断依据。")

    # 参考文献
    h(doc, "参考文献", size=16)
    for ref in [
        "[1] Elston R C, Stewart J. A general model for the genetic analysis of pedigree data[J]. Human Heredity, 1971, 21(6): 523-542.",
        "[2] Murphy E A, Mutalik G S. The application of Bayesian methods in genetic counselling[J]. Human Heredity, 1969, 19(2): 126-151.",
        "[3] Hardy G H. Mendelian proportions in a mixed population[J]. Science, 1908, 28(706): 49-50.",
        "[4] Thompson M W, McInnes R R, Willard H F. Thompson & Thompson Genetics in Medicine[M]. 8th ed. Philadelphia: Elsevier, 2016.",
        "[5] Amberger J S, Bocchini C A, Scott A F, et al. OMIM.org: leveraging knowledge across phenotype-gene relationships[J]. Nucleic Acids Research, 2019, 47(D1): D1038-D1043.",
        "[6] Landrum M J, Lee J M, Benson M, et al. ClinVar: improving access to variant interpretations and supporting evidence[J]. Nucleic Acids Research, 2018, 46(D1): D1062-D1067.",
        "[7] Lange K. Mathematical and Statistical Methods for Genetic Analysis[M]. 2nd ed. New York: Springer, 2002.",
        "[8] 傅松滨. 医学生物学[M]. 9版. 北京: 人民卫生出版社, 2018.",
        "[9] 左伋. 医学遗传学[M]. 7版. 北京: 人民卫生出版社, 2018.",
        "[10] Hwang E E, et al. Deep learning detection of retinitis pigmentosa inheritance forms through synthetic data expansion of a rare disease dataset[J]. Translational Vision Science & Technology, 2025.",
        "[11] Ficorella L, et al. Adapting the BOADICEA breast and ovarian cancer risk models for the ethnically diverse UK population[J]. British Journal of Cancer, 2025.",
        "[12] Carver T, et al. CanRisk Tool—a web interface for the prediction of breast and ovarian cancer risk[J]. Cancer Epidemiology, Biomarkers & Prevention, 2021, 30(3): 469-473.",
        "[13] Alsentzer E, et al. Few shot learning for phenotype-driven diagnosis of patients with rare genetic diseases[J]. npj Digital Medicine, 2025, 8: 380.",
        "[14] Hsieh T C, et al. GestaltMatcher facilitates rare disease matching using facial phenotype descriptors[J]. Nature Genetics, 2022, 54: 349-357.",
        "[15] Ramaswamy M, et al. Leveraging machine learning for risk assessment and prediction of inheriting genetic disorders[J]. 2025.",
    ]:
        para(doc, ref, indent=False, size=10.5)

    # 附录
    h(doc, "附录", size=16)
    para(doc, "附1 工具运行方式：在项目根目录执行 .venv/Scripts/python -m streamlit run app/streamlit_app.py，"
              "浏览器访问 http://localhost:8501 即可使用。", indent=False)
    para(doc, "附2 家系数据格式示例（JSON，多疾病家系）：", indent=False)
    para(doc, '{"members": [{"id": "I-1", "sex": "male", "affected": {"甲病": true, "乙病": false}}, ...], '
              '"diseases": ["甲病", "乙病"]}', indent=False, size=10.5)
    para(doc, "附3 系谱图示例：方形表示男性、圆形表示女性、实心填充表示患者、箭头指示先证者；多疾病家系以彩色分区图展示，"
              "每种疾病对应一种颜色并附图例。", indent=False)

    path = os.path.join(OUT, "论文.docx")
    doc.save(path)
    return path


# ============================================================
# 三、结题报告
# ============================================================
def build_jieti():
    doc = base_doc()
    cover(doc, "结题")

    h(doc, "一、课题研究内容（或研究方案）")
    para(doc, "本课题研究内容为：设计并实现一个基于家系（系谱）数据的遗传病分析工具。具体包括五个部分：")
    para(doc, "1. 家系数据模型：定义成员、性别、表型、亲缘关系的数据结构，实现标识唯一、父母引用存在、性别角色合法、"
              "家系无环等严格校验；支持成员同时携带多种单基因疾病（多组单基因位点）。")
    para(doc, "2. 遗传模式判断算法：采用“启发式规则打分+贝叶斯似然后验”双通道融合算法，判断常染色体显性、常染色体隐性、"
              "X连锁显性、X连锁隐性、伴Y遗传、线粒体遗传六种孟德尔遗传模式，并输出可解释的判别理由。")
    para(doc, "3. 风险计算引擎：基于基因型枚举的边缘后验，计算家系成员患病风险、携带者概率及夫妇后代再发风险；"
              "配偶可为家系外人员（外系患病/外系不患病），其基因型按Hardy-Weinberg群体先验结合表型条件化估计。")
    para(doc, "4. 可视化与交互界面：按人类遗传学标准规范绘制系谱图，多疾病家系以彩色分区图叠加展示；"
              "以Streamlit构建Web界面，并提供录入前的单基因病初筛问卷。")
    para(doc, "5. 实验验证：以教科书典型家系和经典案例对拍验证，并实现正向模拟器生成六种模式共1200个合成家系，"
              "与随机森林机器学习基线开展规模对比实验。")
    para(doc, "研究方案（技术路线）：文献调研与需求分析 → 家系数据模型设计 → 核心算法（模式判断+风险计算）实现 → "
              "系谱图可视化与Web界面开发 → 对拍验证与合成数据规模实验 → 总结撰写论文。")

    h(doc, "二、课题研究取得的主要研究结果与结论")
    para(doc, "1. 完成了可运行的遗传病分析工具“genetool”：包含数据模型、模式判断、风险计算、系谱图可视化、初筛问卷、"
              "Web界面等完整模块，配套5个示例家系（覆盖六种遗传模式，含一个双疾病家系）与86项自动化测试（全部通过）。")
    para(doc, "2. 遗传模式判断准确可解释：在覆盖六种模式的教科书式典型家系上，top-1判断准确率100%（6/6），"
              "且正确模式置信度与次优模式差距明显；每个判断均输出与遗传医师分析话术一致的判别理由。")
    para(doc, "3. 风险计算精确可验证：与教科书经典贝叶斯手工推导完全一致（误差小于1e-6），包括血友病家系携带者后验概率"
              "恰为1/17、下一胎儿子患病风险恰为1/34，双亲携带者后代患病风险恰为25%等经典案例；外系配偶再发风险的"
              "解析解对拍同样通过。")
    para(doc, "4. 规模实验验证算法有效性：在1200个合成家系（240个测试家系）上，融合引擎top-1/top-2准确率为55.4%/82.5%，"
              "优于随机森林基线（50.8%/77.5%）；混淆分析表明误差主要来自小家系表型结构本身的不可区分性，而非算法缺陷。")
    para(doc, "5. 研究结论：将经典遗传学理论形式化为透明、可验证的算法工具是可行的；在小家系典型教学场景中，"
              "可解释的符号算法优于机器学习基线，综合可用性更高；此类工具在促进优质遗传咨询资源下沉、提升医学教育质量"
              "方面具有积极意义。")

    h(doc, "三、课题特色或创新点")
    para(doc, "1. 提出“规则+贝叶斯似然”双通道融合的遗传模式判断算法，规则通道提供可解释性、似然通道提供概率严谨性，"
              "二者互补，性能优于随机森林机器学习基线。")
    para(doc, "2. 工具免测序、仅输入家系表型即可工作，输出判别理由与基因型后验分布，算法透明可与教科书答案精确对拍，"
              "填补了面向教学与基层的轻量级系谱分析工具空白。")
    para(doc, "3. 以“单疾病视图”机制支持同一家系多种单基因疾病的独立分析，并以彩色分区系谱图叠加展示；"
              "支持外系配偶的再发风险直接计算。")
    para(doc, "4. 设计前置初筛问卷引导非专业用户判断家系是否符合单基因病特征，并设保护性规则防止误导。")
    para(doc, "5. 实现正向家系模拟器生成合成数据集，为罕见病小样本场景下的算法评估提供了可行路径。")

    h(doc, "四、参考文献")
    for ref in [
        "[1] Elston R C, Stewart J. A general model for the genetic analysis of pedigree data[J]. Human Heredity, 1971, 21(6): 523-542.",
        "[2] Murphy E A, Mutalik G S. The application of Bayesian methods in genetic counselling[J]. Human Heredity, 1969, 19(2): 126-151.",
        "[3] Thompson M W, McInnes R R, Willard H F. Thompson & Thompson Genetics in Medicine[M]. 8th ed. Philadelphia: Elsevier, 2016.",
        "[4] 左伋. 医学遗传学[M]. 7版. 北京: 人民卫生出版社, 2018.",
        "[5] 傅松滨. 医学生物学[M]. 9版. 北京: 人民卫生出版社, 2018.",
        "[6] Carver T, et al. CanRisk Tool—a web interface for the prediction of breast and ovarian cancer risk[J]. Cancer Epidemiology, Biomarkers & Prevention, 2021, 30(3): 469-473.",
        "[7] Hwang E E, et al. Deep learning detection of retinitis pigmentosa inheritance forms through synthetic data expansion of a rare disease dataset[J]. Translational Vision Science & Technology, 2025.",
        "[8] Lange K. Mathematical and Statistical Methods for Genetic Analysis[M]. 2nd ed. New York: Springer, 2002.",
    ]:
        para(doc, ref, indent=False, size=10.5)

    h(doc, "五、项目研究后的心得体会及收获")
    para(doc, "通过本次研究，我最大的收获是真切体会到了“把课堂知识变成解决实际问题的工具”这一过程的价值与艰辛。"
              "最初我以为把孟德尔定律写成程序只是几条判断语句的事，真正动手后才发现：现实家系远没有教科书家系那么“标准”——"
              "小家系中几种遗传模式的表型结构可能几乎无法区分，这促使我引入贝叶斯似然通道与规则打分融合，"
              "并学会用合成数据规模实验去诚实度量算法的能力边界，而不是只展示漂亮的对拍结果。")
    para(doc, "在工程层面，我系统学习了数据校验、算法模块化、自动化测试与Web界面开发，理解了“测试先行”和"
              "“结果可复现”对科研工具的重要性——86项自动化测试让我在每次修改算法后都能立刻确认没有破坏经典案例的正确性。"
              "在与指导教师的多次讨论中，我学会了如何把一个模糊的想法逐步拆解为可执行的技术路线，也学会了在论文写作中"
              "如实地呈现局限性而非回避它。")
    para(doc, "研究中最大的困难是风险计算引擎的调试：基因型枚举涉及大量条件概率，初期结果常与教材答案相差甚远。"
              "我通过将教科书例题一步步手工推导、再与程序中间结果逐项比对的方式定位问题，这一过程虽然耗时，"
              "却让我对贝叶斯推断有了远超课堂的深刻理解。不足之处在于时间有限，大家系的近似推断、真实基因数据接入等"
              "设想未能实现，留待今后继续探索。")

    h(doc, "六、指导教师意见")
    para(doc, "指导教师意见：", indent=False)
    for _ in range(4):
        doc.add_paragraph()
    para(doc, "签名：                     日期：", indent=False)
    doc.add_paragraph()
    para(doc, "学校委员会意见：", indent=False)
    for _ in range(4):
        doc.add_paragraph()
    para(doc, "日期：", indent=False)

    path = os.path.join(OUT, "结题报告.docx")
    doc.save(path)
    return path


if __name__ == "__main__":
    for p in (build_kaiti(), build_lunwen(), build_jieti()):
        print("saved:", p)
