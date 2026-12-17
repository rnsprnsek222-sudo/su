"""엽전 사수대 - 계산 규칙, 분류 모델, 코치 대사"""
import calendar
import json
import math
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


# 금융상품은 코드가 아니라 이 목록만 고치면 바뀐다. 금리 숫자는 수시로 변해서 일부러 적지 않는다.
PRODUCTS = {
    "challenge": {"bank": "케이뱅크", "name": "챌린지박스", "url": "https://www.kbanknow.com/k/fFoSMv2",
                  "benefit": "목표 금액(1만~500만원)과 기간(30~200일)을 정하면 매주 넣을 금액을 자동 계산해 이체. 못 낸 주는 남은 회차에 자동 조정"},
    "free": {"bank": "토스뱅크", "name": "자유적금", "url": "https://www.tossbank.com/product-service/savings/savings-freedom",
             "benefit": "1원부터 월 최대 300만원까지 자유 납입, 해지 없이 최대 2회 미리 빼기, 자동이체 우대금리"},
    "pocket": {"bank": "토스뱅크", "name": "나눠모으기 통장", "url": "https://www.tossbank.com/articles/savings-account",
               "benefit": "카드결제 잔돈·캐시백·계좌 잔돈·정기 모으기를 자동으로 적립"},
    "fx": {"bank": "토스뱅크", "name": "외화통장 + 체크카드", "url": "https://www.tossbank.com/articles/fx2",
           "benefit": "17종 통화 환전 수수료 무료, 해외 결제·현금인출 수수료 면제(외화통장을 해외 결제계좌로 연결 필요, 현지 ATM 수수료는 별도)"},
}


def recommend(st_, gap, theme_key, days_to, income, weekly=0, impulse_count=0):
    """여행 일정·수입 형태·소비 습관에 맞춘 상품 매칭. [{bank, name, why, benefit, url}]"""
    cafe = float(gap.loc[gap["category"] == CAFE, "gap"].iloc[0])
    fit = 30 <= days_to <= 200                          # 챌린지박스 목표 기간 범위
    picks = []
    if fit:
        picks.append(("challenge", f"출발까지 {days_to}일이라 기간(30~200일)에 맞아요. 지금 계산으론 매주 {weekly:,}원이에요"))
    if income == "불규칙":
        picks.append(("free", "알바비처럼 수입이 들쭉날쭉하면 1원부터 추가 납입하고, 급하면 미리 뺄 수 있는 적금이 맞아요"))
    elif not fit:
        why = (f"출발까지 {days_to}일이라 챌린지박스 기간(30~200일)보다 길어요. 월 단위로 넉넉히 모아 보세요"
               if days_to > 200 else "출발이 한 달 안이라 소액 자유 납입이 맞아요")
        picks.append(("free", why))
    if impulse_count > 0 or cafe > 0:
        picks.append(("pocket", f"충동소비 {impulse_count}건, {CAFE} 비중 {cafe:+.0f}%p. 카드 잔돈·캐시백을 여행 통장으로 자동 적립해요"))
    if theme_key != "kr":
        picks.append(("fx", "해외 여행이라 환전·결제 수수료를 아낄 수 있어요"))
    return [{**PRODUCTS[k], "why": w} for k, w in picks[:4]]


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


# ---------------- 여행 금융 플랜 (주 단위 역산 · 저금통 · 수수료) ----------------
TAX = 0.154                                          # 이자소득세 15.4%
CARD_FEE = 1.2                                       # 일반 카드 해외결제 수수료(국제브랜드 1.0% + 해외서비스 0.2%)
DAILY_COST = {"kr": 120_000, "jp": 250_000, "eu": 350_000}   # 여행 1일 1인 예상 비용(가정, 항공권 제외)
INCOMES = ["정기", "불규칙"]


def weeks_until(depart, day):
    """(남은 일수, 남은 주수). 주수는 올림, 최소 1주."""
    days = (depart - day).days
    return days, max(math.ceil(days / 7), 1)


def weekly_interest(weekly, k, rate):
    """매주 같은 금액을 k주 넣었을 때의 세후 이자(단리 근사)."""
    return weekly * k * (k + 1) / 2 * rate / 100 / 52 * (1 - TAX)


def weekly_need(goal, have, weeks, rate):
    """목표까지 매주 넣어야 하는 금액(이자 반영, 원 단위 올림)."""
    gap = max(goal - have, 0)
    if gap == 0:
        return 0
    factor = weeks + weeks * (weeks + 1) / 2 * rate / 100 / 52 * (1 - TAX)
    return int(math.ceil(gap / factor))


def weekly_plan(goal, have, weeks, rate, capacity=0):
    """필요 주간 금액과, 내 저금 가능액(capacity)으로 출발 시점에 모이는 금액."""
    gap = max(goal - have, 0)
    final = have + capacity * weeks + weekly_interest(capacity, weeks, rate)
    return {"gap": int(gap), "need_plain": int(math.ceil(gap / weeks)) if gap else 0,
            "need": weekly_need(goal, have, weeks, rate), "final": int(round(final)),
            "pct": final / goal if goal else 0.0}


def weekly_curve(have, weekly, weeks, rate):
    return [have + weekly * k + weekly_interest(weekly, k, rate) for k in range(weeks + 1)]


def reschedule(goal, have, weeks, rate, skipped=False, withdraw=0):
    """이번 주를 못 넣었거나 일부를 미리 뺐을 때 다음 주부터 필요한 금액"""
    withdraw = min(max(withdraw, 0), have)
    new_have = have - withdraw
    weeks_left = max(weeks - 1, 1) if skipped else weeks
    base = weekly_need(goal, have, weeks, rate)
    new = weekly_need(goal, new_have, weeks_left, rate)
    return {"base": base, "new": new, "diff": new - base, "weeks_left": weeks_left, "new_have": new_have}


def change_of(amount, unit=1000):
    """결제액을 unit 단위로 올렸을 때 남는 잔돈"""
    return (-int(amount)) % unit


def piggy(entries, mode, unit=1000):
    """여행 저금통 권장 적립액 = 충동소비 페널티 + 카드결제 잔돈. 실제 이체는 은행 앱에서 한다."""
    pen = sum(penalty(e, mode) for e in entries)
    change = sum(change_of(e["amount"], unit) for e in entries)
    return {"penalty": pen, "change": change, "total": pen + change}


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
    """일반 환전·해외결제 vs 토스뱅크 외화통장(환전 수수료 0, 해외결제 수수료 면제) 수수료 비교.
    cash_spread는 일반 환전 시 은행에 내는 환전 수수료율(%)로 사용자가 조정하는 가정값."""
    card = amount * card_share
    cash = amount - card
    normal = card * CARD_FEE / 100 + cash * cash_spread / 100
    return {"normal": int(round(normal)), "toss": 0, "saved": int(round(normal))}


# ---------------- 저장 / 불러오기 ----------------
def dump_save(profile, ledger, piggy_done):
    return json.dumps({"version": 1, "profile": profile, "ledger": ledger, "piggy_done": int(piggy_done)},
                      ensure_ascii=False, indent=1)


def _int(v, lo, hi, name):
    if isinstance(v, bool) or not isinstance(v, int) or not lo <= v <= hi:
        raise ValueError(f"{name} 값이 올바르지 않아요")
    return v


def load_save(text):
    """저장 파일을 검증해서 (profile, ledger, piggy_done)로 돌려준다. 잘못된 파일이면 ValueError."""
    try:
        data = json.loads(text)
        p, rows = data["profile"], data["ledger"]
    except (ValueError, KeyError, TypeError):
        raise ValueError("저장 파일 형식이 아니에요")
    if not isinstance(p, dict) or not isinstance(rows, list) or len(rows) > 2000:
        raise ValueError("저장 파일 형식이 아니에요")
    if p.get("theme") not in THEMES or p.get("mode") not in MODES or p.get("coach") not in COACHES:
        raise ValueError("여행지·난이도·코치 값이 올바르지 않아요")
    depart = p.get("depart")
    if depart:
        try:
            date.fromisoformat(depart)
        except (ValueError, TypeError):
            raise ValueError("출발일 형식이 올바르지 않아요")
    profile = {"theme": p["theme"], "mode": p["mode"], "coach": p["coach"],
               "name": str(p.get("name") or "김서방")[:10],
               "budget": _int(p.get("budget"), 100_000, 10_000_000, "이번 달 예산"),
               "goal": _int(p.get("goal"), 100_000, 20_000_000, "목표 여행 예산"),
               "saved": _int(p.get("saved"), 0, 20_000_000, "모은 여행 자금"),
               "depart": depart or "", "income": p.get("income") if p.get("income") in INCOMES else "정기"}
    ledger = []
    for r in rows:
        try:
            date.fromisoformat(r["date"])
            ok = r["category"] in CATEGORIES and isinstance(r["impulse"], bool)
            amount = _int(r["amount"], 1, 10_000_000, "금액")
            item = str(r["item"]).strip()[:30]
        except (KeyError, TypeError, ValueError):
            raise ValueError("지출 기록 형식이 올바르지 않아요")
        if not ok or not item:
            raise ValueError("지출 기록 형식이 올바르지 않아요")
        ledger.append({"date": r["date"], "item": item, "amount": amount, "category": r["category"], "impulse": r["impulse"]})
    return profile, ledger, _int(data.get("piggy_done", 0), 0, 1_000_000_000, "저금통 이체액")
