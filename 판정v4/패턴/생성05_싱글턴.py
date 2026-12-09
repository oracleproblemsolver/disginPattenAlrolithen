"""싱글턴
    for 미분연산자      ← 상속
    if 독립시행         ← 여기: 분포는 프로세스에 하나뿐인 저장소(key→value)에서 꺼낸다
    try: 종속변수       ← 상속
    except: 예외처리    ← 상속
"""
from 핵심 import 분포_점화식, 판정틀


class 분포저장소:
    _유일 = None

    def __new__(cls):
        if cls._유일 is None:
            cls._유일 = super().__new__(cls)
            cls._유일.표 = {}
        return cls._유일

    def __call__(self, 횟수, 확률):
        키 = ("분포_점화식", 횟수, 확률)                    # [결함수정] 구현 이름 포함
        d = self.표.get(키)
        if d is None:
            d = self.표[키] = 분포_점화식(횟수, 확률)
        return d


def 시연():
    a = 판정틀(분포전략=분포저장소()).판정(2j, 2000, 0.3, 6)
    b = 판정틀(분포전략=분포저장소()).판정(3j, 2000, 0.3, 6)   # 다른 판정기, 같은 저장소
    assert 분포저장소() is 분포저장소() and len(분포저장소().표) == 1
    return {"a": a, "b": b, "저장된_분포": len(분포저장소().표)}
