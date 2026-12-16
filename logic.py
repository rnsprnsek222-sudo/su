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


CATEGORIES = ["장보기", "주막", "교통·통신", "주거·공과금", "쇼핑", "여가·문화", "기타"]
THEMES = {"한양·경주 식도락 (메인)": {"key": "kr", "goal": 800_000, "to": "경주"},
          "도쿄·오사카 료칸 (확장)": {"key": "jp", "goal": 1_200_000, "to": "오사카"},
          "파리·로마 배낭 (확장)": {"key": "eu", "goal": 2_500_000, "to": "로마"}}
HEROES = {"암행어사": {"img": "eosa", "desc": "방어형 · 주막 벌점 50% 감면"},
          "호조 서리": {"img": "seori", "desc": "균형형 · 장보기·주막 벌점 15% 감면"},
          "한량 선비": {"img": "seonbi", "desc": "하드모드 · 체력 +10만, 배달·야식 데미지 2배"}}
COACHES = {"서당 훈장님": {"img": "hunjang", "desc": "호통·팩폭형"},
           "호조판서": {"img": "panseo", "desc": "통계·데이터형"},
           "주모": {"img": "jumo", "desc": "공감·위로형"}}
NIGHT = re.compile("배달|야식|배민|요기요|쿠팡이츠")
PENALTY = 0.2                                        # 충동 소비 추가 벌점 비율


def today():
    return datetime.now(ZoneInfo("Asia/Seoul")).date()


def train_classifier():
    df = pd.read_csv(find("data", "phrases.csv"))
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
    df["share"] = df["amount"] / df["amount"].sum()
    return df


def penalty(entry, hero):
    """충동 소비에 붙는 게임용 벌점. 실제 잔액에는 영향이 없다."""
    if not entry["impulse"]:
        return 0
    amount, cat = entry["amount"], entry["category"]
    p = amount * PENALTY
    if hero == "암행어사" and cat == "주막":
        p *= 0.5
    elif hero == "호조 서리" and cat in ("장보기", "주막"):
        p *= 0.85
    elif hero == "한량 선비" and NIGHT.search(entry["item"]):
        p = amount                                   # 지출 + 벌점 = 데미지 2배
    return int(round(p))


def status(entries, budget, hero, day=None):
    day = day or today()
    days = calendar.monthrange(day.year, day.month)[1]
    spent = sum(e["amount"] for e in entries)
    pen = sum(penalty(e, hero) for e in entries)
    hp_max = budget + (100_000 if hero == "한량 선비" else 0)
    hp = hp_max - spent - pen
    ratio = max(hp, 0) / hp_max
    remain_ratio = (days - day.day + 1) / days
    score = ratio / remain_ratio
    if hp <= 0 or score < 0.6:
        rank = ("파산한 한량", "HANRYANG")
    elif score < 0.9:
        rank = ("초보 서생", "SEOSAENG")
    elif score < 1.1:
        rank = ("성균관 유생", "YUSAENG")
    else:
        rank = ("암행어사", "AMHAENG")
    if ratio < 0.2 and rank[0] in ("성균관 유생", "암행어사"):
        rank = ("초보 서생", "SEOSAENG")                # 체력 20% 미만은 승급 제한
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


def coach_line(coach, entry, st_, gap, name):
    item, amt = entry["item"], f"{entry['amount']:,}냥"
    g = float(gap.loc[gap["category"] == entry["category"], "gap"].iloc[0])
    fact = f"{entry['category']} 비중이 1인가구 평균보다 {abs(g):.0f}%p {'높' if g >= 0 else '낮'}"
    left = f"{max(st_['hp'], 0):,}냥"
    kind = "danger" if st_["ratio"] < 0.2 else "bad" if entry["impulse"] else "good"
    lines = {
        "서당 훈장님": {
            "bad": [f"네 이놈 {name}! {item}에 {amt}이라니! {fact}구나. 이러고도 한옥에서 잠을 자려 하느냐!",
                    f"어허! {amt}이 뉘 집 개 이름이더냐! 남은 체력이 {left}이니라!"],
            "good": [f"음, {item}은 써야 할 곳에 쓴 것이니 회초리는 거두마. 남은 체력 {left}을 지키거라."],
            "danger": [f"곳간이 바닥이니라! 남은 체력 {left}! 당장 지갑을 봉하지 못할까!"]},
        "호조판서": {
            "bad": [f"아뢰오. {fact}소. {item} {amt}은 국고에 부담이 크오.",
                    f"장부를 보니 {fact}소. 남은 {st_['days_left']}일을 {left}으로 버텨야 하오."],
            "good": [f"{item} {amt}, 정상 집행이오. 남은 {st_['days_left']}일간 하루 {max(st_['hp'], 0) // st_['days_left']:,}냥이 한도요."],
            "danger": [f"비상이오! 체력이 {st_['ratio']:.0%}뿐이오. 지출 동결을 청하오."]},
        "주모": {
            "bad": [f"에구, {name} 오늘 고단했구먼. {item} 맛있게 먹었으면 됐소. 대신 내일 찻값은 아껴보세!",
                    f"{amt} 썼구려. 괜찮아, 다음 끼니는 집밥으로 채우면 되지."],
            "good": [f"{item}은 꼭 필요한 거지. 알뜰하게 잘 살고 있구먼!"],
            "danger": [f"아이고, 곳간이 {left}밖에 안 남았소. 며칠만 나랑 버텨봅시다."]},
    }
    return random.choice(lines[coach][kind])


def products(st_, gap, theme_key, saved, goal):
    """초안의 4단계 전환 규칙. 모두 가상의 ○○은행 상품(예시)."""
    out = []
    jumak = float(gap.loc[gap["category"] == "주막", "gap"].iloc[0])
    if jumak > 0:
        out.append(("○○은행 주막 혜택 체크카드", f"주막 지출 비중이 평균보다 {jumak:.0f}%p 높아요", "배달·카페 청구할인"))
    if st_["rank"] == "암행어사":
        out.append(("○○은행 여행 파킹통장·26주 적금", "방어에 성공한 엽전을 따로 모을 때예요", "목표 달성 우대금리"))
    if theme_key != "kr" and saved >= goal * 0.5:
        out.append(("○○은행 트래블 외화통장·카드", "해외 여행 자금이 절반을 넘었어요", "환전 우대·해외결제 혜택"))
    if st_["ratio"] < 0.2:
        out.append(("○○은행 잔돈 세이프박스·한도 알림", "곳간 적색경보예요", "1,000원 미만 잔돈 자동 저축"))
    return out


def battle_code(st_, theme_key):
    return f"{theme_key.upper()}-{st_['code']}-{st_['ratio'] * 100:.0f}%"


def parse_code(code):
    m = re.fullmatch(r"(KR|JP|EU)-(HANRYANG|SEOSAENG|YUSAENG|AMHAENG)-(\d{1,3})%", code.strip().upper())
    return (m.group(1), m.group(2), int(m.group(3))) if m and int(m.group(3)) <= 100 else None


def sample_ledger(day=None):
    day = day or today()
    rows = [("마트 장보기", 32000, "장보기"), ("스타벅스 아메리카노", 4500, "주막"), ("지하철 요금", 15000, "교통·통신"),
            ("야식 배달 치킨", 24000, "주막"), ("편의점 간식", 6800, "주막"), ("휴대폰 요금", 33000, "교통·통신"),
            ("올리브영 화장품", 27000, "쇼핑"), ("배달 마라탕", 21000, "주막"), ("전기요금", 18000, "주거·공과금"),
            ("영화 관람", 15000, "여가·문화"), ("카페 라떼", 5500, "주막"), ("버스 교통카드", 20000, "교통·통신")]
    start = max(1, day.day - 13)
    span = day.day - start
    return [{"date": date(day.year, day.month, start + round(i * span / (len(rows) - 1))).isoformat(),
             "item": t, "amount": a, "category": c, "impulse": c == "주막"}
            for i, (t, a, c) in enumerate(rows)]
