from pathlib import Path

import pytest

import config
import main


def 소비행(금액):
    return {"날짜": "2026-05-09", "분류": "교육", "금액": 금액}


# 1. 정상 테스트
def test_정상_결제와_환불의_부호를_유지한다():
    행들 = [소비행("70000"), 소비행("-50000")]
    남김, 버림 = main.정제(행들, config.설정())

    assert [값 for 날짜, 분류, 값 in 남김] == [70000, -50000]
    assert sum(버림.values()) == 0


# 2. 예외 테스트
def test_없는_CSV를_읽으면_파일_오류가_발생한다(tmp_path):
    with pytest.raises(FileNotFoundError):
        main.읽기(tmp_path / "없는파일.csv")


# 3. 예외 테스트
def test_빈칸과_문자는_서로_다른_사유로_제외한다():
    행들 = [소비행(""), 소비행("  "), 소비행("오만원")]
    남김, 버림 = main.정제(행들, config.설정())

    assert 남김 == []
    assert 버림 == {"수치가 비어 있음": 2, "숫자가 아님": 1, "범위 밖": 0}


# 4. 경계값 테스트
def test_경계값_환불한도와_0원과_결제한도를_포함한다():
    행들 = [소비행("-500000"), 소비행("0"), 소비행("500000")]
    남김, 버림 = main.정제(행들, config.설정())

    assert [값 for 날짜, 분류, 값 in 남김] == [-500000, 0, 500000]
    assert 버림["범위 밖"] == 0


# 5. 경계값 테스트
def test_한도를_1원_넘긴_결제와_환불은_제외한다():
    행들 = [소비행("500001"), 소비행("-500001")]
    남김, 버림 = main.정제(행들, config.설정())

    assert 남김 == []
    assert 버림["범위 밖"] == 2


# 6. 실제 데이터 검증
def test_소비기록에서_교육_환불_두_건이_순지출에_반영된다(capsys):
    설정 = config.설정()
    경로 = Path(__file__).parent / 설정["파일"]
    행들 = main.읽기(경로)
    남김, 버림 = main.정제(행들, 설정)

    assert len(행들) == 100
    assert len(남김) == 96
    assert 버림 == {"수치가 비어 있음": 4, "숫자가 아님": 0, "범위 밖": 0}

    # 교육 결제액에서 환불 두 건을 차감한다.
    main.분석하고_출력하기(남김, 설정)
    출력 = capsys.readouterr().out
    assert "교육 728,215 원" in " ".join(출력.split())