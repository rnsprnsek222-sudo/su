import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
from io import BytesIO
from datetime import datetime, timedelta
from PIL import Image, ImageDraw

# ---------------------------------------------------------
# 1. 페이지 기본 설정 및 사극풍 웹폰트/커스텀 CSS (외부 파일 불필요)
# ---------------------------------------------------------
st.set_page_config(
    page_title="엽전 사수대 | 2030 여행 자금 방어 실록",
    page_icon="🏯",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* 1. 한글/영문 픽셀 도트 폰트 불러오기 (둥근모꼴 + Press Start 2P) */
    @import url('https://cdn.jsdelivr.net/gh/projectnoonnu/noonfonts_six@1.2/DungGeunMo.woff');
    @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap');

    /* 2. 전체 앱 배경: 밤하늘/던전 느낌의 짙은 네이비 + 픽셀 폰트 적용 */
    .stApp {
        background-color: #141824 !important;
        color: #F1F5F9 !important;
        font-family: 'DungGeunMo', monospace !important;
    }
    html, body, [class*="css"], p, span, label, div {
        font-family: 'DungGeunMo', monospace !important;
    }

    /* 3. 사이드바: 어두운 나무/성벽 느낌 */
    [data-testid="stSidebar"] {
        background-color: #1E2436 !important;
        border-right: 4px solid #F59E0B !important;
    }

    /* 4. 메인 게임 타이틀 배너 (이중 픽셀 테두리 + 입체 그림자) */
    .main-header {
        background: #232A3E;
        padding: 1.5rem 2rem;
        border: 4px solid #FBBF24;
        box-shadow: 6px 6px 0px #000000;
        color: #FFFFFF;
        margin-bottom: 1.5rem;
    }
    .main-header h1 {
        color: #FBBF24 !important;
        text-shadow: 3px 3px 0px #000000;
        margin: 0;
        font-size: 2.1rem;
    }

    /* 5. KPI 지표 카드 (st.metric) 게임 스탯창 디자인 */
    [data-testid="stMetric"] {
        background-color: #1E2436;
        border: 3px solid #64748B;
        box-shadow: 4px 4px 0px #000000;
        padding: 1rem;
    }
    [data-testid="stMetricValue"] {
        color: #38BDF8 !important;
        text-shadow: 2px 2px 0px #000000;
    }

    /* 6. RPG 대화창 (AI 코치 판결 말풍선) */
    .coach-box {
        background-color: #0F172A;
        border: 4px solid #FFFFFF;
        outline: 4px solid #000000;
        box-shadow: 6px 6px 0px #000000;
        padding: 1.3rem;
        color: #FFFFFF !important;
        margin: 1rem 0;
    }

    /* 7. 금융 상품 하사품 카드 (황금 보물상자 스타일) */
    .finance-card {
        background-color: #1E2436;
        border: 3px solid #38BDF8;
        box-shadow: 5px 5px 0px #000000;
        padding: 1.2rem;
        margin-bottom: 1rem;
        color: #F8FAFC !important;
    }
    .finance-card h4 {
        color: #FBBF24 !important;
    }
    .finance-card p {
        color: #E2E8F0 !important;
    }

    /* 8. 모든 버튼을 레트로 게임 아케이드 버튼으로 변환 */
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
        background-color: #D97706 !important;
        color: #FFFFFF !important;
        border: 3px solid #FDE68A !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px #000000 !important;
        font-size: 1.05rem !important;
        transition: all 0.1s ease;
    }st.markdown("""
<style>
    /* 1. 한글/영문 픽셀 도트 폰트 불러오기 (둥근모꼴 + Press Start 2P) */
    @import url('https://cdn.jsdelivr.net/gh/projectnoonnu/noonfonts_six@1.2/DungGeunMo.woff');
    @import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&display=swap');

    /* 2. 전체 앱 배경: 밤하늘/던전 느낌의 짙은 네이비 + 픽셀 폰트 적용 */
    .stApp {
        background-color: #141824 !important;
        color: #F1F5F9 !important;
        font-family: 'DungGeunMo', monospace !important;
    }
    html, body, [class*="css"], p, span, label, div {
        font-family: 'DungGeunMo', monospace !important;
    }

    /* 3. 사이드바: 어두운 나무/성벽 느낌 */
    [data-testid="stSidebar"] {
        background-color: #1E2436 !important;
        border-right: 4px solid #F59E0B !important;
    }

    /* 4. 메인 게임 타이틀 배너 (이중 픽셀 테두리 + 입체 그림자) */
    .main-header {
        background: #232A3E;
        padding: 1.5rem 2rem;
        border: 4px solid #FBBF24;
        box-shadow: 6px 6px 0px #000000;
        color: #FFFFFF;
        margin-bottom: 1.5rem;
    }
    .main-header h1 {
        color: #FBBF24 !important;
        text-shadow: 3px 3px 0px #000000;
        margin: 0;
        font-size: 2.1rem;
    }

    /* 5. KPI 지표 카드 (st.metric) 게임 스탯창 디자인 */
    [data-testid="stMetric"] {
        background-color: #1E2436;
        border: 3px solid #64748B;
        box-shadow: 4px 4px 0px #000000;
        padding: 1rem;
    }
    [data-testid="stMetricValue"] {
        color: #38BDF8 !important;
        text-shadow: 2px 2px 0px #000000;
    }

    /* 6. RPG 대화창 (AI 코치 판결 말풍선) */
    .coach-box {
        background-color: #0F172A;
        border: 4px solid #FFFFFF;
        outline: 4px solid #000000;
        box-shadow: 6px 6px 0px #000000;
        padding: 1.3rem;
        color: #FFFFFF !important;
        margin: 1rem 0;
    }

    /* 7. 금융 상품 하사품 카드 (황금 보물상자 스타일) */
    .finance-card {
        background-color: #1E2436;
        border: 3px solid #38BDF8;
        box-shadow: 5px 5px 0px #000000;
        padding: 1.2rem;
        margin-bottom: 1rem;
        color: #F8FAFC !important;
    }
    .finance-card h4 {
        color: #FBBF24 !important;
    }
    .finance-card p {
        color: #E2E8F0 !important;
    }

    /* 8. 모든 버튼을 레트로 게임 아케이드 버튼으로 변환 */
    .stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
        background-color: #D97706 !important;
        color: #FFFFFF !important;
        border: 3px solid #FDE68A !important;
        border-radius: 0px !important;
        box-shadow: 4px 4px 0px #000000 !important;
        font-size: 1.05rem !important;
        transition: all 0.1s ease;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover {
        background-color: #B45309 !important;
        transform: translate(2px, 2px);
        box-shadow: 2px 2px 0px #000000 !important;
    }

    /* 9. HP 게이지(프로그레스 바) 두껍고 각지게 변경 */
    .stProgress > div > div > div > div {
        background-color: #10B981 !important;
        border-radius: 0px !important;
    }
    .stProgress > div > div {
        background-color: #334155 !important;
        border: 2px solid #FFFFFF !important;
        border-radius: 0px !important;
        height: 22px !important;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 2. 공개 데이터 벤치마크 로드 및 세션 초기화
# ---------------------------------------------------------
@st.cache_data
def load_benchmark():
    try:
        with open("benchmark_2030.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "metadata": {"base_monthly_budget": 800000},
            "categories": {
                "주막(배달/카페)": {
                    "avg_ratio": 25.0,
                    "avg_amount": 200000,
                    "financial_product": {
                        "name": "💳 한양통보 2030 생활할인 체크카드",
                        "benefit": "배달앱(배민·쿠팡이츠) 및 주요 카페 결제 시 30% 즉시 환급",
                        "tag": "주막 지출 방어 특화"
                    }
                },
                "식비(장보기/국밥)": {
                    "avg_ratio": 30.0,
                    "avg_amount": 240000,
                    "financial_product": {
                        "name": "🍲 백성든든 점심·마트 캐시백 카드",
                        "benefit": "편의점·대형마트·일반음식점 10% 청구할인",
                        "tag": "필수 식비 절감"
                    }
                },
                "의복/장신구(쇼핑)": {
                    "avg_ratio": 20.0,
                    "avg_amount": 160000,
                    "financial_product": {
                        "name": "🔒 텅장방어 강제저축 세이프박스",
                        "benefit": "온라인 쇼핑 결제 시 1,000원 미만 잔돈 자동 격리 및 연 4.0% 이자",
                        "tag": "충동 쇼핑 차단"
                    }
                },
                "역마/교통(이동/통신)": {
                    "avg_ratio": 15.0,
                    "avg_amount": 120000,
                    "financial_product": {
                        "name": "🐎 팔도유람 K-패스 교통 특화 카드",
                        "benefit": "대중교통 20% 추가 환급 및 KTX 예매 10% 할인",
                        "tag": "고정비 최적화"
                    }
                },
                "풍류/여가(문화/취미)": {
                    "avg_ratio": 10.0,
                    "avg_amount": 80000,
                    "financial_product": {
                        "name": "✈️ 경주·해외행 100일 여행 파킹통장",
                        "benefit": "목표 방어율 70% 이상 달성 시 연 4.5% 특별 우대금리 하사",
                        "tag": "여행 자금 증식"
                    }
                }
            }
        }

benchmark_data = load_benchmark()

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "expenses" not in st.session_state:
    st.session_state.expenses = []
if "last_verdict" not in st.session_state:
    st.session_state.last_verdict = None

# ---------------------------------------------------------
# 3. [0단계] 성문 암구호 보안 게이트 (kmis)
# ---------------------------------------------------------
if not st.session_state.authenticated:
    st.markdown("""
    <div class="main-header" style="text-align:center;">
        <h1>🏯 한양 텅장방어소 : 엽전 사수대</h1>
        <p style="margin-top:0.5rem; color:#CBD5E1;">2030 여행 자금 사수 시뮬레이터 | 성문을 열려면 암구호를 대시오</p>
    </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        with st.form("login_form"):
            pw = st.text_input("🔑 성문 암구호 입력", type="password", placeholder="암구호를 입력하시오")
            submitted = st.form_submit_button("성문 열기 (입장)", use_container_width=True)
            if submitted:
                if pw.strip() == "kmis":
                    st.session_state.authenticated = True
                    st.rerun()
                else:
                    st.error("🚨 암구호가 틀렸소! 거지방 출입을 금하노라.")
    st.stop()

# ---------------------------------------------------------
# 4. 게임 로직 & 사극 AI 심판 엔진
# ---------------------------------------------------------
THEMES = {
    "🇰🇷 [메인] 한양·경주 미식 식도락 투어": {"currency": "냥", "default_goal": 800000, "dest": "경주 한옥스테이"},
    "🇯🇵 [확장] 도쿄·오사카 료칸 원정": {"currency": "엔(냥)", "default_goal": 1200000, "dest": "오사카 료칸"},
    "🇪🇺 [확장] 파리·로마 배낭 원정": {"currency": "금화(냥)", "default_goal": 2500000, "dest": "파리 에펠탑"}
}

CHARACTERS = {
    "⚔️ 절제하는 암행어사 (주막 패널티 50% 면제)": {"bonus": 0, "desc": "카페·간식 소액 결제 방어에 특화된 청렴한 관리"},
    "📜 계산 빠른 호조 서리 (전체 데미지 15% 경감)": {"bonus": 0, "desc": "치밀한 주판알 튕기기로 예산을 방어하는 실무관"},
    "🍶 풍류를 아는 한량 선비 (초기 +10만 냥 / 배달 2배 데미지)": {"bonus": 100000, "desc": "풍요롭게 시작하나 야식·배달 유혹에 치명상을 입는 하드모드"}
}

def evaluate_expense(amount, category, item, is_impulse, character, coach, dest, cat_ratio, bench_ratio):
    multiplier = 1.0
    penalty_note = "정상 국고 집행"
    
    if is_impulse:
        multiplier = 1.2
        penalty_note = "사치 적발! 곤장 10대 (+20% 가상 데미지)"
        if "암행어사" in character and "주막" in category:
            multiplier = 1.1
            penalty_note = "암행어사 패시브 발동! 주막 패널티 50% 경감 (+10%)"
        elif "한량 선비" in character and "주막" in category:
            multiplier = 2.0
            penalty_note = "한량 선비 치명타! 주막 사치로 2배 데미지 부과!"
            
    if "호조 서리" in character:
        multiplier *= 0.85
        penalty_note += " | 호조 서리 주판알 방어(-15%)"
        
    damage = int(amount * multiplier)
    diff = round(cat_ratio - bench_ratio, 1)
    diff_str = f"2030 또래 평균({bench_ratio}%)보다 {diff}%p 초과" if diff > 0 else f"2030 또래 평균({bench_ratio}%) 이내 양호"

    if "훈장님" in coach:
        if is_impulse:
            msg = f"네 이놈! '{item}'에 엽전 {amount:,}냥을 탕진하다니! {diff_str}이니라! 이러고도 '{dest}'에 발을 디딜 수 있을 것 같으냐! 당장 회초리를 들라!"
        else:
            msg = f"음, '{item}'({amount:,}냥)은 살아가는 데 꼭 필요한 지출이니 눈감아 주겠노라. 허나 방심은 금물이니라!"
    elif "호조판서" in coach:
        msg = f"장부를 대조한 결과, 금번 '{item}'({amount:,}냥) 지출로 인해 해당 분야 비중이 {cat_ratio:.1f}%가 되었소({diff_str}). 국고 방어율을 주시하시오."
    else:
        if is_impulse:
            msg = f"에구, 한양 살이가 고달파서 '{item}'({amount:,}냥) 하나 시켰구먼. 오늘 스트레스는 이걸로 풀고, 내일은 주막 발길 한 번만 참아보세!"
        else:
            msg = f"든든하게 '{item}'({amount:,}냥) 챙겨 먹었으니 내일도 힘내서 엽전을 모아보세나!"
            
    return damage, penalty_note, msg

def get_rank(defense_rate):
    if defense_rate >= 80:
        return "👑 암행어사 (절약왕)", "AMHAENG"
    elif defense_rate >= 50:
        return "📜 성균관 유생", "YUSAENG"
    elif defense_rate >= 20:
        return "🖌️ 초보 서생", "SEOSAENG"
    else:
        return "🍶 파산 위기 한량", "HANRYANG"

def create_receipt_image(user_name, dest, rank_title, remaining, total_budget, verdict_msg):
    img = Image.new("RGB", (540, 720), color=(253, 248, 238))
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 520, 700], outline=(180, 83, 9), width=4)
    draw.rectangle([30, 30, 510, 690], outline=(217, 119, 6), width=1)
    
    # 영문/숫자 기반 깔끔한 조선 통보 증서 디자인 (서버 기본 폰트 깨짐 방지)
    draw.text((135, 55), "JOSEON TONGJANG DEFENSE", fill=(120, 53, 15))
    draw.text((160, 85), "[ OFFICIAL RECEIPT ]", fill=(180, 83, 9))
    draw.line([(50, 125), (490, 125)], fill=(180, 83, 9), width=2)
    
    rate = max(0.0, (remaining / total_budget) * 100) if total_budget > 0 else 0
    draw.text((60, 155), f"TRAVELER  : {user_name}", fill=(30, 41, 59))
    draw.text((60, 195), f"DATE      : {datetime.now().strftime('%Y-%m-%d %H:%M')}", fill=(30, 41, 59))
    draw.text((60, 235), f"REMAINING : {remaining:,} / {total_budget:,} NYANG", fill=(30, 41, 59))
    draw.text((60, 275), f"DEFENSE   : {rate:.1f}%", fill=(180, 83, 9))
    
    draw.line([(50, 320), (490, 320)], fill=(203, 213, 225), width=2)
    draw.text((60, 350), "AI VERDICT STATUS:", fill=(120, 53, 15))
    status_en = "WARNING: OVER-SPENDING!" if rate < 50 else "GOOD: BUDGET DEFENDED!"
    draw.text((60, 385), status_en, fill=(220, 38, 38) if rate < 50 else (22, 163, 74))
    
    # 직인(도장) 그래픽
    draw.ellipse([360, 520, 470, 630], outline=(220, 38, 38), width=4)
    draw.text((385, 565), "APPROVED", fill=(220, 38, 38))
    draw.text((60, 640), "Powered by Yeopjeon Sasudae AI", fill=(100, 116, 139))
    
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

# ---------------------------------------------------------
# 5. 사이드바: 원정대 호패 설정 & 시연용 치트키
# ---------------------------------------------------------
with st.sidebar:
    st.header("📜 원정대 호패 등록")
    user_name = st.text_input("선비 호(닉네임)", value="한양 김선비")
    theme_choice = st.selectbox("1단계: 여행지 테마", list(THEMES.keys()))
    theme_info = THEMES[theme_choice]
    
    char_choice = st.selectbox("2단계: 내 캐릭터 (패시브)", list(CHARACTERS.keys()))
    st.caption(CHARACTERS[char_choice]["desc"])
    
    coach_choice = st.radio(
        "3단계: 동행 AI 코치",
        ["🔥 엄격한 서당 훈장님 (호통형)", "📊 냉철한 호조판서 (통계형)", "🍲 인심 좋은 주모 (위로형)"]
    )
    
    st.divider()
    goal_amount = st.number_input(f"목표 여행 자금 ({theme_info['currency']})", value=theme_info["default_goal"], step=50000)
    base_budget = st.number_input(f"이번 달 가용 예산 ({theme_info['currency']})", value=500000, step=50000)
    total_budget = base_budget + CHARACTERS[char_choice]["bonus"]
    
    st.divider()
    st.subheader("⚡ 발표 시연용 치트키")
    if st.button("📂 한양 김서방 2주 치 장부 로드", use_container_width=True):
        today = datetime.now()
        sample_data = [
            {"날짜": (today - timedelta(days=10)).strftime("%Y-%m-%d"), "항목": "아침 국밥", "카테고리": "식비(장보기/국밥)", "금액": 9000, "충동여부": False, "실차감액": 9000},
            {"날짜": (today - timedelta(days=8)).strftime("%Y-%m-%d"), "항목": "아이스 아메리카노", "카테고리": "주막(배달/카페)", "금액": 5500, "충동여부": True, "실차감액": 6600},
            {"날짜": (today - timedelta(days=6)).strftime("%Y-%m-%d"), "항목": "지하철 정기권", "카테고리": "역마/교통(이동/통신)", "금액": 55000, "충동여부": False, "실차감액": 55000},
            {"날짜": (today - timedelta(days=4)).strftime("%Y-%m-%d"), "항목": "야식 치킨+맥주", "카테고리": "주막(배달/카페)", "금액": 28000, "충동여부": True, "실차감액": 33600},
            {"날짜": (today - timedelta(days=2)).strftime("%Y-%m-%d"), "항목": "무신사 봄 자켓", "카테고리": "의복/장신구(쇼핑)", "금액": 89000, "충동여부": True, "실차감액": 106800},
            {"날짜": (today - timedelta(days=1)).strftime("%Y-%m-%d"), "항목": "편의점 도시락", "카테고리": "식비(장보기/국밥)", "금액": 5200, "충동여부": False, "실차감액": 5200},
        ]
        st.session_state.expenses = sample_data
        st.session_state.last_verdict = {
            "coach": coach_choice,
            "note": "샘플 장부 로드 완료 (총 6건 분석됨)",
            "msg": "김서방의 최근 2주 치 소비 장부를 불러왔소! 주막(배달/카페)과 의복 지출이 심상치 않으니 정신 바짝 차리시오!"
        }
        st.rerun()
        
    if st.button("🗑️ 장부 초기화", use_container_width=True):
        st.session_state.expenses = []
        st.session_state.last_verdict = None
        st.rerun()

# ---------------------------------------------------------
# 6. [메인 상단] 곳간 방어 현황판 & 여행 여정 진척도
# ---------------------------------------------------------
st.markdown(f"""
<div class="main-header">
    <h1>🏯 엽전 사수대 : {theme_info['dest']} 원정대</h1>
    <p style="margin:0.3rem 0 0 0; color:#E2E8F0;">선비: <b>{user_name}</b> | 신분: <b>{char_choice.split('(')[0].strip()}</b></p>
</div>
""", unsafe_allow_html=True)

df_exp = pd.DataFrame(st.session_state.expenses)
total_damage = int(df_exp["실차감액"].sum()) if not df_exp.empty else 0
remaining_budget = max(0, total_budget - total_damage)
defense_rate = (remaining_budget / total_budget * 100) if total_budget > 0 else 0
rank_title, rank_code = get_rank(defense_rate)

# 여행 여정 진척도
saved_for_trip = min(goal_amount, remaining_budget)
trip_progress = min(1.0, saved_for_trip / goal_amount) if goal_amount > 0 else 0
st.write(f"**🐎 여행 여정 진척도 ({theme_info['dest']}까지 목표 {goal_amount:,}{theme_info['currency']})**")
st.progress(trip_progress, text=f"현재 확보된 여비: {saved_for_trip:,}{theme_info['currency']} ({trip_progress*100:.1f}% 달성)")

m1, m2, m3 = st.columns(3)
m1.metric(f"남은 곳간 엽전 (방어력)", f"{remaining_budget:,} {theme_info['currency']}", f"-{total_damage:,} {theme_info['currency']}")
m2.metric("현재 관직 등급", rank_title, f"방어율 {defense_rate:.1f}%")
peer_top = max(5, min(95, int(100 - defense_rate * 0.85)))
m3.metric("2030 또래 방어 순위", f"상위 {peer_top}%", "Kaggle 2030 통계 기준")

st.divider()

# ---------------------------------------------------------
# 7. [메인 중단] 오늘의 소비 심판대 & 데이터 시각화
# ---------------------------------------------------------
col_left, col_right = st.columns([1, 1.3])

with col_left:
    st.subheader("⚖️ 오늘의 소비 상소 올리기")
    with st.form("expense_form", clear_on_submit=True):
        item_name = st.text_input("소비 항목", placeholder="예: 야식 마라탕, 아메리카노")
        item_amount = st.number_input(f"지출 금액 ({theme_info['currency']})", min_value=100, value=15000, step=1000)
        cat_choice = st.selectbox("소비 분류", list(benchmark_data["categories"].keys()))
        is_impulse = st.checkbox("🚨 충동·사치 소비입니다 (체크 시 곤장 패널티 적용)", value=True)
        
        submit_exp = st.form_submit_button("상소 올리기 (AI 심판받기)", use_container_width=True)
        if submit_exp and item_name:
            # 카테고리 비중 계산
            cat_sum = df_exp[df_exp["카테고리"] == cat_choice]["금액"].sum() if not df_exp.empty else 0
            total_raw = (df_exp["금액"].sum() if not df_exp.empty else 0) + item_amount
            new_cat_ratio = ((cat_sum + item_amount) / total_raw) * 100
            bench_ratio = benchmark_data["categories"][cat_choice]["avg_ratio"]
            
            damage, p_note, verdict_msg = evaluate_expense(
                item_amount, cat_choice, item_name, is_impulse,
                char_choice, coach_choice, theme_info["dest"], new_cat_ratio, bench_ratio
            )
            
            st.session_state.expenses.append({
                "날짜": datetime.now().strftime("%Y-%m-%d"),
                "항목": item_name,
                "카테고리": cat_choice,
                "금액": item_amount,
                "충동여부": is_impulse,
                "실차감액": damage
            })
            st.session_state.last_verdict = {
                "coach": coach_choice,
                "note": f"{p_note} (-{damage:,}{theme_info['currency']})",
                "msg": verdict_msg
            }
            st.toast(f"🚨 심판 완료! {p_note}", icon="⚖️")
            st.rerun()

    if st.session_state.last_verdict:
        v = st.session_state.last_verdict
        st.markdown(f"""
        <div class="coach-box">
            <b>🗣️ {v['coach']}의 판결</b> <span style="font-size:0.85rem; color:#B45309;">[{v['note']}]</span>
            <p style="margin-top:0.6rem; font-size:1.05rem; font-weight:600;">"{v['msg']}"</p>
        </div>
        """, unsafe_allow_html=True)

with col_right:
    st.subheader("📊 한양 2030 또래 평균 대비 소비 분석")
    cats = list(benchmark_data["categories"].keys())
    bench_ratios = [benchmark_data["categories"][c]["avg_ratio"] for c in cats]
    
    if not df_exp.empty and df_exp["금액"].sum() > 0:
        tot = df_exp["금액"].sum()
        user_ratios = [round((df_exp[df_exp["카테고리"] == c]["금액"].sum() / tot) * 100, 1) for c in cats]
    else:
        user_ratios = [0.0 for _ in cats]
        
    comp_df = pd.DataFrame({
        "카테고리": cats * 2,
        "비중(%)": user_ratios + bench_ratios,
        "구분": ["나의 소비 비중"] * len(cats) + ["2030 또래 평균(Kaggle)"] * len(cats)
    })
    
    fig = px.bar(
        comp_df, x="카테고리", y="비중(%)", color="구분", barmode="group",
        color_discrete_map={"나의 소비 비중": "#D97706", "2030 또래 평균(Kaggle)": "#475569"},
        height=340
    )
    fig.update_layout(margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)

if not df_exp.empty:
    with st.expander("📋 상세 호패 소비 장부 내역 보기"):
        st.dataframe(df_exp, use_container_width=True)

st.divider()

# ---------------------------------------------------------
# 8. [메인 하단] 소셜 배틀 코드, 영수증 발급, 금융 상품 BM 추천
# ---------------------------------------------------------
st.subheader("🤝 원정대 소셜 배틀 & AI 맞춤 금융 하사품")
b1, b2, b3 = st.columns([1, 1, 1.2])

with b1:
    st.markdown("#### ⚔️ 친구와 방어율 대결")
    my_code = f"KR-{rank_code}-{int(defense_rate)}"
    st.info(f"내 원정대 초대 코드: **`{my_code}`**")
    friend_code = st.text_input("친구 코드 입력 (예: KR-HANRYANG-28)", value="KR-HANRYANG-28")
    try:
        f_rate = int(friend_code.split("-")[-1])
    except Exception:
        f_rate = 35
    
    battle_df = pd.DataFrame({
        "원정대원": [f"나 ({user_name})", "친구 원정대원"],
        "곳간 방어율(%)": [round(defense_rate, 1), f_rate]
    })
    fig_b = px.bar(battle_df, x="원정대원", y="곳간 방어율(%)", color="원정대원",
                   color_discrete_sequence=["#0284C7", "#E11D48"], height=230)
    fig_b.update_layout(showlegend=False, margin=dict(l=10, r=10, t=10, b=10), yaxis_range=[0, 100])
    st.plotly_chart(fig_b, use_container_width=True)

with b2:
    st.markdown("#### 📸 인스타 인증 영수증")
    st.caption("오늘의 심판 결과를 이미지로 저장해 거지방에 공유하시오.")
    receipt_bytes = create_receipt_image(
        user_name, theme_info["dest"], rank_title, remaining_budget, total_budget, ""
    )
    st.image(receipt_bytes, width=230)
    st.download_button(
        label="📥 영수증 이미지 다운로드 (.png)",
        data=receipt_bytes,
        file_name=f"yeopjeon_receipt_{datetime.now().strftime('%Y%m%d')}.png",
        mime="image/png",
        use_container_width=True
    )

with b3:
    st.markdown("#### 💳 AI 맞춤 어사화 금융 하사품 (BM)")
    # 가장 초과 비중이 큰 카테고리 탐지
    if not df_exp.empty and df_exp["금액"].sum() > 0:
        tot = df_exp["금액"].sum()
        diffs = {
            c: (df_exp[df_exp["카테고리"] == c]["금액"].sum() / tot * 100) - benchmark_data["categories"][c]["avg_ratio"]
            for c in cats
        }
        worst_cat = max(diffs, key=diffs.get)
    else:
        worst_cat = "주막(배달/카페)"
        
    prod = benchmark_data["categories"][worst_cat]["financial_product"]
    st.markdown(f"""
    <div class="finance-card">
        <span style="background:#E0F2FE; color:#0369A1; padding:3px 8px; border-radius:6px; font-size:0.8rem; font-weight:700;">
            {prod['tag']} | 취약 분야: {worst_cat}
        </span>
        <h4 style="margin:0.6rem 0 0.4rem 0; color:#0F172A;">{prod['name']}</h4>
        <p style="font-size:0.9rem; color:#334155; margin-bottom:0.8rem;">{prod['benefit']}</p>
        <p style="font-size:0.8rem; color:#64748B; margin:0;">* AI 소비 진단 기반 초개인화 제휴 상품 추천</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div class="finance-card" style="border-top-color:#D97706;">
        <span style="background:#FEF3C7; color:#B45309; padding:3px 8px; border-radius:6px; font-size:0.8rem; font-weight:700;">
            목표 달성 가속화
        </span>
        <h4 style="margin:0.6rem 0 0.4rem 0; color:#0F172A;">💰 2030 여행자금 파킹통장 (연 4.5%)</h4>
        <p style="font-size:0.9rem; color:#334155; margin-bottom:0;">방어 성공한 잔여 엽전을 매일 이자 붙는 파킹통장으로 자동 이체하여 목표 달성을 앞당기세요.</p>
    </div>
    """, unsafe_allow_html=True)
