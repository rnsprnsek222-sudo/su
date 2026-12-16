"""엽전 사수대 - 2030 여행 자금 방어 실록 (Streamlit)

실행: streamlit run app.py   (암구호: kmis)
"""
import base64
import hmac
import html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import art
import logic

PASSWORD = "kmis"
INK, RED, GREEN, OCHRE, TEAL = "#2B1E30", "#D81E4C", "#4F8A3C", "#C98A16", "#1F8A8A"
st.set_page_config(page_title="엽전 사수대", page_icon="🪙", layout="wide")


@st.cache_data
def font_css():
    face = ""
    for weight, fn in [(400, "Galmuri11.woff2"), (700, "Galmuri11-Bold.woff2")]:
        b = base64.b64encode((logic.HERE / "fonts" / fn).read_bytes()).decode()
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


@st.cache_resource(show_spinner="상소 분류 AI를 훈련하는 중...")
def classifier():
    return logic.train_classifier()


def gate():
    if st.session_state.get("authenticated"):
        return
    st.markdown('<div class="title">엽전 사수대</div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        picture(art.scene("kr"))
        st.markdown("**한양 텅장방어소 성문을 열려면 암구호를 대시오**")
        with st.form("gate"):
            pw = st.text_input("암구호", type="password")
            if st.form_submit_button("성문 열기", type="primary", width="stretch"):
                if hmac.compare_digest(pw.encode(), PASSWORD.encode()):
                    st.session_state.authenticated = True
                    st.rerun()
                st.error("암구호가 틀렸소! 거지방 출입을 금하노라")
    st.stop()


def onboarding():
    old = st.session_state.get("profile", {})
    st.markdown('<div class="title">원정대 호패 등록</div>', unsafe_allow_html=True)
    st.subheader("1. 여행지 (목표)")
    names = list(logic.THEMES)
    theme = st.radio("여행지", names, index=names.index(old.get("theme", names[0])), horizontal=True,
                     label_visibility="collapsed")
    picture(art.scene(logic.THEMES[theme]["key"]))
    picks = {}
    for title, key, options in [("2. 내 캐릭터", "hero", logic.HEROES), ("3. AI 코치", "coach", logic.COACHES)]:
        st.subheader(title)
        for col, (n, info) in zip(st.columns(3), options.items()):
            with col:
                box(f'<div style="text-align:center"><img class="sprite" alt="{n}" src="{art.data_uri(art.sprite(info["img"]))}">'
                    f'<br><b>{n}</b><br><small>{info["desc"]}</small></div>')
        keys = list(options)
        picks[key] = st.radio(title, keys, index=keys.index(old.get(key, keys[0])), horizontal=True,
                              label_visibility="collapsed")
    with st.form("hopae"):
        name = st.text_input("선비 닉네임", old.get("name", "김서방"), max_chars=10)
        a, b, c = st.columns(3)
        budget = a.number_input("이번 달 생활비 (곳간, 냥)", 100_000, 10_000_000, old.get("budget", 800_000), 50_000)
        goal = b.number_input("여행 목표 자금 (냥)", 100_000, 20_000_000, logic.THEMES[theme]["goal"], 100_000,
                              key=f"goal_{theme}")
        saved = c.number_input("지금까지 모은 여행 자금 (냥)", 0, 20_000_000, old.get("saved", 300_000), 50_000)
        if st.form_submit_button("원정 시작", type="primary", width="stretch"):
            st.session_state.profile = dict(theme=theme, name=name.strip() or "김서방", budget=int(budget),
                                            goal=int(goal), saved=int(saved), **picks)
            st.session_state.setdefault("ledger", [])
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
theme, hero, coach = logic.THEMES[P["theme"]], P["hero"], P["coach"]
model, acc, n_phrases = classifier()
bench = logic.benchmark()
day = logic.today()

with st.sidebar:
    picture(art.sprite(logic.HEROES[hero]["img"]), "sprite")
    st.markdown(f"**{html.escape(P['name'])}** · {hero}\n\n코치: {coach}")
    if st.button("📜 2주 치 예시 장부 불러오기", width="stretch"):
        st.session_state.ledger = logic.sample_ledger()
        st.session_state.pop("last", None)
        st.rerun()
    if st.button("마지막 상소 취소", width="stretch", disabled=not ledger):
        ledger.pop()
        st.session_state.pop("last", None)
        st.rerun()
    if st.button("장부 비우기", width="stretch", disabled=not ledger):
        ledger.clear()
        st.session_state.pop("last", None)
        st.rerun()
    if st.button("호패 다시 등록", width="stretch"):
        st.session_state.editing = True
        st.rerun()
    if st.button("성문 닫기 (로그아웃)", width="stretch"):
        st.session_state.clear()
        st.rerun()

S = logic.status(ledger, P["budget"], hero, day)
gap = logic.peer_gap(ledger, bench)
expected = P["saved"] + max(S["month_end"], 0) if ledger else P["saved"]

st.markdown('<div class="title">엽전 사수대</div>', unsafe_allow_html=True)
picture(art.scene(theme["key"], logic.HEROES[hero]["img"]))
if "toast" in st.session_state:
    st.toast(st.session_state.pop("toast"))

st.markdown(f"**여행 여정** · 서울 출발 → {theme['to']} 도착 (목표 {P['goal']:,}냥)")
bar(expected / P["goal"], f"🐎 {expected:,}냥 ({expected / P['goal']:.0%}, 이번 달 예상 잔액 포함)", TEAL)
a, b, c = st.columns(3)
last_amount = ledger[-1]["amount"] if ledger else 0
a.metric("남은 곳간 (실제 잔액)", f"{S['balance']:,}냥", f"-{last_amount:,} 냥" if last_amount else None)
b.metric("현재 관직", S["rank"], f"방어 점수 {S['score']:.2f}", delta_color="off")
total_gap = float(gap.loc[gap["category"] == "주막", "gap"].iloc[0])
c.metric("주막 비중 (1인가구 평균 대비)", f"{total_gap:+.0f}%p" if ledger else "기록 없음")
color = GREEN if S["ratio"] >= 0.6 else OCHRE if S["ratio"] >= 0.3 else RED
bar(S["ratio"], f"곳간 체력(HP) {max(S['hp'], 0):,} / {S['hp_max']:,}  ·  곤장 벌점 {S['penalty']:,}", color)
if S["hp"] <= 0:
    st.error("곳간 체력이 바닥났소! 이번 달은 무지출 원정이오.")
elif S["runout"]:
    st.warning(f"🔮 소비 속도 예보: 지금 속도라면 **{S['runout']:%m월 %d일}** 곳간 체력이 바닥납니다.")
elif ledger:
    st.success(f"🔮 소비 속도 예보: 지금 속도라면 이번 달 말 약 **{S['month_end']:,}냥**이 남습니다.")

t1, t2, t3, t4 = st.tabs(["⚖️ 심판대", "📊 장부 비교", "⚔️ 배틀·영수증", "🌸 어사화 하사품"])

with t1:
    left, right = st.columns(2)
    with left:
        item = st.text_input("무엇에 썼소?", placeholder="예: 야식 마라탕 + 꿔바로우", max_chars=30, key="item")
        guess, conf = logic.classify(model, item) if item.strip() else ("기타", 0.0)
        if item.strip():
            st.caption(f"AI 분류: {guess} (확신도 {conf:.0%}) · 틀리면 아래에서 고치시오")
        with st.form("appeal"):
            amount = st.number_input("금액 (냥)", 0, 10_000_000, 0, 1000)
            cat = st.selectbox("카테고리", logic.CATEGORIES, index=logic.CATEGORIES.index(guess), key=f"cat_{item}")
            impulse = st.checkbox("충동·사치 소비였소", value=guess == "주막", key=f"imp_{item}")
            when = st.date_input("날짜", day, min_value=date(day.year, day.month, 1), max_value=day)
            if st.form_submit_button("상소 올리기 (AI 심판받기)", type="primary", width="stretch"):
                if not item.strip() or amount <= 0:
                    st.error("지출 내용과 1냥 이상의 금액을 적으시오.")
                else:
                    e = {"date": when.isoformat(), "item": item.strip(), "amount": int(amount),
                         "category": cat, "impulse": impulse}
                    ledger.append(e)
                    after = logic.status(ledger, P["budget"], hero, day)
                    pen = logic.penalty(e, hero)
                    st.session_state.last = (e, logic.coach_line(coach, e, after, logic.peer_gap(ledger, bench), P["name"]))
                    st.session_state.toast = (f"🚨 사치 적발! 곤장 {max(1, pen // 1000)}대! 체력 -{e['amount'] + pen:,}"
                                              if pen else f"✅ 정상 국고 집행: -{e['amount']:,}냥")
                    st.rerun()
    with right:
        if "last" in st.session_state:
            e, line = st.session_state.last
        else:
            line = "상소를 올리면 내가 심판해 주겠소."
        box(f'<div class="talk"><img class="sprite" alt="{coach}" src="{art.data_uri(art.sprite(logic.COACHES[coach]["img"]))}">'
            f'<div><b>{coach}</b><br>{html.escape(line)}</div></div>')
        if ledger:
            st.dataframe(pd.DataFrame(ledger[::-1][:6]).rename(columns={
                "date": "날짜", "item": "내용", "amount": "금액", "category": "분류", "impulse": "충동"}),
                hide_index=True, width="stretch")

with t2:
    if not ledger:
        st.info("장부가 비어 있소. 상소를 올리거나 왼쪽 메뉴에서 예시 장부를 불러오시오.")
    else:
        left, right = st.columns([1.5, 1])
        with left:
            st.markdown("**내 지출 비중 vs 1인가구 평균 (%)**")
            fig = go.Figure([go.Bar(name="나", x=gap["category"], y=gap["mine"], marker_color=RED),
                             go.Bar(name="1인가구 평균", x=gap["category"], y=gap["peer"], marker_color="#8FA9B8")])
            plot(fig)
        with right:
            st.markdown("**필수 지출 vs 사치 지출**")
            bad = sum(e["amount"] for e in ledger if e["impulse"])
            plot(go.Figure(go.Pie(labels=["필수·계획", "사치(곤장)"], values=[S["spent"] - bad, bad], hole=0.55,
                                  marker=dict(colors=[GREEN, RED], line=dict(color=INK, width=3)))))
        with st.expander("비교 기준과 출처"):
            st.write("국가데이터처(통계청) 발표 자료 기준. 2030 전용이 아닌 **1인가구 전체** 평균이며, "
                     "'추정' 항목은 전체가구 금액을 비율로 환산한 값입니다. 보건·교육비는 제외했습니다.")
            st.dataframe(bench[["category", "amount", "basis", "source"]], hide_index=True, width="stretch",
                         column_config={"source": st.column_config.LinkColumn("출처")})
            st.caption(f"지출 분류 AI: 직접 만든 예문 {n_phrases}개로 학습 · 5겹 교차검증 정확도 {acc:.0%}")

with t3:
    left, right = st.columns(2)
    with left:
        st.markdown("**내 원정대 배틀 코드** (복사해서 친구에게)")
        st.code(logic.battle_code(S, theme["key"]), language=None)
        friend = st.text_input("친구 코드 입력", placeholder="KR-AMHAENG-88%")
        if friend:
            parsed = logic.parse_code(friend)
            if not parsed:
                st.error("코드 형식이 틀렸소. 예: KR-HANRYANG-25%")
            else:
                mine, other = round(S["ratio"] * 100), parsed[2]
                plot(go.Figure(go.Bar(x=[P["name"], "친구"], y=[mine, other], marker_color=[RED, TEAL],
                                      text=[f"{mine}%", f"{other}%"])), 280)
                st.markdown("**무승부요!**" if mine == other else f"**{'그대' if mine > other else '친구'}의 승리!**")
    with right:
        if not ledger:
            st.info("장부가 있어야 영수증을 발급하오.")
        else:
            bads = [e for e in ledger if e["impulse"]]
            worst = max(bads, key=lambda e: e["amount"]) if bads else None
            sample = worst or ledger[-1]
            quote = logic.coach_line(coach, sample, S, gap, P["name"]) if "last" not in st.session_state \
                else st.session_state.last[1]
            png = art.receipt(P["name"], S["rank"], S["ratio"], S["spent"], S["penalty"],
                              f"{worst['item']} {worst['amount']:,}냥" if worst else "없음! 훌륭하오",
                              coach, logic.COACHES[coach]["img"], quote, day)
            st.image(png, width=320)
            st.download_button("영수증 이미지 다운로드 (.png)", png, "yeopjeon_receipt.png", "image/png",
                               type="primary")

with t4:
    found = logic.products(S, gap, theme["key"], expected, P["goal"]) if ledger else []
    if not found:
        st.info("아직 내릴 하사품이 없소. 장부를 채우면 소비 성향에 맞춰 골라 드리오.")
    else:
        for col, (title, why, benefit) in zip(st.columns(len(found)), found):
            with col:
                box(f"<b>🎁 {title}</b><br><br>{why}<br><small>혜택 예시: {benefit}</small>")
                if st.button("혜택 상세 보기", key=title, width="stretch"):
                    st.info("데모 화면입니다. 실제 서비스에서는 상품 가입 화면으로 연결됩니다.")
    st.caption("○○은행 상품과 혜택은 사업 모델을 보여주기 위한 가상의 예시입니다.")
