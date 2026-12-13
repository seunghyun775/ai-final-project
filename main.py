"""소비기록 분석 프로그램"""
import argparse
import csv

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    with open(경로, encoding="utf-8") as f:
        for 행 in csv.DictReader(f):
            행들.append(행)
    return 행들


def 정제(행들, 설정):
    """잘못된 데이터를 걸러낸다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        최솟값 = 0
        if 설정["이름"] == "소비기록":
            최솟값 = -설정["최댓값"]

        if 값 < 최솟값 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별 합계, 건수, 최댓값을 한 번에 계산한다."""
    결과 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = {"합계": 0, "건수": 0, "최댓값": 값}

        통계 = 결과[분류]
        통계["합계"] += 값
        통계["건수"] += 1
        통계["최댓값"] = max(통계["최댓값"], 값)

    return 결과


def 표_찍기(묶음, 항목, 단위):
    """값이 큰 분류부터 출력한다."""
    print()
    print("[분류별 %s]" % 항목)

    for 분류 in sorted(묶음, key=lambda 이름: 묶음[이름][항목], reverse=True):
        값 = 묶음[분류][항목]
        print("  %-12s %10s %s" % (분류, format(값, ","), 단위))


def 분석하고_출력하기(남김, 설정):
    """계산한 결과를 화면에 출력한다."""
    단위 = 설정["단위"]
    묶음 = 묶기(남김)

    표_찍기(묶음, "합계", 단위)
    표_찍기(묶음, "건수", "건")
    표_찍기(묶음, "최댓값", 단위)

    print()
    if 남김:
        전체합 = sum(통계["합계"] for 통계 in 묶음.values())
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")


# 새로 추가한 기능 1. 과소비 분석
def 과소비_분석(남김, 기준):
    """기준 금액을 초과하는 결제를 분리한다."""
    제외할_결제 = []
    제외_후 = []

    for 거래 in 남김:
        날짜, 분류, 금액 = 거래

        if 금액 > 기준:
            제외할_결제.append(거래)
        else:
            제외_후.append(거래)

    print(f"\n[한 건에 {기준:,}원 초과한 결제]")

    for 날짜, 분류, 금액 in 제외할_결제:
        print(f"{날짜}  {분류}  {금액:,}원")

    순지출 = sum(금액 for 날짜, 분류, 금액 in 남김)
    제외액 = sum(금액 for 날짜, 분류, 금액 in 제외할_결제)

    print(f"기준 초과 결제: {len(제외할_결제)}건")
    print(f"기존 순지출: {순지출:,}원")
    print(f"해당 결제 전액 제외 시 순지출: {순지출 - 제외액:,}원")
    print(f"예상 절약액: {제외액:,}원 (환불 유지)")

    if 남김:
        그래프_저장(묶기(남김), 묶기(제외_후), 기준)


# 새로 추가한 기능 2. 그래프 생성
def 그래프_저장(기존, 제외후, 기준):
    """과소비 제외 전후를 막대그래프로 비교한다."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    # 한글 글꼴 설정
    for 글꼴 in ["Malgun Gothic", "AppleGothic",
                 "Noto Sans CJK KR", "Noto Sans CJK JP"]:
        if 글꼴 in font_manager.get_font_names():
            plt.rcParams["font.family"] = 글꼴
            break

    plt.rcParams["axes.unicode_minus"] = False

    # 분류별 합계 계산
    분류들 = sorted(
        기존,
        key=lambda 이름: 기존[이름]["합계"],
        reverse=True
    )

    전 = [기존[이름]["합계"] for 이름 in 분류들]
    후 = [제외후[이름]["합계"] if 이름 in 제외후 else 0
         for 이름 in 분류들]

    위치 = range(len(분류들))
    그림, 축 = plt.subplots(figsize=(10, 6))

    # 두 종류의 막대그래프 생성
    for 값들, 간격, 색, 설명 in [
        (전, -0.18, "#25476A", "기존 순지출"),
        (후, 0.18, "#138578", "결제 제외 후")
    ]:
        막대 = 축.barh(
            [i + 간격 for i in 위치],
            값들,
            height=0.32,
            color=색,
            label=설명
        )

        축.bar_label(
            막대,
            labels=[f"{값:,}원" for 값 in 값들],
            padding=5
        )

    # 그래프 디자인 설정
    축.set_yticks(위치, 분류들, fontsize=12)
    축.invert_yaxis()
    축.set_xticks([])
    축.spines[:].set_visible(False)
    축.tick_params(length=0)
    축.axvline(0, color="#AAB4BD", linewidth=0.8)

    왼쪽 = min(0, min(후))
    오른쪽 = max(0, max(전))
    여백 = max(1, (오른쪽 - 왼쪽) * 0.2)

    if 왼쪽 < 0:
        왼쪽 -= 여백

    축.set_xlim(왼쪽, 오른쪽 + 여백)

    축.set_title(
        f"{기준:,}원 초과 결제를 제외하면 분류별 순지출은?",
        fontsize=17,
        pad=18
    )

    축.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.01),
        ncol=2,
        frameon=False
    )

    그림.tight_layout()

    # 그래프 이미지 저장
    경로 = f"소비비교_{기준}.png"
    그림.savefig(경로, dpi=150, bbox_inches="tight")
    plt.close(그림)

    print(f"그래프 저장: {경로}")


def main(기준=100000):
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)

    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)

    if 설정["이름"] == "소비기록":
        과소비_분석(남김, 기준)


if __name__ == "__main__":
    명령 = argparse.ArgumentParser(
        description="건당 기준 금액을 초과하는 결제를 분석합니다."
    )

    명령.add_argument(
        "기준",
        nargs="?",
        type=int,
        default=100000,
        help="기준 금액(원), 기본 100000"
    )

    인자 = 명령.parse_args()

    if 인자.기준 < 0:
        명령.error("기준 금액은 0 이상의 정수로 입력하세요.")

    main(인자.기준)