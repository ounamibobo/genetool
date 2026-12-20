"""Streamlit 界面：多疾病数据录入/上传、按疾病的遗传模式判断、风险结果 + 系谱图。

启动：streamlit run app/streamlit_app.py
仅供教学科研演示，不用于临床诊断。
"""
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:  # 兼容未执行 pip install -e . 的情况
    sys.path.insert(0, str(ROOT / "src"))

from genetool.inference import infer_inheritance_pattern  # noqa: E402
from genetool.inference.likelihood import ALL_PATTERNS  # noqa: E402
from genetool.models import AffectedStatus, Individual, Pedigree  # noqa: E402
from genetool.pedigree_io import load_json  # noqa: E402
from genetool.risk.bayes import member_risks, offspring_risk  # noqa: E402
from genetool.screening import ANSWER_LABELS, QUESTIONS, YES, NO, UNSURE, evaluate_screening  # noqa: E402
from genetool.viz.pedigree_draw import draw_pedigree  # noqa: E402

EXAMPLE_DIR = ROOT / "data" / "examples"
BASE_COLUMNS = ["id", "sex", "is_proband", "father_id", "mother_id"]

st.set_page_config(page_title="遗传病类型判断与发病率预测工具", layout="wide")
st.title("遗传病类型判断与发病率预测工具")
st.caption("仅供教学科研演示，不用于临床诊断。")


def _rows_from_data(data: dict) -> tuple[list[dict], list[str]]:
    """JSON 数据 -> (表格行列表, 疾病名列表)。成员 affected 兼容标量与字典。"""
    diseases = list(data.get("diseases") or [])
    if not diseases:
        for m in data["members"]:
            aff = m.get("affected", "unknown")
            if isinstance(aff, dict):
                for k in aff:
                    if k not in diseases:
                        diseases.append(k)
        if not diseases:
            diseases = ["default"]
    rows = []
    for m in data["members"]:
        aff = m.get("affected", "unknown")
        row = {
            "id": m.get("id", ""),
            "sex": m.get("sex", "unknown"),
            "is_proband": m.get("is_proband", False),
            "father_id": m.get("father_id") or "",
            "mother_id": m.get("mother_id") or "",
        }
        for d in diseases:
            if isinstance(aff, dict):
                row[d] = aff.get(d, "unknown")
            else:
                row[d] = aff if d == "default" else "unknown"
        rows.append(row)
    return rows, diseases


def _load_example(name: str) -> None:
    data = json.loads((EXAMPLE_DIR / name).read_text(encoding="utf-8"))
    st.session_state["rows"], st.session_state["diseases"] = _rows_from_data(data)
    st.session_state["meta"] = data.get("name", name)


def _get_pedigree() -> Pedigree | None:
    """优先取 session_state 中已校验的家系，否则加载第一个示例。"""
    ped = st.session_state.get("pedigree")
    if ped is not None:
        return ped
    examples = sorted(EXAMPLE_DIR.glob("*.json"))
    return load_json(examples[0]) if examples else None


def _ranking_for(disease: str) -> list[str]:
    """该疾病的判定排序（置信度降序）；未做过判定时按默认参数现算并缓存。"""
    ranking_all = st.session_state.setdefault("pattern_ranking", {})
    ranking = ranking_all.get(disease)
    if not ranking:
        try:
            ranking = [r.pattern for r in infer_inheritance_pattern(
                st.session_state["pedigree_view"], disease=None
            )]
            ranking_all[disease] = ranking
        except Exception:  # noqa: BLE001  # 判定失败（如全零似然）则回退
            ranking = []
    return ranking


page = st.sidebar.radio(
    "功能页面",
    ["0 初筛问卷（是否为单基因病）", "1 数据录入/上传", "2 遗传模式判断", "3 风险结果与系谱图"],
)

if page.startswith("0"):
    st.header("初筛问卷：家系情况是否符合单基因遗传病特征？")
    st.warning(
        "本问卷仅供教学科研演示，结果只是“可能性分级 + 建议”，"
        "**不构成任何医学诊断**；如有疑虑请前往正规医院遗传咨询门诊。"
    )
    st.caption("凭您对家系亲属情况的了解作答；不了解的题请选“不确定”，不必猜测。")
    for i, q in enumerate(QUESTIONS):
        st.radio(
            f"{i + 1}. {q.text}",
            [YES, NO, UNSURE],
            format_func=lambda a: ANSWER_LABELS[a],
            index=2,  # 默认“不确定”，避免未读题就产生倾向性答案
            horizontal=True,
            key=f"screen_{q.id}",
        )
    if st.button("评估"):
        answers = {q.id: st.session_state[f"screen_{q.id}"] for q in QUESTIONS}
        res = evaluate_screening(answers)
        st.subheader(f"单基因病可能性：{res.label}（得分 {res.score:g}）")
        if res.reasons:
            st.write("**依据：**")
            for r in res.reasons:
                st.write(f"- {r}")
        for note in res.notes:
            st.info(note)
        st.write(f"**建议：** {res.suggestion}")
        if res.level == "high":
            st.write("可切换到“1 数据录入/上传”开始录入家系。")

elif page.startswith("1"):
    st.header("家系数据录入 / 上传")
    examples = sorted(EXAMPLE_DIR.glob("*.json"))
    sel = st.selectbox("示例家系", ["（不加载）"] + [p.name for p in examples])
    if st.button("加载示例") and sel != "（不加载）":
        _load_example(sel)
        st.success(f"已加载：{sel}")

    uploaded = st.file_uploader("上传家系 JSON 文件", type=["json"])
    if uploaded is not None and st.button("读取上传文件"):
        try:
            data = json.loads(uploaded.read().decode("utf-8"))
            st.session_state["rows"], st.session_state["diseases"] = _rows_from_data(data)
            st.session_state["meta"] = data.get("name", "上传家系")
            st.success("上传文件读取成功")
        except Exception as e:  # noqa: BLE001
            st.error(f"读取失败：{e}")

    st.subheader("表格编辑录入")
    st.caption(
        "成员行可在表格底部自由增删；sex: male/female/unknown；"
        "每种疾病一列，取值 affected/unaffected/unknown；父母 id 可留空"
    )
    diseases = st.session_state.get("diseases", ["default"])
    rows = st.session_state.get("rows", [])
    df = pd.DataFrame(rows, columns=BASE_COLUMNS + diseases)
    edited = st.data_editor(df, num_rows="dynamic", use_container_width=True)

    c1, c2 = st.columns([3, 1])
    new_disease = c1.text_input("新疾病名称")
    if c2.button("添加疾病", help="添加后表格多出该疾病的患病状态列"):
        d = new_disease.strip()
        if not d:
            st.error("疾病名称不能为空")
        elif d in diseases:
            st.error(f"疾病 '{d}' 已存在")
        else:
            # 先同步当前表格编辑内容，避免新增列时丢失未保存的修改
            synced = edited.fillna("").to_dict("records")
            for r in synced:
                r[d] = "unknown"
            st.session_state["rows"] = synced
            st.session_state["diseases"] = diseases + [d]
            st.rerun()

    r1, r2, r3 = st.columns([2, 2, 1])
    old_disease = r1.selectbox("重命名疾病", diseases)
    renamed = r2.text_input("改为", key="rename_to")
    if r3.button("重命名", help="修改该疾病列的名称（如把 default 改成实际病名）"):
        d = renamed.strip()
        if not d:
            st.error("疾病名称不能为空")
        elif d in diseases and d != old_disease:
            st.error(f"疾病 '{d}' 已存在")
        elif d != old_disease:
            synced = edited.fillna("").to_dict("records")
            for r in synced:
                r[d] = r.pop(old_disease, "unknown")
            st.session_state["rows"] = synced
            st.session_state["diseases"] = [d if x == old_disease else x for x in diseases]
            st.rerun()

    if st.button("校验并保存家系"):
        try:
            members = {}
            for r in edited.fillna("").to_dict("records"):
                if not str(r["id"]).strip():
                    continue
                ind = Individual(
                    id=str(r["id"]).strip(),
                    sex=str(r["sex"]).strip() or "unknown",
                    affected={d: str(r.get(d) or "unknown").strip() or "unknown" for d in diseases},
                    is_proband=bool(r["is_proband"]),
                    father_id=str(r["father_id"]).strip() or None,
                    mother_id=str(r["mother_id"]).strip() or None,
                )
                members[ind.id] = ind
            ped = Pedigree(members=members, diseases=diseases)
            st.session_state["pedigree"] = ped
            st.session_state.pop("pattern_ranking", None)  # 家系变更，旧判定结果失效
            st.success(
                f"校验通过，共 {len(ped.members)} 名成员、"
                f"{len(ped.disease_names())} 种疾病，可切换到其他页面"
            )
        except Exception as e:  # noqa: BLE001
            st.error(f"校验失败：{e}")

elif page.startswith("2"):
    st.header("遗传模式判断")
    ped = _get_pedigree()
    if ped is None:
        st.warning("请先在页面 1 录入或加载家系")
    else:
        diseases = ped.disease_names()
        disease = st.selectbox("选择疾病", diseases)
        st.write(f"当前家系：{ped.name or '未命名'}（{len(ped.members)} 人）｜疾病：{disease}")
        c1, c2, c3, c4 = st.columns(4)
        penetrance = c1.slider("外显率", 0.5, 1.0, 1.0, 0.05)
        mu = c2.number_input("新生突变率", 0.0, 0.01, 0.0, format="%.6f")
        q = c3.number_input("致病等位基因频率 q", 0.00001, 0.1, 0.01, format="%.5f")
        w = c4.slider("规则通道权重", 0.0, 1.0, 0.4, 0.1)
        try:
            results = infer_inheritance_pattern(
                ped, penetrance=penetrance, mutation_rate=mu, allele_freq=q,
                rule_weight=w, disease=disease,
            )
            # 记录该疾病的判定排序（置信度降序），供页面 3 默认选中排名第一的模式
            st.session_state.setdefault("pattern_ranking", {})[disease] = [
                r.pattern for r in results
            ]
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "排名": i + 1,
                            "模式": r.pattern,
                            "综合置信度": round(r.confidence, 4),
                            "规则得分": r.rule_score,
                            "似然后验": round(r.posterior, 4),
                        }
                        for i, r in enumerate(results)
                    ]
                ),
                use_container_width=True,
            )
            for r in results:
                with st.expander(f"{r.pattern} 命中理由"):
                    st.write(r.reasons or ["（无命中规则）"])
        except Exception as e:  # noqa: BLE001
            st.error(str(e))

else:
    st.header("风险结果 与 系谱图")
    ped = _get_pedigree()
    if ped is None:
        st.warning("请先在页面 1 录入或加载家系")
    else:
        diseases = ped.disease_names()
        disease = st.selectbox("选择疾病", diseases)
        view = ped.disease_view(disease)
        st.session_state["pedigree_view"] = view  # 供 _ranking_for 现算

        # 默认选中"遗传模式判断"页该疾病置信度最高的模式；未判定时现算一次
        ranking = _ranking_for(disease)
        default_idx = (
            ALL_PATTERNS.index(ranking[0]) if ranking and ranking[0] in ALL_PATTERNS else 0
        )

        c1, c2, c3 = st.columns(3)
        pattern = c1.selectbox("遗传模式", ALL_PATTERNS, index=default_idx)
        if ranking:
            c1.caption(f"默认选中疾病「{disease}」判定置信度最高的模式：{ranking[0]}，可手动切换")
        penetrance = c2.slider("外显率", 0.5, 1.0, 1.0, 0.05)
        mu = c3.number_input("新生突变率", 0.0, 0.01, 0.0, format="%.6f")
        q = 0.01

        st.subheader("成员患病风险 / 携带者概率")
        try:
            risks = member_risks(view, pattern, penetrance=penetrance, mutation_rate=mu, allele_freq=q)
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "id": r.id,
                            "患病风险": round(r.disease_risk, 4),
                            "携带者概率": round(r.carrier_prob, 4),
                        }
                        for r in risks
                    ]
                ),
                use_container_width=True,
            )
            # 不确定性展示：风险不是单点而是分布——展示选定成员的基因型后验分布
            st.subheader("成员基因型后验分布（不确定性展示）")
            sel_id = st.selectbox("选择成员", [r.id for r in risks])
            sel = next(r for r in risks if r.id == sel_id)
            if sel.genotype_probs:
                chart_df = pd.DataFrame(
                    {"基因型": list(sel.genotype_probs),
                     "后验概率": list(sel.genotype_probs.values())}
                ).set_index("基因型")
                st.bar_chart(chart_df)
                st.caption(
                    f"成员 {sel_id} 在模式 {pattern} 下的基因型后验分布；"
                    f"患病风险 {sel.disease_risk:.4f} 是该分布经外显率加权的结果。"
                )
        except Exception as e:  # noqa: BLE001
            st.error(str(e))

        st.subheader("指定夫妇后代再发风险")
        st.caption(
            f"计算基于疾病「{disease}」当前选定的遗传模式（{pattern}，默认取自判定页置信度最高项）；"
            "父母可选家系成员或“外系”配偶——外系者基因型按群体先验结合其表型估计，并假设与家系独立"
        )
        EXT_AFF, EXT_UNA = "外系（患病）", "外系（不患病）"
        males = [m.id for m in view.members.values() if m.sex.value == "male"]
        females = [m.id for m in view.members.values() if m.sex.value == "female"]
        c1, c2, c3 = st.columns(3)
        fid_opt = c1.selectbox("父亲", males + [EXT_AFF, EXT_UNA])
        mid_opt = c2.selectbox("母亲", females + [EXT_AFF, EXT_UNA])
        child_sex = c3.radio("孩子性别", ["unknown", "male", "female"], horizontal=True)
        if st.button("计算再发风险"):
            fid = fid_opt if fid_opt in males else None
            mid = mid_opt if mid_opt in females else None
            f_status = (
                AffectedStatus.AFFECTED if fid_opt == EXT_AFF
                else AffectedStatus.UNAFFECTED if fid_opt == EXT_UNA
                else None
            )
            m_status = (
                AffectedStatus.AFFECTED if mid_opt == EXT_AFF
                else AffectedStatus.UNAFFECTED if mid_opt == EXT_UNA
                else None
            )
            try:
                r = offspring_risk(
                    view, pattern, fid, mid,
                    child_sex=child_sex, penetrance=penetrance, mutation_rate=mu, allele_freq=q,
                    father_status=f_status, mother_status=m_status,
                )
                st.write(
                    f"后代患病风险：**{r.disease_risk:.4f}**，"
                    f"携带者概率：**{r.carrier_prob:.4f}**"
                )
            except Exception as e:  # noqa: BLE001
                st.error(str(e))

        st.subheader("系谱图")
        overlay = st.checkbox(
            "同图叠加显示全部疾病（彩色分区）",
            value=False,
            disabled=len(diseases) <= 1,
            help="仅多疾病家系可用：每种疾病一种颜色，符号按疾病分区着色",
        )
        if overlay and len(diseases) > 1:
            st.pyplot(draw_pedigree(ped, title=ped.name or "pedigree", diseases=diseases))
        else:
            st.pyplot(draw_pedigree(view, title=f"{ped.name or 'pedigree'}（{disease}）"))
