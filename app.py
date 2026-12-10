import re
import streamlit as st
import streamlit.components.v1 as components
from mcp_server.server import analyze_decision

st.set_page_config(
    page_title="방저울 – 자취방 선택 민감도 분석",
    page_icon="⚖️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 화면 맨 왼쪽 상단 고정 앱 타이틀 ('⚖️ 방저울')
components.html(
    """
    <script>
    (function() {
        const doc = window.parent.document;
        const id = "bangjeoul-top-brand";
        let el = doc.getElementById(id);
        if (!el) {
            el = doc.createElement("div");
            el.id = id;
            doc.body.appendChild(el);
        }
        el.innerHTML = '<span style="font-size: 21px; line-height: 1;">⚖️</span><span>방저울</span>';

        function applyBrandLayout() {
            const isMobile = window.parent.innerWidth <= 640;
            Object.assign(el.style, {
                position: "fixed",
                top: isMobile ? "17px" : "18px",
                left: isMobile ? "16px" : "28px",
                zIndex: "999999",
                display: "inline-flex",
                alignItems: "center",
                gap: "8px",
                fontSize: isMobile ? "17px" : "19px",
                fontWeight: "800",
                letterSpacing: "-0.03em",
                color: "#0f172a",
                background: "transparent",
                pointerEvents: "none",
                userSelect: "none",
                lineHeight: "1"
            });
        }

        applyBrandLayout();
        window.parent.addEventListener("resize", applyBrandLayout);
    })();
    </script>
    """,
    height=0,
)

# 앱 스타일 커스텀 CSS
st.markdown(
    """
    <style>
    .stApp {
        background-color: #f4f6fb;
    }
    .block-container {
        max-width: 760px;
        padding-top: 4.8rem !important;
        padding-bottom: 3rem;
    }

    /* 상단 헤더 바 */
    header[data-testid="stHeader"] {
        background: rgba(244, 246, 251, 0.94) !important;
        backdrop-filter: blur(8px);
        border-bottom: 1px solid #e2e8f0;
        height: 3.5rem;
    }

    /* 본문 상단 설명 카드 */
    .app-header {
        background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
        color: #ffffff;
        padding: 20px 22px;
        border-radius: 18px;
        margin-bottom: 16px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.10);
    }
    .app-header .badge {
        display: inline-block;
        background: rgba(255, 255, 255, 0.14);
        color: #e2e8f0;
        font-size: 12px;
        font-weight: 600;
        padding: 4px 10px;
        border-radius: 999px;
        margin-bottom: 8px;
    }
    .app-header h1 {
        color: #ffffff !important;
        font-size: 1.4rem !important;
        font-weight: 700 !important;
        margin: 0 0 6px 0 !important;
        padding: 0 !important;
    }
    .app-header p {
        color: #cbd5e1;
        font-size: 0.9rem;
        margin: 0;
        line-height: 1.45;
    }

    /* 섹션 카드 */
    .app-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 18px 18px 14px 18px;
        margin-bottom: 14px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }
    .card-title {
        font-size: 1rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0 0 4px 0;
    }
    .card-subtitle {
        font-size: 0.82rem;
        color: #64748b;
        margin: 0 0 12px 0;
    }

    /* 가중치 합계 상태 바 */
    .weight-pill {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 10px 14px;
        margin-top: 8px;
        font-size: 0.86rem;
        color: #334155;
    }
    .weight-pill strong {
        color: #0f172a;
    }

    /* 결과 히어로 카드 */
    .result-hero {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        padding: 20px;
        margin: 10px 0 14px 0;
        box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06);
    }
    .status-badge {
        display: inline-block;
        padding: 5px 12px;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 700;
    }
    .badge-stable {
        background: #dcfce7;
        color: #166534;
    }
    .badge-normal {
        background: #fef3c7;
        color: #92400e;
    }
    .badge-fragile {
        background: #fee2e2;
        color: #991b1b;
    }
    .winner-name {
        font-size: 1.3rem;
        font-weight: 800;
        color: #0f172a;
        margin: 8px 0 4px 0;
    }
    .winner-sub {
        font-size: 0.88rem;
        color: #475569;
        margin: 0;
    }

    /* 순위 리스트 */
    .rank-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 12px 14px;
        margin-bottom: 8px;
    }
    .rank-row.first {
        background: #eff6ff;
        border-color: #bfdbfe;
    }
    .rank-left {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    .rank-num {
        width: 28px;
        height: 28px;
        border-radius: 999px;
        background: #e2e8f0;
        color: #0f172a;
        font-weight: 700;
        font-size: 0.85rem;
        display: inline-flex;
        align-items: center;
        justify-content: center;
    }
    .rank-row.first .rank-num {
        background: #2563eb;
        color: #ffffff;
    }
    .rank-cand {
        font-weight: 700;
        color: #0f172a;
        font-size: 0.95rem;
    }
    .rank-score {
        font-weight: 800;
        color: #1e293b;
        font-size: 1rem;
    }

    /* 해설 박스 */
    .insight-box {
        background: #f1f5f9;
        border-left: 4px solid #2563eb;
        border-radius: 10px;
        padding: 14px 16px;
        margin-top: 12px;
        font-size: 0.9rem;
        color: #1e293b;
        line-height: 1.55;
    }

    /* 모바일 라디오 버튼 정렬 */
    div[data-testid="stRadio"] > div[role="radiogroup"] {
        gap: 10px;
    }
    div[data-testid="stRadio"] > div[role="radiogroup"] label {
        align-items: flex-start !important;
        line-height: 1.45 !important;
    }
    div[data-testid="stRadio"] > div[role="radiogroup"] label > div:first-child {
        margin-top: 2px !important;
    }

    .stButton > button[kind="primary"] {
        border-radius: 12px !important;
        padding: 0.65rem 1rem !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# 상수 및 규칙 기반 초안 파싱 함수
# ==========================================
PRESET_CRITERIA = [
    "월세·보증금",
    "통학·출퇴근",
    "보안",
    "채광·방음",
    "옵션·관리",
    "주변 편의시설",
    "관리 상태",
]

CRITERIA_KEYWORDS = [
    ("월세·보증금", ["월세", "보증금", "관리비", "임대료", "싼", "저렴"]),
    ("통학·출퇴근", ["통학", "출퇴근", "학교", "역세권", "지하철", "버스", "거리", "시간"]),
    ("보안", ["보안", "치안", "안전", "cctv", "도어락", "현관", "골목"]),
    ("채광·방음", ["채광", "방음", "햇빛", "일조", "층간소음", "소음", "창문"]),
    ("옵션·관리", ["옵션", "풀옵션", "에어컨", "세탁기", "냉장고", "관리", "집주인"]),
    ("주변 편의시설", ["편의점", "마트", "상권", "식당", "병원", "공원", "주변"]),
]


def parse_draft_from_text(text: str) -> dict:
    """
    고민 문장에서 후보 방(2~5곳)과 평가 기준(2~7개) 초안을 규칙 기반으로 추출한다.
    외부 API를 사용하지 않으며, 실제 계산은 사용자가 확인·수정한 확정값만 사용한다.
    """
    cleaned = text.strip()
    candidates = []

    segments = [seg.strip() for seg in re.split(r"[.!?\n]+", cleaned) if seg.strip()]
    candidate_segments = []
    for seg in segments:
        if any(k in seg for k in ["중요해", "중요하", "신경 쓰", "따져", "고려"]):
            continue
        if re.search(r"[,/·]|\s+(?:랑|과|와|또는|및)\s+|방|원룸|투룸|오피스텔|빌라|고시원|쉐어하우스", seg):
            candidate_segments.append(seg)

    target_text = " / ".join(candidate_segments) if candidate_segments else cleaned
    raw_items = re.split(r"[,/·]|\s+(?:랑|과|와|또는|및)\s+", target_text)

    for item in raw_items:
        cand = re.sub(
            r"^.*?(?:자취방\s*\d*\s*곳?\s*|방\s*\d*\s*곳?\s*|\d+\s*곳\s*)",
            "",
            item,
        ).strip()
        cand = re.sub(
            r"\s*(?:중에서|중에|중\s*(?:이야|예요|이에요|이다)?|놓고|고민|비교).*$",
            "",
            cand,
        )
        cand = re.sub(
            r"\s*(?:세|두|네|다섯|몇)?\s*곳\s*$",
            "",
            cand,
        )
        cand = re.sub(
            r"(?:이야|야|예요|에요|입니다|다|있어|있는데)$",
            "",
            cand,
        ).strip(" .")
        if 1 < len(cand) <= 20 and not any(
            k in cand for k in ["중요해", "중요하", "신경 쓰", "따져", "고려", "고민 중", "비교 중"]
        ):
            if cand not in candidates:
                candidates.append(cand)
                
    count_match = re.search(r"([2-5])\s*곳", cleaned)
    if count_match:
        explicit_cnt = int(count_match.group(1))
        if len(candidates) >= explicit_cnt:
            candidates = candidates[:explicit_cnt]

    if len(candidates) < 2:
        candidates = ["학교 앞 원룸", "역세권 오피스텔"]
    candidates = candidates[:5]

    matched_criteria = []
    lower_text = cleaned.lower()
    for crit_name, keywords in CRITERIA_KEYWORDS:
        if any(kw in lower_text for kw in keywords):
            matched_criteria.append(crit_name)

    if len(matched_criteria) < 2:
        matched_criteria = ["월세·보증금", "통학·출퇴근", "보안", "채광·방음", "옵션·관리"]
    matched_criteria = matched_criteria[:7]

    n_crit = len(matched_criteria)
    base_w = 100 // n_crit
    rem_w = 100 - base_w * n_crit
    weights = [float(base_w + (1 if idx < rem_w else 0)) for idx in range(n_crit)]
    scores = {cand: [5.0 for _ in range(n_crit)] for cand in candidates}

    return {
        "candidates": candidates,
        "criteria": matched_criteria,
        "weights": weights,
        "scores": scores,
    }


def apply_draft_to_state(candidates: list[str], criteria: list[str], weights: list[float], scores: dict[str, list[float]]):
    """초안 데이터를 입력 위젯의 session_state에 반영"""
    st.session_state["app_num_cand"] = len(candidates)
    st.session_state["app_num_crit"] = len(criteria)
    st.session_state["app_crit_presets"] = [c for c in criteria if c in PRESET_CRITERIA]
    for j, cname in enumerate(criteria):
        st.session_state[f"app_crit_{j}"] = cname
        st.session_state[f"app_w_{j}"] = float(weights[j])
    for i, rname in enumerate(candidates):
        st.session_state[f"app_room_{i}"] = rname
        for j in range(len(criteria)):
            st.session_state[f"app_score_{i}_{j}"] = float(scores[rname][j])

def on_click_fill_draft():
    """문장 초안 채우기 버튼 콜백 (위젯 렌더링 전 실행)"""
    draft = parse_draft_from_text(st.session_state.get("app_draft_text", ""))
    apply_draft_to_state(draft["candidates"], draft["criteria"], draft["weights"], draft["scores"])


def on_click_apply_presets():
    """선택한 자주 쓰는 기준 적용 버튼 콜백 (위젯 렌더링 전 실행)"""
    presets = st.session_state.get("app_crit_presets", [])
    if len(presets) >= 2:
        st.session_state["app_num_crit"] = len(presets)
        base_w = 100 // len(presets)
        rem_w = 100 - base_w * len(presets)
        for j, pname in enumerate(presets):
            st.session_state[f"app_crit_{j}"] = pname
            st.session_state[f"app_w_{j}"] = float(base_w + (1 if j < rem_w else 0))
# ==========================================
# 세션 상태 초기화 (입력 화면 <-> 결과 화면 전환 관리)
# ==========================================
if "view" not in st.session_state:
    st.session_state["view"] = "input"
if "analysis_payload" not in st.session_state:
    st.session_state["analysis_payload"] = None

# 본문 상단 설명 카드
st.markdown(
    """
    <div class="app-header">
        <div class="badge">자취방 선택 민감도 분석 에이전트</div>
        <h1>후보 방 비교 및 민감도 분석</h1>
        <p>후보 방 점수와 중요도(가중치)를 확정하면 순위와 '1위가 뒤집히는 민감도'를 계산합니다.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ==========================================
# 결과 화면 렌더링 함수
# ==========================================
def render_result_page():
    payload = st.session_state.get("analysis_payload")
    if not payload:
        st.session_state["view"] = "input"
        st.rerun()

    candidates = payload["candidates"]
    criteria = payload["criteria"]
    scores = payload["scores"]
    weights = payload["weights"]
    source_mode = payload.get("source_mode", "real")

    # 상단 복귀 버튼
    back_label = "← 조건·점수 수정하기" if source_mode == "real" else "← 시연 목록으로 돌아가기"
    if st.button(back_label, use_container_width=True, key="btn_back_to_input"):
        st.session_state["view"] = "input"
        st.rerun()

    try:
        res = analyze_decision(candidates, criteria, scores, weights)

        if res["normalized"]:
            st.info(res["normalization_notice"])

        label = res["stability_label"]
        badge_class = {
            "안정적": "badge-stable",
            "보통": "badge-normal",
            "아슬아슬": "badge-fragile",
        }[label]

        top_sens = res["most_sensitive_criterion"]
        if top_sens:
            comment = (
                f"현재 1위는 <strong>{res['winner']}</strong>이며 안정성 판정은 <strong>{label}</strong>입니다. "
                f"가장 민감한 <strong>{top_sens['criterion']}</strong> 기준이 {top_sens['description']}되므로 해당 항목을 꼭 다시 확인해 보세요."
            )
        else:
            comment = (
                f"현재 1위는 <strong>{res['winner']}</strong>이며, 가중치를 조정해도 1위가 바뀌지 않는 <strong>{label}</strong>인 선택입니다."
            )

        st.markdown(
            f"""
            <div class="result-hero">
                <span class="status-badge {badge_class}">안정성: {label}</span>
                <div class="winner-name">🏆 1위 · {res['winner']}</div>
                <p class="winner-sub">가중합 총점 기준으로 가장 높은 점수를 기록한 후보입니다.</p>
                <div class="insight-box">{comment}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 후보 순위 카드
        st.markdown(
            '<div class="app-card"><div class="card-title">📊 후보 순위</div>'
            '<div class="card-subtitle">10점 만점 가중합 기준</div>',
            unsafe_allow_html=True,
        )
        for r in res["ranking"]:
            first_cls = " first" if r["rank"] == 1 else ""
            st.markdown(
                f"""
                <div class="rank-row{first_cls}">
                    <div class="rank-left">
                        <span class="rank-num">{r['rank']}</span>
                        <span class="rank-cand">{r['candidate']}</span>
                    </div>
                    <span class="rank-score">{r['total_score']:.2f}점</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

        # 기준별 민감도 표
        st.markdown(
            '<div class="app-card"><div class="card-title">🔍 기준별 1위 역전 민감도</div>'
            '<div class="card-subtitle">각 기준의 가중치가 얼마나 바뀌어야 1위가 뒤집히는지 보여줍니다.</div>',
            unsafe_allow_html=True,
        )
        st.table(
            [
                {
                    "기준": d["criterion"],
                    "적용 가중치": f"{d['current_weight']:.1f}%",
                    "역전 지점": d["description"],
                }
                for d in res["sensitivity_details"]
            ]
        )
        st.markdown("</div>", unsafe_allow_html=True)

        # 결과 화면 내 가중치만 바꿔서 바로 재계산
        st.markdown(
            '<div class="app-card"><div class="card-title">⚖️ 가중치만 바꿔서 다시 계산</div>'
            '<div class="card-subtitle">중요도를 조정했을 때 1위와 안정성 라벨이 어떻게 달라지는지 바로 실험해 보세요.</div>',
            unsafe_allow_html=True,
        )
        updated_weights = []
        for j in range(0, len(criteria), 2):
            w_cols = st.columns(2)
            for offset in range(2):
                idx = j + offset
                if idx < len(criteria):
                    with w_cols[offset]:
                        nw = st.number_input(
                            f"{criteria[idx]} (%)",
                            min_value=0.0,
                            max_value=1000.0,
                            value=float(weights[idx]),
                            step=5.0,
                            key=f"res_recalc_w_{idx}",
                        )
                        updated_weights.append(nw)

        if st.button("변경된 가중치로 재계산", type="primary", use_container_width=True, key="btn_recalc_in_result"):
            st.session_state["analysis_payload"]["weights"] = updated_weights
            if source_mode == "real":
                for j, nw in enumerate(updated_weights):
                    st.session_state[f"app_w_{j}"] = nw
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    except ValueError as e:
        st.error(f"입력값을 확인해 주세요: {e}")


# ==========================================
# 화면 분기: 결과 뷰 vs 입력 뷰
# ==========================================
if st.session_state["view"] == "result":
    render_result_page()
else:
    tab_real, tab_demo = st.tabs(["🏠 실제 이용하기", "🧪 시연 모드"])

    # ------------------------------------------
    # 탭 1: 실제 이용하기
    # ------------------------------------------
    with tab_real:
        # 0. 고민 문장으로 초안 채우기 (가벼운 규칙 기반 보조)
        st.markdown(
            '<div class="app-card"><div class="card-title">0. 고민 문장으로 초안 채우기 (선택)</div>'
            '<div class="card-subtitle">고민을 한 줄로 적으면 후보 방(2~5곳)과 기준 초안을 아래 입력칸에 자동으로 채워 줍니다.</div>',
            unsafe_allow_html=True,
        )
        draft_text = st.text_area(
            "고민 문장",
            value="",
            placeholder="예시: 자취방 3곳 고민 중이야. 학교 앞 원룸, 역세권 오피스텔, 외곽 빌라야. 월세, 통학, 보안, 채광·방음, 옵션이 중요해.",
            height=72,
            label_visibility="collapsed",
            key="app_draft_text",
        )
        st.button(
            "문장으로 초안 채우기",
            use_container_width=True,
            key="app_btn_draft",
            on_click=on_click_fill_draft,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        # 1. 비교 규모 및 자주 쓰는 기준 선택 옵션
        st.markdown(
            '<div class="app-card"><div class="card-title">1. 비교 규모 및 기준 선택</div>'
            '<div class="card-subtitle">후보 방 개수(2~5곳)를 정하고, 자주 쓰는 기준을 선택하거나 아래에서 직접 수정하세요.</div>',
            unsafe_allow_html=True,
        )
        col_cnt1, col_cnt2 = st.columns(2)
        with col_cnt1:
            num_candidates = st.number_input("후보 방 개수", min_value=2, max_value=5, value=3, step=1, key="app_num_cand")
        with col_cnt2:
            num_criteria = st.number_input("평가 기준 개수", min_value=2, max_value=7, value=5, step=1, key="app_num_crit")

        selected_presets = st.multiselect(
            "자주 쓰는 평가 기준 빠른 선택 (선택 시 아래 기준 이름에 순서대로 반영)",
            options=PRESET_CRITERIA,
            default=st.session_state.get("app_crit_presets", PRESET_CRITERIA[:5]),
            max_selections=7,
            key="app_crit_presets",
        )
        if len(selected_presets) >= 2 and len(selected_presets) != int(num_criteria):
            st.button(
                f"선택한 기준 {len(selected_presets)}개 적용하기",
                use_container_width=True,
                key="btn_apply_presets",
                on_click=on_click_apply_presets,
            )
        st.markdown("</div>", unsafe_allow_html=True)

        # 2. 기준 및 중요도(가중치)
        st.markdown(
            '<div class="app-card"><div class="card-title">2. 기준 이름 및 중요도(가중치)</div>'
            '<div class="card-subtitle">기준 이름을 자유롭게 수정하고 가중치를 입력하세요. (합계가 100이 아니어도 자동 환산)</div>',
            unsafe_allow_html=True,
        )
        default_w_vals = [30, 25, 20, 15, 10, 10, 10]
        criteria_list = []
        weights_list = []

        for j in range(int(num_criteria)):
            default_cname = (
                selected_presets[j]
                if j < len(selected_presets)
                else (PRESET_CRITERIA[j] if j < len(PRESET_CRITERIA) else f"기준 {j+1}")
            )
            c1, c2 = st.columns([2.2, 1])
            with c1:
                c_name = st.text_input(
                    f"기준 {j+1}",
                    value=st.session_state.get(f"app_crit_{j}", default_cname),
                    key=f"app_crit_{j}",
                )
            with c2:
                w_val = st.number_input(
                    f"가중치 {j+1}",
                    min_value=0.0,
                    max_value=1000.0,
                    value=float(st.session_state.get(f"app_w_{j}", default_w_vals[j] if j < len(default_w_vals) else 10.0)),
                    step=5.0,
                    key=f"app_w_{j}",
                )
            criteria_list.append(c_name.strip() or f"기준 {j+1}")
            weights_list.append(w_val)

        w_total = sum(weights_list)
        norm_info_text = "100 기준으로 그대로 적용" if abs(w_total - 100.0) < 1e-6 else "100 기준으로 자동 환산 적용"
        st.markdown(
            f"""
            <div class="weight-pill">
                <span>입력 가중치 합계: <strong>{w_total:g}</strong></span>
                <span>{norm_info_text}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        # 3. 후보 방별 점수 입력 (0~10점)
        st.markdown(
            '<div class="app-card"><div class="card-title">3. 후보 방별 점수 입력 (0~10점)</div>'
            '<div class="card-subtitle">방 이름과 기준별 점수를 확인·수정하세요. (월세는 저렴할수록 높은 점수)</div>',
            unsafe_allow_html=True,
        )
        default_room_names = ["후보 방 1", "후보 방 2", "후보 방 3", "후보 방 4", "후보 방 5"]
        candidates_list = []
        scores_dict = {}

        for i in range(int(num_candidates)):
            room_name = st.text_input(
                f"후보 {i+1} 방 이름",
                value=st.session_state.get(
                    f"app_room_{i}",
                    default_room_names[i] if i < len(default_room_names) else f"후보 방 {i+1}",
                ),
                key=f"app_room_{i}",
            )
            room_name = room_name.strip() or f"후보 방 {i+1}"
            if room_name in scores_dict:
                room_name = f"{room_name} ({i+1})"
            candidates_list.append(room_name)

            # 모바일·PC 모두 깔끔하게 보이도록 2열 그리드 배치
            room_scores = []
            for j in range(0, int(num_criteria), 2):
                s_cols = st.columns(2)
                for offset in range(2):
                    idx = j + offset
                    if idx < int(num_criteria):
                        with s_cols[offset]:
                            s_val = st.number_input(
                                f"{criteria_list[idx]}",
                                min_value=0.0,
                                max_value=10.0,
                                value=float(st.session_state.get(f"app_score_{i}_{idx}", 5.0)),
                                step=0.5,
                                key=f"app_score_{i}_{idx}",
                            )
                            room_scores.append(s_val)
            scores_dict[room_name] = room_scores

            if i < int(num_candidates) - 1:
                st.divider()

        st.markdown("</div>", unsafe_allow_html=True)

        if st.button("확정 및 민감도 분석 실행", type="primary", use_container_width=True, key="app_btn_real"):
            st.session_state["analysis_payload"] = {
                "candidates": candidates_list,
                "criteria": criteria_list,
                "scores": scores_dict,
                "weights": weights_list,
                "source_mode": "real",
            }
            st.session_state["view"] = "result"
            st.rerun()

    # ------------------------------------------
    # 탭 2: 시연 모드 (기획서 5번 테스트 시나리오)
    # ------------------------------------------
    with tab_demo:
        st.markdown(
            '<div class="app-card"><div class="card-title">테스트 시나리오 선택</div>'
            '<div class="card-subtitle">기획서 5번 항목의 시나리오 1~3번을 바로 실행해 볼 수 있습니다.</div>',
            unsafe_allow_html=True,
        )

        demo_candidates = ["방 A 학교 앞 원룸", "방 B 역세권 오피스텔", "방 C 외곽 빌라"]
        demo_criteria = ["월세·보증금", "통학 편의", "보안", "채광·방음", "옵션·관리"]
        demo_scores = {
            "방 A 학교 앞 원룸": [7, 9, 5, 6, 6],
            "방 B 역세권 오피스텔": [4, 8, 9, 7, 9],
            "방 C 외곽 빌라": [9, 4, 5, 8, 5],
        }

        scenario_choice = st.radio(
            "시나리오",
            [
                "시나리오 1 · 40/40/10/5/5 (방 A · 안정적)",
                "시나리오 2 · 35/25/20/10/10 (방 A · 아슬아슬)",
                "시나리오 3 · 36/24/24/18/18 (합 120 환산 · 방 B · 보통)",
            ],
            key="app_scenario_radio",
        )

        if "시나리오 1" in scenario_choice:
            demo_weights = [40.0, 40.0, 10.0, 5.0, 5.0]
        elif "시나리오 2" in scenario_choice:
            demo_weights = [35.0, 25.0, 20.0, 10.0, 10.0]
        else:
            demo_weights = [36.0, 24.0, 24.0, 18.0, 18.0]

        st.table(
            [
                {"후보": cand, **{c: demo_scores[cand][idx] for idx, c in enumerate(demo_criteria)}}
                for cand in demo_candidates
            ]
        )
        st.caption(f"적용 입력 가중치: {' / '.join(str(int(w)) for w in demo_weights)} (합계 {int(sum(demo_weights))})")
        st.markdown("</div>", unsafe_allow_html=True)

        if st.button("시나리오 분석 실행", type="primary", use_container_width=True, key="app_btn_demo"):
            st.session_state["analysis_payload"] = {
                "candidates": demo_candidates,
                "criteria": demo_criteria,
                "scores": demo_scores,
                "weights": demo_weights,
                "source_mode": "demo",
            }
            st.session_state["view"] = "result"
            st.rerun()