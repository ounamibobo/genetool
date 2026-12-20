# 遗传病类型判断与发病率预测工具 —— 设计文档

## 1. 背景与目标

医学遗传学教学中，根据家系图判断遗传模式、计算再发风险是核心训练内容，手工计算繁琐且易错。本项目实现一个 Python 工具：

1. **遗传模式判断**：对常染色体显性(AD)、常染色体隐性(AR)、X 连锁显性(XLD)、X 连锁隐性(XLR)、伴 Y 遗传、线粒体/母系遗传六种模式给出置信度排序与可解释理由；
2. **风险预测**：任意成员的患病风险、携带者概率；指定夫妇后代的再发风险（孩子性别可分 male/female/未知）；支持外显率、新生突变率参数；
3. **系谱图可视化**：matplotlib 实现（方=男、圆=女、实心=患病、箭头=先证者，按世代分层）。

**声明：仅供教学科研演示，不用于临床诊断。**

## 2. 总体架构

```
┌─────────────────────────────────────────────────────┐
│  app/streamlit_app.py（3 个功能页）                  │
├─────────────────────────────────────────────────────┤
│  inference/__init__.py  infer_inheritance_pattern   │
│   ├── pattern_rules.py（规则通道，权重 0.4）         │
│   └── likelihood.py   （似然通道，权重 0.6）         │
│         ▲ 枚举核心 enumerate_pedigree               │
│  risk/bayes.py（成员风险 / 后代再发风险，复用枚举）   │
│  risk/hardy_weinberg.py（群体先验）                  │
├─────────────────────────────────────────────────────┤
│  models.py（pydantic 数据模型与校验）                │
│  pedigree_io.py（JSON/CSV 读写）                    │
│  viz/pedigree_draw.py（matplotlib 系谱图）           │
└─────────────────────────────────────────────────────┘
```

分层：数据层（models/io）→ 算法层（inference/risk）→ 展示层（viz/app）。

## 3. 各模块设计

### 3.1 数据模型 models.py

- `Individual`：id、sex(male/female/unknown)、affected、is_proband、father_id/mother_id（可选，须同时提供或同时缺失）。
  affected 支持两种形式：标量 affected/unaffected/unknown（单疾病，旧格式）；或 {疾病名: 状态} 字典（多疾病，多组单基因位点）。`status(疾病名)` 取某疾病状态，缺键视为 unknown。
- `Pedigree`：成员字典 + name/description + diseases（可选的多疾病声明列表）。校验（失败抛中文 ValueError）：
  - 字典键与 id 一致（保证 id 唯一）；
  - 父母引用存在（无悬空引用）；
  - 父亲性别必须为 male、母亲必须为 female；
  - 父亲与母亲不能为同一人、不能自为父母；
  - 成员 affected 字典键必须属于已声明的 diseases；
  - 三色 DFS 沿父母边检测家系环。
- 多疾病视图：`disease_names()` 返回疾病列表（优先声明，否则从成员字典键推导，标量记 'default'）；`disease_view(疾病名)` 生成该疾病的标量单疾病 Pedigree 视图——推断/风险/绘图引擎只处理单疾病，多疾病家系先转视图（`infer_inheritance_pattern`、`member_risks`、`offspring_risk` 的 `disease` 参数内部自动转）。各疾病独立分析，假设位点间独立分配，不做连锁。
- 便捷查询：`founders()`、`children()`、`couples()`、`generations()`（子女 = max(父母世代)+1；有子女的 founder（婚入配偶）提升到最小子女世代-1，与配偶同代，无子女的 founder 为第 0 代）。

### 3.2 推断引擎（双通道，融合输出 ranked list）

**规则通道 pattern_rules.py**：先提取家系结构特征（男女患者数、是否代代出现、是否父传子、双亲正常是否有患儿、患病父亲的子女表型分布、患病母亲是否全传递等），再对每种模式执行一组"命中加分 / 违背减分"规则，例如：

- AD：男女均受累 +2、代代出现 +2、父传子 +2；双亲正常出患儿 −3；
- AR：双亲正常有患儿 +3、集中于同一代 +1；连续多代 −2；
- XLR：患者全为男性 +3、经正常母亲传递 +2；父传子 −4、女性患者 −2；
- XLD：男患者女儿全患病儿子全正常 +3；父传子 −4；
- 伴 Y：仅男性 +2、患者儿子全受累 +3；女性患者 −5；
- 线粒体：母亲传给全部子女 +3、父亲不传递 +2；父亲有患儿 −3。

原始得分做最小值平移后归一化为分布，理由随规则命中一并返回。

**似然通道 likelihood.py**：对每种模式枚举家系全部基因型赋值，计算 P(家系表型 | 模式, 外显率, 新生突变率)（数学细节见第 4 节），均匀模式先验下归一化得后验概率。

**融合**（`infer_inheritance_pattern`）：`置信度 = 0.4 × 规则归一化得分 + 0.6 × 似然后验`（权重可调），降序输出 `PatternResult(pattern, confidence, rule_score, posterior, reasons)`。

### 3.3 风险引擎 risk/bayes.py

复用 `enumerate_pedigree` 得到 P(基因型组合 | 家系表型) 的未归一化权重：

- **成员风险**：对每个成员边缘化其基因型后验；患病风险 = Σ_g P(g|表型) × 外显率(g)；携带者概率 = 携带基因型后验之和（AR 的 Na、XLR 的女性 XNXa；AD/XLD/Y/线粒体无携带者概念，恒为 0）。
- **后代再发风险**：枚举时同步累积指定夫妇基因型对的联合权重，逐对经孟德尔传递（含新生突变率）得到假想子代基因型分布，再结合外显率与子女性别（male/female/unknown 三种情形，X 连锁下结果不同）汇总。

### 3.4 Hardy-Weinberg 工具 hardy_weinberg.py

- `allele_freq_from_incidence(incidence, pattern)`：由群体发病率反推致病等位基因频率 q（AR: q²=发病率；AD: 1−p²=发病率；XLR: 男性发病率=q；XLD: q≈发病率/2）；
- `carrier_frequency(q)` = 2pq；`genotype_frequencies(q)` = (p², 2pq, q²)。
- 供风险/似然引擎作为 founder 基因型先验（默认 q=0.01，可参数化）。

### 3.5 可视化 viz/pedigree_draw.py

- 布局：世代分层（y = −世代号×层距），自底向上——最底层先定位；同代内有共同子女的配偶并入一个"家庭单元"相邻排列（一人多配偶时以该成员为枢纽居中、配偶分列两侧，避免夫妻连线穿越他人），单元按子女均值 x 排序，并尽量居中于子女上方（重叠时向右顺延）；
- 绘制：配偶横线 → 中点下垂线 → 同胞横线 → 各子女竖线；方=男、圆=女、菱形=未知性别；实心填充=患病、"?"=表型未知；先证者加左下箭头；id 标注于符号下方；
- 多疾病模式（`diseases` 参数）：符号按疾病分区着色——方形竖条、圆形饼形扇区、菱形内切圆扇区；患病=该病颜色（tab10 调色板按疾病顺序）、未患=白、未知=灰，右上角附图例；不传 diseases 时保持单疾病黑白样式。
- `matplotlib.use("Agg")`，函数返回 Figure，Streamlit 中 `st.pyplot(fig)` 展示；不依赖 graphviz。

### 3.6 界面 app/streamlit_app.py

三个功能页之外新增前置初筛页（sidebar 单选）：

0. **初筛问卷（是否为单基因病）**：`screening.py` 提供 10 题启发式打分问卷（家系聚集、跨代、表型一致性、发病年龄、性别偏向、孟德尔比例、近亲婚配、罕见病为正向；共同环境暴露、单病例晚发为反向；"不确定"不计分），输出可能性分级（高/中/低）+ 理由 + 建议；无血亲聚集封顶为"低"，不确定过多时提示可靠性低；页面显著位置声明不构成医学诊断；
1. **数据录入/上传**：示例家系下拉加载（`data/examples/*.json`）、JSON 文件上传、`st.data_editor` 表格编辑（成员行自由增删；"添加疾病"按钮动态增加疾病列，每种疾病一列患病状态）、"校验并保存"（构造 Pedigree，展示中文校验错误）；
2. **遗传模式判断**：先选疾病（多疾病家系逐病判断）→ 外显率/新生突变率/等位基因频率/规则权重参数控件 → 排序结果表（模式、综合置信度、规则得分、似然后验）+ 每种模式命中理由折叠面板；
3. **风险结果与系谱图**：先选疾病 → 遗传模式（默认选中该疾病判定置信度最高项）与参数 → 成员风险表；选择夫妇（含"外系（患病/不患病）"选项）与孩子性别 → 再发风险；系谱图默认展示当前疾病视图，多疾病家系可勾选"同图叠加显示全部疾病"切换为彩色分区图。

## 4. 算法数学说明

### 4.1 贝叶斯似然与后验

对遗传模式 M、基因型联合赋值 G、家系表型 Φ：

```
P(Φ | M) = Σ_G Π_i P(g_i | 父母基因型或群体先验) × Π_i P(φ_i | g_i)
P(M | Φ) = P(Φ | M) / Σ_M' P(Φ | M')        （均匀模式先验）
```

- founder：P(g) 取 Hardy-Weinberg 频率（q 参数化）；
- 非 founder：孟德尔传递概率；新生突变率 μ 表示配子中正常等位基因 → 致病等位基因的概率（忽略回复突变）；
- 表型项：致病基因型 P(患病)=外显率 f、P(正常)=1−f；非致病基因型 P(患病)=0（无表型模拟假设）、P(正常)=1；表型未知时该项为 1。

候选基因型按表型裁剪：患者只取致病基因型；f=1 时正常者排除致病基因型。枚举空间受 `MAX_MEMBERS=15` 与 `MAX_ENUM=2×10⁶` 双重限制，超出给出中文报错。

风险计算：`P(g_i | Φ, M) ∝ Σ_{G∋g_i} 权重(G)`（边缘化），患病风险 `= Σ_g P(g_i=g|Φ,M) × f(g)`。后代再发风险对夫妇联合后验加权：

```
P(子代患病) = Σ_(gf,gm) P(gf, gm | Φ, M) × Σ_g P(g | gf, gm, 性别) × f(g)
```

### 4.2 Hardy-Weinberg

群体平衡下 p+q=1，基因型频率 p²、2pq、q²。AR 发病率=q² ⇒ q=√发病率；携带者频率 2pq ≈ 2q（q 小时）。本工具用其构造 founder 先验与群体携带率估计。

### 4.3 贝叶斯更新示例（血友病经典例题）

母亲为必然携带者，女儿（表型正常）携带者先验 1/2；连生 4 个正常儿子后：

```
P(携带者 | 4子正常) = (1/2·(1/2)⁴) / (1/2·(1/2)⁴ + 1/2·1) = 1/17
下一胎儿子患病风险 = 1/17 × 1/2 = 1/34
```

该值由 `tests/test_risk.py` 以 1e-6 容差对拍。

## 5. 目录结构

```
C:\Project\kt\
├── plan\design.md
├── src\genetool\
│   ├── __init__.py
│   ├── models.py
│   ├── pedigree_io.py
│   ├── inference\ (__init__.py / pattern_rules.py / likelihood.py)
│   ├── risk\       (__init__.py / bayes.py / hardy_weinberg.py)
│   ├── screening.py（单基因病初筛问卷引擎）
│   └── viz\        (__init__.py / pedigree_draw.py)
├── app\streamlit_app.py
├── data\examples\  (xld/xlr/ylinked/mitochondrial 单疾病 4 个 + two_diseases 双疾病 1 个，共 5 个 JSON)
├── tests\          (test_models / test_pattern / test_risk / test_hardy_weinberg / test_io / test_viz / test_features / test_simulation / test_multidisease)
├── requirements.txt / pyproject.toml / conftest.py / README.md
└── .venv\
```

`pip install -e .`（src 布局）保证 pytest 与 streamlit 均可导入 genetool；`conftest.py` 注入 `src` 到 `sys.path` 作为兜底。

## 6. 测试与验证方案

- `pytest`（33 项）：
  1. models 校验正/反用例（环检测、父母性别冲突、悬空引用、父母同人、单亲缺失、键 id 不一致）；
  2. 六种模式各一个教科书式典型家系，断言 top-1 推断正确、置信度降序且总和为 1；
  3. 风险对拍（容差 1e-6）：AR 携带者夫妇再发 0.25、AR 患者×携带者 0.5、XLR 携带者母亲儿子 0.5/女儿 0、AD 完全外显 0.5、血友病贝叶斯后验 1/17 与 1/34；
  4. Hardy-Weinberg 数值用例；
  5. JSON/CSV round-trip；
  6. 系谱图绘制冒烟（六个示例均能返回 Figure）。
- 端到端冒烟：`streamlit run app/streamlit_app.py --server.headless true` 短时启动确认无 import/语法错误后终止；另以 `python app/streamlit_app.py` 直接执行脚本覆盖页面 1 代码路径。

## 7. 已知限制

- 全枚举法：家系 ≤15 人；外显率 <1 时枚举空间增大，受 MAX_ENUM 限制；
- 外显率、新生突变率为全局参数，未按个体/基因座区分；无表型模拟；
- 伴 Y 与线粒体为简化单因子模型（不考虑异质性/杂质性）；
- 规则通道为启发式打分，权重（默认 0.4/0.6）为经验值；
- **仅供教学科研演示，不用于临床诊断。**

## 8. 二期扩展方向

- 机器学习多基因风险评分（PRS）：以人群队列训练梯度提升/深度模型，融合常见变异 PRS 与罕见变异携带状态，输出个体化绝对风险；
- 大规模家系的近似推断（ peeling 算法 / MCMC / 变分贝叶斯），突破 15 人限制；
- 支持半外显、表型模拟率、年龄依存外显曲线；
- 接入公共人群频率库（gnomAD）自动设定等位基因频率先验。
