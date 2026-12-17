"""엽전 사수대 - 친구와 함께 떠날 여행 자금 감시 가계부 (Streamlit)

실행: streamlit run app.py   (암구호는 .streamlit/secrets.toml 의 gate_password, 없으면 kmis)
"""
import base64
import calendar
import hashlib
import hmac
import html
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import art
import importlib
import logic

if not hasattr(logic, "MODES"):                      # 예전 logic 모듈이 메모리에 남아 있으면 디스크에서 다시 읽는다
    logic = importlib.reload(logic)
if not hasattr(logic, "MODES"):
    st.error("logic.py가 예전 버전이에요. 새 logic.py로 교체한 뒤 앱을 재부팅하세요.\n\n"
             f"앱이 읽은 파일: {logic.__file__}")
    st.stop()



def get_password():
    """배포 때는 Streamlit secrets(gate_password)로 암구호를 분리한다. 없으면 시연용 기본값."""
    try:
        return str(st.secrets["gate_password"])
    except Exception:
        return "kmis"


INK, RED, GREEN, OCHRE, TEAL = "#2B1E30", "#D81E4C", "#4F8A3C", "#C98A16", "#1F8A8A"
st.set_page_config(page_title="엽전 사수대", page_icon="🪙", layout="wide")


@st.cache_data
def font_css():
    face = ""
    for weight, fn in [(400, "Galmuri11.woff2"), (700, "Galmuri11-Bold.woff2")]:
        b = base64.b64encode(logic.find("fonts", fn).read_bytes()).decode()
        face += f"@font-face{{font-family:'Galmuri11';font-weight:{weight};src:url(data:font/woff2;base64,{b}) format('woff2')}}"
    return f"""<style>{face}
html,body,.stApp,.stApp p,.stApp li,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp td,.stApp th,
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp div[data-baseweb],.stApp [data-testid="stMetricValue"],.px
{{font-family:'Galmuri11',monospace!important}}
.stApp{{background:linear-gradient(#CBE9E8,#F4EFD8 420px)}}
[data-testid="stHeader"]{{background:transparent}}
.stApp button[kind],[data-testid="stForm"],[data-testid="stMetric"],.box{{border:3px solid {INK}!important;
border-radius:0!important;box-shadow:4px 4px 0 {INK}55}}
.stApp button[kind]:active{{transform:translate(3px,3px);box-shadow:none}}
[data-testid="stForm"],[data-testid="stMetric"],.box{{background:#FFFDF3;padding:14px}}
.box{{margin-bottom:14px;color:{INK}}}
.title{{color:{RED};font-size:clamp(34px,6vw,66px);font-weight:700;text-align:center;line-height:1.2;
text-shadow:3px 3px 0 #fff,6px 6px 0 {INK}33}}
.scene{{width:100%;image-rendering:pixelated;border:4px solid {INK};margin-bottom:14px}}
.sprite{{image-rendering:pixelated;width:96px}}
.bar{{height:30px;border:3px solid {INK};background:#fff;position:relative;margin:4px 0 16px}}
.bar i{{display:block;height:100%;background-image:repeating-linear-gradient(90deg,transparent 0 16px,#0003 16px 19px)}}
.bar b{{position:absolute;left:50%;top:0;transform:translateX(-50%);white-space:nowrap;background:#FFFDF3;padding:0 10px;line-height:24px;font-size:clamp(9px,2.6vw,15px);color:{INK}}}
.talk{{display:flex;gap:14px;align-items:center}}
</style>"""


def box(inner):
    st.markdown(f'<div class="box">{inner}</div>', unsafe_allow_html=True)


def bar(ratio, label, color):
    st.markdown(f'<div class="bar"><i style="width:{min(max(ratio, 0), 1) * 100:.1f}%;background-color:{color}"></i>'
                f'<b>{html.escape(label)}</b></div>', unsafe_allow_html=True)


def picture(im, cls="scene"):
    st.markdown(f'<img class="{cls}" alt="도트 그림" src="{art.data_uri(im)}">', unsafe_allow_html=True)


@st.cache_resource(show_spinner="지출 분류 AI를 훈련하는 중...")
def classifier():
    return logic.train_classifier()


def restore_ui(where):
    up = st.file_uploader("저장 파일 불러오기 (.json)", type="json", key=f"up_{where}")
    if up is None:
        return
    raw = up.getvalue()
    sig = hashlib.md5(raw).hexdigest()
    if st.session_state.get("loaded_sig") == sig:
        return
    try:
        profile, ledger, done = logic.load_save(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        st.error(f"불러오지 못했어요: {e}")
        return
    st.session_state.update(profile=profile, ledger=ledger, piggy_done=done, editing=False, loaded_sig=sig)
    st.session_state.pop("last", None)
    st.rerun()


def gate():
    if st.session_state.get("authenticated"):
        return
    st.markdown('<div class="title">엽전 사수대</div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        picture(art.scene("kr"))
        st.markdown("**친구와 함께 떠날 여행 자금을 지켜주는 소비 감시 가계부**")
        with st.form("gate"):
            pw = st.text_input("암구호 (비밀번호)", type="password")
            if st.form_submit_button("입장하기", type="primary", width="stretch"):
                if hmac.compare_digest(pw.encode(), get_password().encode()):
                    st.session_state.authenticated = True
                    st.rerun()
                st.error("암구호가 틀렸어요. 다시 입력해 주세요.")
    st.stop()


INTRO = """<b>엽전 사수대는 이런 서비스예요</b><br>
친구들과 함께 여행을 가기로 했다면, 여행 자금을 모으는 동안 서로 소비를 지켜봐 주는 <b>여행 자금 감시 가계부</b>예요.
<br><br>
<b>① 설정</b> 여행 출발일과 목표 여행 예산, 이번 달 예산을 정해요.<br>
<b>② 역산</b> 출발일까지 <b>매주 얼마를 넣어야 하는지</b> 앱이 계산해 줘요.<br>
<b>③ 기록</b> 쓴 돈을 입력하면 AI가 분류하고, 충동소비는 <b>여행 저금통</b>으로 옮길 금액이 쌓여요.<br>
<b>④ 공유</b> 내 영수증과 여행 코드를 친구에게 보내서 서로 잘하고 있는지 확인해요.<br>
<b>⑤ 추천</b> 내 일정과 소비 습관에 맞는 케이뱅크·토스뱅크 상품을 추천받아요.
<br><br>
<small>※ 소비 체력 = 이번 달 예산에서 지출과 <b>충동소비 페널티</b>(충동소비로 체크한 금액의 20%)를 뺀 값이에요.
난이도에 따라 시작 체력과 페널티 감면 정도가 달라져요. 페널티와 잔돈은 <b>여행 저금통으로 옮길 권장 금액</b>이 되고,
실제 이체는 각자 은행 앱에서 해요. 이 서비스는 은행과 무관한 학습용 프로젝트예요.</small>"""


def onboarding():
    old = st.session_state.get("profile", {})
    st.markdown('<div class="title">엽전 사수대</div>', unsafe_allow_html=True)
    box(INTRO)
    with st.expander("📂 이전에 저장한 파일이 있어요"):
        restore_ui("onb")

    st.subheader("1. 여행지 선택")
    names = list(logic.THEMES)
    theme = st.radio("여행지", names, index=names.index(old.get("theme", names[0])), horizontal=True,
                     label_visibility="collapsed")
    picture(art.scene(logic.THEMES[theme]["key"]))

    st.subheader("2. 일정과 예산 설정")
    today_ = logic.today()
    default_goal = old["goal"] if old.get("theme") == theme else logic.THEMES[theme]["goal"]
    a, b, c = st.columns(3)
    goal = a.number_input("목표 여행 예산 (원)", 100_000, 20_000_000, default_goal, 100_000, key=f"goal_{theme}",
                          help="친구들과 함께 가는 여행에 쓸 총 목표 금액이에요.")
    saved = b.number_input("지금까지 모은 여행 자금 (원)", 0, 20_000_000, old.get("saved", 300_000), 50_000)
    budget = c.number_input("이번 달 예산 (원)", 100_000, 10_000_000, old.get("budget", 800_000), 50_000,
                            help="이번 달 생활비로 쓸 수 있는 금액이에요. 여행 자금과는 별개예요.")
    d1, d2 = st.columns(2)
    earliest = today_ + timedelta(days=1)
    old_dep = date.fromisoformat(old["depart"]) if old.get("depart") else today_ + timedelta(days=120)
    depart = d1.date_input("여행 출발 예정일", max(old_dep, earliest), min_value=earliest,
                           max_value=today_ + timedelta(days=730),
                           help="이 날짜까지 목표를 채우려면 매주 얼마를 모아야 하는지 계산해요.")
    income = d2.radio("수입 형태", logic.INCOMES, index=logic.INCOMES.index(old.get("income", "정기")), horizontal=True,
                      format_func=lambda x: {"정기": "정기 (월급·고정 용돈)", "불규칙": "불규칙 (알바·프리랜서)"}[x],
                      help="상품 추천에 쓰여요.")

    picks = {}
    for title, key, options in [("3. 난이도 선택", "mode", logic.MODES), ("4. AI 코치 선택", "coach", logic.COACHES)]:
        st.subheader(title)
        for col, (n, info) in zip(st.columns(3), options.items()):
            with col:
                box(f'<div style="text-align:center"><img class="sprite" alt="{n}" src="{art.data_uri(art.sprite(info["img"]))}">'
                    f'<br><b>{n}</b><br><small>{info["desc"]}</small></div>')
        keys = list(options)
        picks[key] = st.radio(title, keys, index=keys.index(old.get(key, keys[0 if key == "coach" else 1])),
                              horizontal=True, label_visibility="collapsed")

    st.subheader("5. 닉네임")
    with st.form("profile_form"):
        name = st.text_input("닉네임", old.get("name", "김서방"), max_chars=10)
        if st.form_submit_button("시작하기", type="primary", width="stretch"):
            st.session_state.profile = dict(theme=theme, name=name.strip() or "김서방", budget=int(budget),
                                            goal=int(goal), saved=int(saved), depart=depart.isoformat(),
                                            income=income, **picks)
            st.session_state.setdefault("ledger", [])
            st.session_state.setdefault("piggy_done", 0)
            st.session_state.editing = False
            st.rerun()


def plot(fig, h=340):
    fig.update_layout(height=h, margin=dict(l=40, r=10, t=30, b=40), paper_bgcolor="#FFFDF3",
                      plot_bgcolor="#FFFDF3", font=dict(family="Galmuri11", color=INK),
                      legend=dict(orientation="h", y=1.15))
    st.plotly_chart(fig, width="stretch", theme=None)


st.markdown(font_css(), unsafe_allow_html=True)
gate()
if "profile" not in st.session_state or st.session_state.get("editing"):
    onboarding()
    st.stop()

P, ledger = st.session_state.profile, st.session_state.ledger
theme, mode, coach = logic.THEMES[P["theme"]], P["mode"], P["coach"]
model, acc, n_phrases = classifier()
bench = logic.benchmark()
day = logic.today()
done = st.session_state.setdefault("piggy_done", 0)          # 여행 통장으로 이미 옮겼다고 기록한 저금통 금액
depart = date.fromisoformat(P["depart"]) if P.get("depart") else day + timedelta(days=120)
days_to, weeks = logic.weeks_until(depart, day)
income = P.get("income", "정기")
have = P["saved"] + done                                       # 지금까지 모은 여행 자금
rate = st.session_state.get("plan_rate", 3.0)                  # 적금 연이율(%) - 플랜 탭에서 입력

with st.sidebar:
    picture(art.sprite(logic.MODES[mode]["img"]), "sprite")
    st.markdown(f"**{html.escape(P['name'])}** · {mode}\n\n코치: {coach}")
    if st.button("📜 예시 지출 내역 불러오기", width="stretch"):
        st.session_state.ledger = logic.sample_ledger()
        st.session_state.pop("last", None)
        st.rerun()
    if st.button("마지막 기록 취소", width="stretch", disabled=not ledger):
        ledger.pop()
        st.session_state.pop("last", None)
        st.rerun()
    if st.button("기록 전체 삭제", width="stretch", disabled=not ledger):
        ledger.clear()
        st.session_state.pop("last", None)
        st.rerun()
    st.download_button("💾 기록 저장 (.json)", logic.dump_save(P, ledger, done), "yeonjeon_save.json",
                       "application/json", width="stretch",
                       help="새로고침하면 화면 데이터가 사라져요. 저장 파일로 나중에 이어서 할 수 있어요.")
    with st.expander("📂 저장 파일 불러오기"):
        restore_ui("side")
    if st.button("설정 다시 하기", width="stretch"):
        st.session_state.editing = True
        st.rerun()
    if st.button("로그아웃", width="stretch"):
        st.session_state.clear()
        st.rerun()

S = logic.status(ledger, P["budget"], mode, day)
gap = logic.peer_gap(ledger, bench)
pg = logic.piggy(ledger, mode)
pending = max(pg["total"] - done, 0)
daily_default = logic.DAILY_COST[theme["key"]]
expected = have + max(S["month_end"], 0) if ledger else have
weekly = logic.weekly_need(P["goal"], have, weeks, rate)

st.markdown('<div class="title">엽전 사수대</div>', unsafe_allow_html=True)
picture(art.scene(theme["key"], logic.MODES[mode]["img"]))
if "toast" in st.session_state:
    st.toast(st.session_state.pop("toast"))

st.markdown(f"**여행 자금 진행률** · 서울 출발 → {theme['to']} 도착 · 출발일 {depart:%m월 %d일} (D-{days_to}) · 목표 {P['goal']:,}원")
bar(expected / P["goal"], f"🐎 {expected:,}원 ({expected / P['goal']:.0%}, 이번 달 예상 잔액 포함)", TEAL)
if days_to <= 0:
    box("<b>출발일이 지났어요.</b> 설정을 다시 해서 새 출발일을 정해 주세요.")
elif have >= P["goal"]:
    box("<b>목표 달성!</b> 이제 즐겁게 다녀오기만 하면 돼요.")
else:
    box(f"<b>이번 주 여행 통장에 넣을 금액: {weekly:,}원</b><br>"
        f"<small>출발까지 {weeks}주 · 목표까지 {max(P['goal'] - have, 0):,}원 부족 · 적금 연이율 {rate:.1f}% 가정</small>")
a, b, c = st.columns(3)
last_amount = ledger[-1]["amount"] if ledger else 0
a.metric(f"남은 잔액 (이번 달 예산 {P['budget']:,}원)", f"{S['balance']:,}원", f"-{last_amount:,}원" if last_amount else None)
b.metric("현재 등급", S["rank"], f"소비 점수 {S['score']:.2f}", delta_color="off")
cafe_gap = float(gap.loc[gap["category"] == logic.CAFE, "gap"].iloc[0])
c.metric(f"{logic.CAFE} 비중 (1인가구 평균 대비)", f"{cafe_gap:+.0f}%p" if ledger else "기록 없음")
color = GREEN if S["ratio"] >= 0.6 else OCHRE if S["ratio"] >= 0.3 else RED
bar(S["ratio"], f"소비 체력 {max(S['hp'], 0):,} / {S['hp_max']:,}원  ·  충동소비 페널티 {S['penalty']:,}원", color)
if S["hp"] <= 0:
    st.error("소비 체력이 바닥났어요! 이번 달은 무지출로 버텨야 해요.")
elif S["runout"]:
    st.warning(f"🔮 소비 속도 예보: 지금 속도라면 **{S['runout']:%m월 %d일}**에 소비 체력이 바닥나요.")
elif ledger:
    st.success(f"🔮 소비 속도 예보: 지금 속도라면 이번 달 말 약 **{S['month_end']:,}원**이 남아요.")

t1, t2, t3, t4, t5 = st.tabs(["📝 지출 기록", "📊 소비 분석", "👀 친구 감시단", "💰 여행 금융 플랜", "🏦 금융상품 추천"])

with t1:
    left, right = st.columns(2)
    with left:
        item = st.text_input("어디에 썼나요?", placeholder="예: 야식 마라탕 + 꿔바로우", max_chars=30, key="item")
        guess, conf = logic.classify(model, item) if item.strip() else ("기타", 0.0)
        if item.strip():
            st.caption(f"AI 분류: {guess} (확신도 {conf:.0%}) · 틀리면 아래에서 바꿔 주세요")
        with st.form("appeal"):
            amount = st.number_input("금액 (원)", 0, 10_000_000, 0, 1000)
            cat = st.selectbox("카테고리", logic.CATEGORIES, index=logic.CATEGORIES.index(guess), key=f"cat_{item}")
            impulse = st.checkbox("충동·사치 소비였어요", value=guess == logic.CAFE, key=f"imp_{item}",
                                  help="체크하면 금액의 일부가 페널티로 더 차감되고, 같은 금액을 여행 저금통으로 옮기길 권해요.")
            when = st.date_input("날짜", day, min_value=date(day.year, day.month, 1), max_value=day)
            if st.form_submit_button("지출 기록하기 (코치 한마디 듣기)", type="primary", width="stretch"):
                if not item.strip() or amount <= 0:
                    st.error("지출 내용과 1원 이상의 금액을 입력해 주세요.")
                else:
                    e = {"date": when.isoformat(), "item": item.strip(), "amount": int(amount),
                         "category": cat, "impulse": impulse}
                    ledger.append(e)
                    after = logic.status(ledger, P["budget"], mode, day)
                    pen = logic.penalty(e, mode)
                    chg = logic.change_of(e["amount"])
                    st.session_state.last = (e, logic.coach_line(coach, e, after, logic.peer_gap(ledger, bench),
                                                                 P["name"], theme["to"]))
                    st.session_state.toast = (f"🚨 충동소비 페널티 -{pen:,}원! 여행 저금통에 {pen + chg:,}원 옮기세요"
                                              if pen else f"✅ 정상 지출: -{e['amount']:,}원 (잔돈 {chg:,}원은 저금통 적립 권장)")
                    st.rerun()
    with right:
        if "last" in st.session_state:
            e, line = st.session_state.last
        else:
            line = "지출을 기록하면 내가 한마디 해주겠소."
        box(f'<div class="talk"><img class="sprite" alt="{coach}" src="{art.data_uri(art.sprite(logic.COACHES[coach]["img"]))}">'
            f'<div><b>{coach}</b><br>{html.escape(line)}</div></div>')
        if ledger:
            st.dataframe(pd.DataFrame(ledger[::-1][:6]).rename(columns={
                "date": "날짜", "item": "내용", "amount": "금액(원)", "category": "분류", "impulse": "충동"}),
                hide_index=True, width="stretch")

with t2:
    if not ledger:
        st.info("기록이 비어 있어요. 지출을 기록하거나 왼쪽 메뉴에서 예시 내역을 불러오세요.")
    else:
        left, right = st.columns([1.5, 1])
        with left:
            st.markdown("**내 지출 비중 vs 1인가구 평균 (%)**")
            fig = go.Figure([go.Bar(name="나", x=gap["category"], y=gap["mine"], marker_color=RED),
                             go.Bar(name="1인가구 평균", x=gap["category"], y=gap["peer"], marker_color="#8FA9B8")])
            plot(fig)
        with right:
            st.markdown("**필수 지출 vs 충동소비**")
            bad = sum(e["amount"] for e in ledger if e["impulse"])
            plot(go.Figure(go.Pie(labels=["필수·계획", "충동소비"], values=[S["spent"] - bad, bad], hole=0.55,
                                  marker=dict(colors=[GREEN, RED], line=dict(color=INK, width=3)))))
        with st.expander("비교 기준과 출처"):
            st.write("국가데이터처(통계청) 발표 자료 기준. 2030 전용이 아닌 **1인가구 전체** 평균이며, "
                     "'추정' 항목은 전체가구 금액을 비율로 환산한 값입니다. 보건·교육비는 제외했습니다. "
                     f"'{logic.CAFE}'에는 배달·카페·편의점 간식이 포함됩니다.")
            st.dataframe(bench[["category", "amount", "basis", "source"]], hide_index=True, width="stretch",
                         column_config={"source": st.column_config.LinkColumn("출처")})
            st.caption(f"지출 분류 AI: 직접 만든 예문 {n_phrases}개로 학습 · 5겹 교차검증 정확도 {acc:.0%}")

with t3:
    left, right = st.columns(2)
    with left:
        st.markdown("**내 여행 코드** (복사해서 같이 가는 친구에게 보내기)")
        st.code(logic.battle_code(S, theme["key"]), language=None)
        friend = st.text_input("친구 여행 코드 입력", placeholder="KR-AMHAENG-88%")
        if friend:
            parsed = logic.parse_code(friend)
            if not parsed:
                st.error("코드 형식이 달라요. 예: KR-HANRYANG-25%")
            else:
                mine, other = round(S["ratio"] * 100), parsed[2]
                plot(go.Figure(go.Bar(x=[P["name"], "친구"], y=[mine, other], marker_color=[RED, TEAL],
                                      text=[f"{mine}%", f"{other}%"])), 280)
                st.caption("소비 체력 비교 (%)")
                if min(mine, other) >= 60:
                    st.success(f"둘 다 순항 중! 이대로 {theme['to']}까지 같이 가요.")
                elif other < 30:
                    st.warning("친구 체력이 위험해요. 영수증을 보내며 한마디 해주세요. \"친구야.. 잘하고 있지?\"")
                elif mine < 30:
                    st.warning("내 체력이 위험해요. 친구들이 지켜보고 있어요!")
                else:
                    st.info("조금만 더 아끼면 함께 갈 수 있어요. 서로 응원해 주세요.")
    with right:
        st.markdown("**내 감시 영수증** (친구에게 보내서 인증하기)")
        if not ledger:
            st.info("기록이 있어야 영수증을 발급할 수 있어요.")
        else:
            bads = [e for e in ledger if e["impulse"]]
            worst = max(bads, key=lambda e: e["amount"]) if bads else None
            sample = worst or ledger[-1]
            quote = logic.coach_line(coach, sample, S, gap, P["name"], theme["to"]) if "last" not in st.session_state \
                else st.session_state.last[1]
            png = art.receipt(P["name"], S["rank"], S["balance"], S["spent"], pg["total"],
                              pg["total"] / daily_default,
                              f"{worst['item']} {worst['amount']:,}원" if worst else "없음! 훌륭해요",
                              coach, logic.COACHES[coach]["img"], quote, day)
            st.image(png, width=320)
            st.download_button("영수증 이미지 저장 (.png)", png, "yeopjeon_receipt.png", "image/png",
                               type="primary")

with t4:
    # ---- 1. 주 단위 역산 저축 플랜 ----
    st.subheader("1. 주 단위 역산 저축 플랜")
    st.caption("출발일에 목표 여행 예산을 채우려면 매주 얼마를 넣어야 하는지 거꾸로 계산해요.")
    r1, r2 = st.columns(2)
    r1.number_input("적금 연이율 (%)", 0.0, 10.0, 3.0, 0.1, key="plan_rate",
                    help="가입하려는 적금의 금리를 직접 입력하세요. 금리는 수시로 바뀌어서 고정값을 쓰지 않았어요.")
    r2.metric("출발까지", f"{days_to}일 ({weeks}주)", f"모은 금액 {have:,}원", delta_color="off")
    base_w = (max(S["month_end"], 0) / calendar.monthrange(day.year, day.month)[1] * 7) if ledger else 0
    plan = logic.weekly_plan(P["goal"], have, weeks, rate, int(base_w))
    m1, m2, m3 = st.columns(3)
    m1.metric("목표까지 부족한 금액", f"{plan['gap']:,}원")
    m2.metric("매주 필요한 금액 (이자 제외)", f"{plan['need_plain']:,}원")
    m3.metric("매주 필요한 금액 (이자 반영)", f"{plan['need']:,}원",
              f"-{plan['need_plain'] - plan['need']:,}원" if plan["need_plain"] > plan["need"] else None, delta_color="off")
    if ledger:
        if base_w >= plan["need"]:
            st.success(f"이번 달 소비 속도로 주 평균 약 **{int(base_w):,}원**이 남아요. 필요한 금액을 채울 수 있어요. "
                       f"(출발 시 예상 {plan['final']:,}원, 목표의 {plan['pct']:.0%})")
        else:
            st.warning(f"이번 달 소비 속도로는 주 평균 약 **{int(base_w):,}원**만 남아요. "
                       f"매주 **{max(plan['need'] - int(base_w), 0):,}원**이 모자라서 출발 시 목표의 {plan['pct']:.0%}예요. "
                       "아래 저금통으로 충동소비를 줄이거나 출발일을 늦춰 보세요.")
    xs = list(range(weeks + 1))
    fig = go.Figure([go.Scatter(x=xs, y=logic.weekly_curve(have, plan["need"], weeks, rate), name="필요한 저축 곡선",
                                line=dict(color=TEAL, width=4)),
                     go.Scatter(x=xs, y=logic.weekly_curve(have, int(base_w), weeks, rate), name="내 소비 속도 기준",
                                line=dict(color="#8FA9B8", dash="dot")),
                     go.Scatter(x=[0, weeks], y=[P["goal"]] * 2, name="목표 여행 예산", line=dict(color=RED, dash="dash"))])
    fig.update_xaxes(title="주")
    plot(fig, 300)
    st.caption("이자는 매주 같은 금액을 넣는 단리 근사에 이자소득세 15.4%를 뺀 값이에요. 이미 모은 금액의 이자는 계산에서 뺐어요.")

    with st.expander("🔁 이번 주를 못 넣었거나, 급하게 돈이 필요해요"):
        x1, x2 = st.columns(2)
        skipped = x1.checkbox("이번 주 저금을 못 했어요")
        withdraw = x2.number_input("미리 빼야 하는 금액 (원)", 0, max(have, 0), 0, 10_000)
        rs = logic.reschedule(P["goal"], have, weeks, rate, skipped, int(withdraw))
        n1, n2 = st.columns(2)
        n1.metric("원래 매주 필요한 금액", f"{rs['base']:,}원")
        n2.metric(f"다음 주부터 (남은 {rs['weeks_left']}주)", f"{rs['new']:,}원",
                  f"{rs['diff']:+,}원" if rs["diff"] else None, delta_color="inverse")
        st.caption("포기하지 않고 남은 주에 나눠 채우는 방식이에요. 케이뱅크 챌린지박스는 못 낸 금액을 남은 회차에 자동 조정하고, "
                   "토스뱅크 자유적금은 해지 없이 최대 2회 미리 뺄 수 있어요.")
    st.divider()

    # ---- 2. 여행 저금통 ----
    st.subheader("2. 여행 저금통 (충동소비 → 저금)")
    st.caption("충동소비 페널티와 카드 결제 잔돈(1,000원 단위 올림)을 여행 통장으로 옮길 권장 금액으로 보여줘요. 실제 이체는 은행 앱에서 해요.")
    if not ledger:
        st.info("기록이 있어야 저금통이 쌓여요. 왼쪽 메뉴에서 예시 내역을 불러와 보세요.")
    else:
        daily = st.number_input("여행 하루 예상 비용 (1인, 원)", 10_000, 2_000_000, daily_default, 10_000,
                                help="숙박·식비·교통·활동비 기준의 가정값이에요(항공권 제외). 직접 바꿔 보세요.")
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("충동소비 페널티", f"{pg['penalty']:,}원")
        q2.metric("카드 결제 잔돈", f"{pg['change']:,}원")
        q3.metric("권장 이체 합계", f"{pg['total']:,}원", f"여행 {pg['total'] / daily:.1f}일치", delta_color="off")
        q4.metric("이체 대기", f"{pending:,}원", f"이체 완료 {done:,}원", delta_color="off")
        if st.button("여행 통장에 이체했어요 (기록)", type="primary", disabled=pending <= 0):
            st.session_state.piggy_done = done + pending
            st.session_state.toast = f"🐷 저금통 {pending:,}원 이체 기록! 모은 금액에 반영돼요"
            st.rerun()
        op = logic.opportunity(ledger, day, daily, P["goal"])
        if op["so_far"] == 0:
            st.success("이번 달 충동소비가 없어요. 이 습관이면 목표에 훨씬 빨리 가요!")
        else:
            st.info(f"이 속도면 충동소비로 1년에 **{op['year']:,}원**(여행 {op['trip_days']:.1f}일치, 목표의 {op['goal_pct']:.0%})을 써요. "
                    f"**절반만** 줄여도 {op['half_year']:,}원, {theme['to']} 여행 **{op['half_days']:.1f}일**을 더 갈 수 있어요.")
    st.divider()

    # ---- 3. 해외 수수료 절감 계산기 ----
    st.subheader("3. 해외 수수료 절감 계산기")
    if theme["key"] == "kr":
        st.info("국내 여행은 해외 수수료가 없어요. 해외 여행지(일본·유럽)를 선택하면 이 계산기가 열려요.")
    else:
        st.caption("일반 환전·해외결제와 토스뱅크 외화통장(환전 수수료 무료, 해외 결제 수수료 면제)을 비교해요.")
        f1, f2, f3 = st.columns(3)
        spend = f1.number_input("여행지에서 쓸 금액 (원)", 100_000, 20_000_000,
                                int(round(P["goal"] * 0.6, -4)), 100_000, key=f"fx_spend_{theme['key']}",
                                help="항공권·숙소 선결제를 뺀 현지 사용액이에요. 기본값은 목표 예산의 60%예요.")
        share = f2.slider("카드 결제 비중 (%)", 0, 100, 70) / 100
        spread = f3.number_input("일반 환전 수수료율 (%)", 0.0, 5.0, 1.5, 0.1,
                                 help="은행·통화·우대 여부에 따라 달라서 직접 조정하는 가정값이에요.")
        fx = logic.fx_compare(spend, share, spread)
        g1, g2, g3 = st.columns(3)
        g1.metric("일반 환전·결제 수수료", f"{fx['normal']:,}원")
        g2.metric("토스뱅크 외화통장 수수료", f"{fx['toss']:,}원")
        g3.metric("절감액", f"{fx['saved']:,}원", f"여행 {fx['saved'] / daily_default:.1f}일치", delta_color="off")
        st.caption(f"일반 카드 해외결제 수수료는 {logic.CARD_FEE}%(국제브랜드 1.0% + 해외서비스 0.2%)로 계산했어요. "
                   "토스뱅크는 외화통장을 체크카드의 해외 결제계좌로 연결해야 면제되고, 현지 ATM 수수료는 따로 붙을 수 있어요. "
                   "혜택은 변동될 수 있으니 가입 전 공식 안내를 확인하세요.")

with t5:
    imp_count = sum(1 for e in ledger if e["impulse"])
    found = logic.recommend(S, gap, theme["key"], days_to, income, weekly, imp_count) if ledger and days_to > 0 else []
    if not found:
        st.info("지출을 기록하면 내 일정과 소비 습관에 맞춰 상품을 골라 드려요.")
    else:
        st.caption(f"내 조건: 출발까지 {days_to}일 · 수입 {income} · 충동소비 {imp_count}건 · {theme['to']} 여행")
        for col, p in zip(st.columns(len(found)), found):
            with col:
                box(f"<b>🏦 {p['bank']} {p['name']}</b><br><br>{html.escape(p['why'])}<br><small>핵심: {p['benefit']}</small>")
                st.link_button("상품 자세히 보기", p["url"], width="stretch")
    st.caption("케이뱅크·토스뱅크의 공개된 상품 정보를 바탕으로 한 추천이에요. 금리와 혜택은 수시로 바뀌고 가입 조건이 있으니 "
               "가입 전 공식 안내를 꼭 확인하세요. 본 서비스는 두 은행과 무관한 학습용 프로젝트이며 가입을 권유하지 않아요.")
