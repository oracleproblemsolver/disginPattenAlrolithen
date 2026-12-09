"""퍼사드
    판정틀·패턴·조합 규칙을 몰라도 함수 하나로 판정한다. for / if / try / except ← 틀
    이름으로 고른 패턴을 조합해 판정하고, 결과(값 또는 판정예외)를 그대로 돌려준다.
"""
from 틀 import 조합

집계들 = {"평균": None, "최빈": "최빈", "중앙값": "중앙값", "최악": "최악", "분산": "분산"}


def 판정하기(연산자, 횟수, 확률, 기준, 집계="평균", 허용=(), 완화=False):
    from 패턴들 import 등록부
    from 틀 import 조합거부
    이름들 = list(허용) + ([집계들[집계]] if 집계들.get(집계) else []) + (["완화"] if 완화 else [])
    if 집계 not in 집계들 or any(x not in 등록부 for x in 이름들):
        return 조합거부("퍼사드", f"집계는 {'·'.join(집계들)}, 허용은 {sorted(k for k in 등록부)} 가운데")
    return 조합(*(등록부[x] for x in 이름들))().판정(연산자, 횟수, 확률, 기준)


def 시연():
    a = 판정하기(2j, 2000, 0.3, 7)
    b = 판정하기(2j, 2000, 0.3, 7, 집계="최빈", 허용=("홀수",))
    c = 판정하기(2j, 10, 1.0, 10, 완화=True)
    d = 판정하기(2j, 10, 0.5, 7, 집계="없는집계")
    assert isinstance(a, float) and isinstance(b, float) and isinstance(c, float) and type(d).__name__ == "조합거부"
    _ = 조합
    return {"평균": a, "최빈·홀수": b, "완화": c}
