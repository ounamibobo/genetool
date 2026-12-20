# 合成家系对比实验报告

## 实验设置

- 数据集：六种遗传模式各 200 个合成家系（共 1200 个），生成种子 42，参数 {'allele_freq': 0.01, 'penetrance': 1.0, 'missing_rate': 0.0}
- 划分：8:2 分层（训练 960 / 测试 240，划分种子 43，随机森林种子 44）
- 参评引擎：(a) 规则+似然融合引擎 `infer_inheritance_pattern`；(b) 随机森林（17 维结构特征，class_weight 均衡，300 棵树）

## 总体指标（测试集）

| 引擎 | top-1 准确率 | top-2 准确率 | 宏 F1 | 耗时 |
|---|---|---|---|---|
| 规则+似然融合 | 55.4% | 82.5% | 53.5% | 13.39 s |
| 随机森林 | 50.8% | 77.5% | 50.8% | 0.77 s |

## 规则+似然融合引擎：每模式 precision / recall

| 模式 | precision | recall | support |
|---|---|---|---|
| AD | 44.7% | 42.5% | 40 |
| AR | 100.0% | 15.0% | 40 |
| XLD | 46.8% | 55.0% | 40 |
| XLR | 40.7% | 87.5% | 40 |
| Y-linked | 92.1% | 87.5% | 40 |
| mitochondrial | 72.0% | 45.0% | 40 |

### 混淆矩阵（行=真实，列=预测）

| 真实 \ 预测 | AD | AR | XLD | XLR | Y-linked | mitochondrial |
|---|---|---|---|---|---|---|
| AD | 17 | 0 | 14 | 6 | 0 | 3 |
| AR | 5 | 6 | 11 | 17 | 1 | 0 |
| XLD | 12 | 0 | 22 | 3 | 0 | 3 |
| XLR | 3 | 0 | 0 | 35 | 1 | 1 |
| Y-linked | 0 | 0 | 0 | 5 | 35 | 0 |
| mitochondrial | 1 | 0 | 0 | 20 | 1 | 18 |

### 主要混淆对（错误计数降序）

- mitochondrial -> XLR：20 次
- AR -> XLR：17 次
- AD -> XLD：14 次
- XLD -> AD：12 次
- AR -> XLD：11 次

## 随机森林：每模式 precision / recall

| 模式 | precision | recall | support |
|---|---|---|---|
| AD | 46.4% | 32.5% | 40 |
| AR | 46.2% | 45.0% | 40 |
| XLD | 52.6% | 50.0% | 40 |
| XLR | 39.5% | 42.5% | 40 |
| Y-linked | 83.8% | 77.5% | 40 |
| mitochondrial | 41.8% | 57.5% | 40 |

### 混淆矩阵（行=真实，列=预测）

| 真实 \ 预测 | AD | AR | XLD | XLR | Y-linked | mitochondrial |
|---|---|---|---|---|---|---|
| AD | 13 | 8 | 10 | 0 | 2 | 7 |
| AR | 2 | 18 | 2 | 12 | 2 | 4 |
| XLD | 9 | 4 | 20 | 0 | 0 | 7 |
| XLR | 3 | 8 | 2 | 17 | 1 | 9 |
| Y-linked | 0 | 0 | 0 | 4 | 31 | 5 |
| mitochondrial | 1 | 1 | 4 | 10 | 1 | 23 |

### 主要混淆对（错误计数降序）

- AR -> XLR：12 次
- AD -> XLD：10 次
- mitochondrial -> XLR：10 次
- XLD -> AD：9 次
- XLR -> mitochondrial：9 次

## 随机森林特征重要性（降序）

| 特征 | 重要性 |
|---|---|
| affected_ratio | 0.1245 |
| n_members | 0.1051 |
| has_unaffected_couple_affected_child | 0.1046 |
| male_affected_ratio | 0.0972 |
| only_male_affected_with_father_to_son | 0.0865 |
| all_affected_male | 0.0662 |
| affected_gen_span | 0.0648 |
| n_father_to_son | 0.0625 |
| n_affected | 0.0495 |
| affected_father_no_affected_child | 0.0441 |
| affected_mother_all_children_affected | 0.0424 |
| affected_generations_ratio | 0.0418 |
| n_father_to_daughter | 0.0333 |
| n_generations | 0.0269 |
| n_mother_to_son | 0.0253 |
| n_mother_to_daughter | 0.0253 |
| n_unknown_affected | 0.0000 |

（规则+似然引擎评估失败样本数：0；实验总耗时 17.38 s）
