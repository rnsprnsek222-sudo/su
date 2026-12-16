"""엽전 사수대 - 계산 규칙, 분류 모델, 코치 대사"""
import calendar
import random
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline

HERE = Path(__file__).parent
def find(folder, name):
    """폴더째 올리지 않고 파일만 올린 경우에도 찾는다."""
    path = HERE / folder / name
    return path if path.exists() else HERE / name


CATEGORIES = ["장보기", "외식·카페", "교통·통신", "주거·공과금", "쇼핑", "여가·문화", "기타"]
CAFE = "외식·카페"                                    # 배달·카페·편의점 간식까지 포함
THEMES = {"경주 식도락 (국내)": {"key": "kr", "goal": 800_000, "to": "경주"},
          "오사카 료칸 (일본)": {"key": "jp", "goal": 1_200_000, "to": "오사카"},
          "파리·로마 배낭 (유럽)": {"key": "eu", "goal": 2_500_000, "to": "로마"}}
# 난이도: hp = 이번 달 예산 대비 체력 가산 비율, relief = 충동소비 페널티 감면율
MODES = {"이지 모드": {"img": "seori", "hp": 0.10, "relief": 0.50, "desc": "체력 +10% · 충동소비 페널티 50% 감면"},
         "중간 모드": {"img": "eosa", "hp": 0.0, "relief": 0.25, "desc": "체력 기본 · 충동소비 페널티 25% 감면"},
         "하드 모드": {"img": "seonbi", "hp": -0.10, "relief": 0.0, "desc": "체력 -10% · 페널티 감면 없음"}}
COACHES = {"서당 훈장님": {"img": "hunjang", "desc": "호통·팩폭형"},
           "호조판서": {"img": "panseo", "desc": "통계·데이터형"},
           "주모": {"img": "jumo", "desc": "공감·위로형"}}
PENALTY = 0.2                                        # 충동 소비에 붙는 기본 페널티 비율(금액의 20%)


def today():
    return datetime.now(ZoneInfo("Asia/Seoul")).date()


def train_classifier():
    df = pd.read_csv(find("data", "phrases.csv"))
    df["category"] = df["category"].replace({"주막": CAFE})   # 예전 CSV도 읽을 수 있게 이름 변환
    model = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(1, 3)),
                          LogisticRegression(C=10, max_iter=2000))
    cv = StratifiedKFold(5, shuffle=True, random_state=42)
    acc = cross_val_score(model, df["text"], df["category"], cv=cv).mean()
    return model.fit(df["text"], df["category"]), float(acc), len(df)


def classify(model, text):
    prob = model.predict_proba([text])[0]
    i = prob.argmax()
    return model.classes_[i], float(prob[i])


def benchmark():
    df = pd.read_csv(find("data", "benchmark.csv"))
    df["category"] = df["category"].replace({"주막": CAFE})   # 예전 CSV도 읽을 수 있게 이름 변환
    df["share"] = df["amount"] / df["amount"].sum()
    return df


def penalty(entry, mode):
    """충동 소비에 붙는 게임용 페널티. 실제 잔액에는 영향이 없다."""
    if not entry["impulse"]:
        return 0
    return int(round(entry["amount"] * PENALTY * (1 - MODES[mode]["relief"])))


RANKS = [("위험", "HANRYANG"), ("주의", "SEOSAENG"), ("양호", "YUSAENG"), ("최고", "AMHAENG")]


def status(entries, budget, mode, day=None):
    day = day or today()
    days = calendar.monthrange(day.year, day.month)[1]
    spent = sum(e["amount"] for e in entries)
    pen = sum(penalty(e, mode) for e in entries)
    hp_max = int(round(budget * (1 + MODES[mode]["hp"])))
    hp = hp_max - spent - pen
    ratio = max(hp, 0) / hp_max
    remain_ratio = (days - day.day + 1) / days
    score = ratio / remain_ratio
    if hp <= 0 or score < 0.6:
        rank = RANKS[0]
    elif score < 0.9:
        rank = RANKS[1]
    elif score < 1.1:
        rank = RANKS[2]
    else:
        rank = RANKS[3]
    if ratio < 0.2 and rank[1] in ("YUSAENG", "AMHAENG"):
        rank = RANKS[1]                                # 체력 20% 미만은 승급 제한
    elapsed = max(day.day, 7)                        # 월초에는 며칠 치 지출로 과장되지 않게
    daily = (spent + pen) / elapsed                  # 하루 평균 체력 소모
    runout = None
    if hp <= 0:
        runout = day
    elif daily > 0 and hp / daily < days - day.day:
        runout = day + timedelta(days=int(hp / daily) + 1)
    month_end = budget - spent - spent / elapsed * (days - day.day)
    return {"spent": spent, "penalty": pen, "hp": hp, "hp_max": hp_max, "ratio": ratio,
            "score": score, "rank": rank[0], "code": rank[1], "balance": budget - spent,
            "month_end": int(month_end), "runout": runout, "days_left": days - day.day + 1}


def peer_gap(entries, bench):
    """내 카테고리 비중과 1인가구 평균 비중 비교"""
    total = sum(e["amount"] for e in entries)
    mine = {c: sum(e["amount"] for e in entries if e["category"] == c) for c in CATEGORIES}
    rows = []
    for c in CATEGORIES:
        peer = float(bench.loc[bench["category"] == c, "share"].iloc[0])
        my = mine[c] / total if total else 0.0
        rows.append({"category": c, "mine": my * 100, "peer": peer * 100, "gap": (my - peer) * 100})
    return pd.DataFrame(rows)


def coach_line(coach, entry, st_, gap, name, dest):
    item, amt = entry["item"], f"{entry['amount']:,}원"
    g = float(gap.loc[gap["category"] == entry["category"], "gap"].iloc[0])
    fact = f"{entry['category']} 비중이 평균보다 {abs(g):.0f}%p {'높' if g >= 0 else '낮'}"
    left = f"{max(st_['hp'], 0):,}원"
    kind = "danger" if st_["ratio"] < 0.2 else "bad" if entry["impulse"] else "good"
    lines = {
        "서당 훈장님": {
            "bad": [f"네 이놈 {name}! {item}에 {amt}이라니! {fact}구나. 같이 {dest} 갈 친구들 보기 부끄럽지도 않느냐!",
                    f"어허! {amt}이 뉘 집 개 이름이더냐! 친구들이 {dest}에서 기다리는데 남은 체력이 {left}이니라!"],
            "good": [f"음, {item}은 써야 할 곳에 쓴 것이니 회초리는 거두마. 남은 체력 {left}을 지키거라."],
            "danger": [f"체력이 바닥이니라! 남은 {left}! 친구들과 {dest} 가려거든 당장 지갑을 봉하거라!"]},
        "호조판서": {
            "bad": [f"아뢰오. {fact}소. {item} {amt}은 여행 자금에 부담이 크오.",
                    f"장부를 보니 {fact}소. 남은 {st_['days_left']}일을 {left}으로 버텨야 하오."],
            "good": [f"{item} {amt}, 정상 집행이오. 남은 {st_['days_left']}일간 하루 {max(st_['hp'], 0) // st_['days_left']:,}원이 한도요."],
            "danger": [f"비상이오! 체력이 {st_['ratio']:.0%}뿐이오. 지출 동결을 청하오."]},
        "주모": {
            "bad": [f"에구, {name} 오늘 고단했구먼. {item} 맛있게 먹었으면 됐소. 대신 내일은 아껴 {dest} 가야지!",
                    f"{amt} 썼구려. 괜찮아, 다음 끼니는 집밥으로 채우면 되지."],
            "good": [f"{item}은 꼭 필요한 거지. 알뜰하게 잘 살고 있구먼!"],
            "danger": [f"아이고, 체력이 {left}밖에 안 남았소. 며칠만 나랑 같이 버텨봅시다."]},
    }
    return random.choice(lines[coach][kind])


HANA_CARD_URL = "https://apps.apple.com/kr/app/%ED%95%98%EB%82%98%EB%A8%B8%EB%8B%88-hana-money/id1038288833"
MOVING_URL = "https://www.newspim.com/news/view/20260701001249"
TRAVEL_SAVING_URL = "https://kebhana.com/cont/mall/mall08/mall0801/mall080102/1495010_115157.jsp"
NAEMAM_URL = "https://kebhana.com/cont/mall/mall08/mall0801/mall080102/1461831_115157.jsp"


def products(st_, gap, theme_key):
    """지출 상황과 여행지에 맞춘 하나은행·하나카드 상품 추천. (제목, 추천 이유, 핵심 혜택, 링크)
    금리·혜택은 수시로 바뀌므로 숫자 금리는 적지 않고 공식 안내 확인을 안내한다."""
    out = []
    cafe = float(gap.loc[gap["category"] == CAFE, "gap"].iloc[0])
    if cafe > 0:
        out.append(("하나카드 무빙카드", f"{CAFE} 지출 비중이 평균보다 {cafe:.0f}%p 높아요",
                    "'플레이' 모드로 커피·편의점·배달 혜택, 3일 연속 결제 시 적립 2배", MOVING_URL))
    if theme_key != "kr":
        out.append(("하나카드 트래블로그 (체크카드)", "해외 여행 자금을 쓸 때 수수료를 아낄 수 있어요",
                    "무료 환전(환율 우대 100%) · 해외 결제 수수료 면제 · 해외 ATM 인출 수수료 면제", HANA_CARD_URL))
        if st_["code"] in ("YUSAENG", "AMHAENG"):
            out.append(("하나은행 트래블로그 여행 적금", "이번 달 방어에 성공했어요. 남은 돈을 여행 자금으로 모아 보세요",
                        "트래블로그 카드 사용 실적에 따라 우대금리 (하나원큐 전용, 월 1만~50만원)", TRAVEL_SAVING_URL))
    if theme_key == "kr" or st_["ratio"] < 0.2:
        why = ("체력이 20% 아래예요. 소액부터 꾸준히 모아 보세요" if st_["ratio"] < 0.2
               else "국내 여행 자금을 원하는 금액·만기로 직접 설계해 보세요")
        out.append(("하나은행 내맘적금", why, "저축 금액·만기일·자동이체를 직접 설정하는 자유적립 적금", NAEMAM_URL))
    out.append(("하나머니 여행 정산 (트래블로그 앱)", "친구들과 함께 가는 여행이라 정산이 필요해요",
                "친구 전화번호만으로 원화·외화 정산·송금, 여행 후 여행가계부 자동 기록", HANA_CARD_URL))
    return out[:4]


def battle_code(st_, theme_key):
    return f"{theme_key.upper()}-{st_['code']}-{st_['ratio'] * 100:.0f}%"


def parse_code(code):
    m = re.fullmatch(r"(KR|JP|EU)-(HANRYANG|SEOSAENG|YUSAENG|AMHAENG)-(\d{1,3})%", code.strip().upper())
    return (m.group(1), m.group(2), int(m.group(3))) if m and int(m.group(3)) <= 100 else None


def sample_ledger(day=None):
    day = day or today()
    rows = [("마트 장보기", 32000, "장보기"), ("스타벅스 아메리카노", 4500, CAFE), ("지하철 요금", 15000, "교통·통신"),
            ("야식 배달 치킨", 24000, CAFE), ("편의점 간식", 6800, CAFE), ("휴대폰 요금", 33000, "교통·통신"),
            ("올리브영 화장품", 27000, "쇼핑"), ("배달 마라탕", 21000, CAFE), ("전기요금", 18000, "주거·공과금"),
            ("영화 관람", 15000, "여가·문화"), ("카페 라떼", 5500, CAFE), ("버스 교통카드", 20000, "교통·통신")]
    start = max(1, day.day - 13)
    span = day.day - start
    return [{"date": date(day.year, day.month, start + round(i * span / (len(rows) - 1))).isoformat(),
             "item": t, "amount": a, "category": c, "impulse": c == CAFE}
            for i, (t, a, c) in enumerate(rows)]


# ---------------- 여행 금융 플랜 ----------------
TAX = 0.154                                          # 이자소득세 15.4%
CARD_FEE = 1.2                                       # 일반 카드 해외결제 수수료(국제브랜드 1.0% + 해외서비스 0.2%)
DAILY_COST = {"kr": 120_000, "jp": 250_000, "eu": 350_000}   # 여행 1일 1인 예상 비용(가정, 항공권 제외)


def deposit_interest(monthly, months, rate):
    """적금 세후 이자. 매월 같은 금액을 넣는 단리 근사 (월 납입액 x n(n+1)/2 x 연이율/12)."""
    return monthly * months * (months + 1) / 2 * rate / 100 / 12 * (1 - TAX)


def savings_plan(goal, saved, months, monthly, rate):
    """목표까지 필요한 월 저축액(이자 제외/반영)과, 입력한 월 저축액으로 출발 시점에 모이는 금액."""
    gap = max(goal - saved, 0)
    factor = months + months * (months + 1) / 2 * rate / 100 / 12 * (1 - TAX)
    need_plain = gap / months
    need_rate = gap / factor
    interest = deposit_interest(monthly, months, rate)
    final = saved + monthly * months + interest
    return {"gap": int(gap), "need_plain": int(round(need_plain)), "need_rate": int(round(need_rate)),
            "interest": int(round(interest)), "final": int(round(final)),
            "pct": final / goal if goal else 0.0, "short": int(max(goal - final, 0))}


def savings_curve(saved, monthly, months, rate):
    """월별 누적 금액: (이자 포함, 이자 제외)"""
    with_i = [saved + monthly * k + deposit_interest(monthly, k, rate) for k in range(months + 1)]
    plain = [saved + monthly * k for k in range(months + 1)]
    return with_i, plain


def opportunity(entries, day, daily_cost, goal):
    """충동소비를 여행 일수·목표 달성률로 환산"""
    days = calendar.monthrange(day.year, day.month)[1]
    so_far = sum(e["amount"] for e in entries if e["impulse"])
    month_est = so_far / max(day.day, 7) * days      # 이번 달 예상 충동소비
    year = month_est * 12
    return {"so_far": int(so_far), "month": int(month_est), "year": int(year),
            "trip_days": year / daily_cost, "goal_pct": year / goal if goal else 0.0,
            "half_year": int(year / 2), "half_days": year / 2 / daily_cost}


def fx_compare(amount, card_share, cash_spread):
    """일반 환전·해외결제 vs 트래블로그(환율우대 100%, 해외 수수료 면제) 수수료 비교.
    cash_spread는 일반 환전 시 은행에 내는 환전 수수료율(%)로 사용자가 조정하는 가정값."""
    card = amount * card_share
    cash = amount - card
    normal = card * CARD_FEE / 100 + cash * cash_spread / 100
    return {"normal": int(round(normal)), "travelog": 0, "saved": int(round(normal))}
