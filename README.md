# 遗传病类型判断与发病率预测工具（genetool）

输入家系（系谱）数据，输出遗传模式判断（AD / AR / XLD / XLR / 伴Y / 线粒体，含置信度排序与可解释理由）、成员患病风险与携带者概率、指定夫妇后代再发风险，并用 matplotlib 绘制标准系谱图。支持多疾病家系（多组单基因位点，各病独立分析）。另含单基因病初筛问卷，供录入家系前评估单基因病可能性。

> **仅供教学科研演示，不用于临床诊断。**

## 环境要求

- Windows 11 + Git Bash（或任何支持 Python 的环境）
- Python 3.12（>=3.10 即可）
- 不依赖 graphviz（系谱图纯 matplotlib 实现）

## 安装

```bash
cd C:/Project/kt
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m pip install -e .   # 安装 genetool 包（src 布局）
```

## 运行

启动 Web 界面（4 个功能页：初筛问卷、录入/上传、模式判断、风险结果+系谱图）：

```bash
.venv/Scripts/python -m streamlit run app/streamlit_app.py
```

运行测试：

```bash
.venv/Scripts/python -m pytest
```

## 编程接口示例

```python
from genetool.pedigree_io import load_json
from genetool.inference import infer_inheritance_pattern
from genetool.risk.bayes import member_risks, offspring_risk

ped = load_json("data/examples/xlr.json")
disease = ped.disease_names()[0]                         # 多疾病家系先选疾病
results = infer_inheritance_pattern(ped, disease=disease)  # 按置信度降序的 PatternResult 列表
print(results[0].pattern, results[0].confidence, results[0].reasons)

risks = member_risks(ped, pattern="XLR", disease=disease)  # 每成员患病风险 / 携带者概率
r = offspring_risk(ped, "XLR", "II-2", "II-1", child_sex="male", disease=disease)
print(r.disease_risk, r.carrier_prob)
```

## 数据格式

JSON：`{"name": ..., "description": ..., "diseases": [...], "members": [...]}`，成员字段：
`id, sex(male/female/unknown), affected, is_proband, father_id, mother_id`。

**多疾病（多组单基因位点）**：`affected` 为 `{疾病名: 状态}` 字典（状态取 affected/unaffected/unknown），
每种疾病对应一个独立位点、独立分析；顶层 `diseases` 声明疾病列表（可省略，由成员字典键推导）。
旧格式 `affected` 为标量（单疾病）仍然兼容。示例见 `data/examples/`：
4 个单疾病家系（xld/xlr/ylinked/mitochondrial）+ 1 个双疾病家系（two_diseases，AD + AR 同系）。
CSV 同名字段，多疾病时使用 `affected:<疾病名>` 列，见 `genetool.pedigree_io`。

## 已知限制

- 似然与风险引擎采用全枚举，家系成员上限 15 人；
- 外显率、新生突变率为全局参数；无表型模拟假设；
- 伴 Y 与线粒体为简化单因子模型；
- 仅供教学科研演示，不用于临床诊断。

详细设计见 `plan/design.md`。
