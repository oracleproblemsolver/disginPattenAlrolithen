"""모델 — 판정 도메인과 저장

  · 요청 하나 = 판정틀 인스턴스 하나 (요청끼리 상태를 공유하지 않음 → 스레드 안전)
  · 조합은 허용 목록의 기능만, 같은 칸 충돌은 거부 (정적 층의 충돌 검사 그대로)
  · 조합 클래스는 가속.특수화로 한 번 만들어 재사용 (생성검사를 통과한 소스만 exec)
  · 일괄 요청은 가속.일괄판정 — 요청(세션) 안에서만 같은 입력의 검문을 재사용하고 끝나면 버림
"""
import itertools
import os
import threading
import time

import 가속
import 핵심 as H
from 보안 import 저장소
from 조합 import 믹스인 as V

허용기능 = ("최빈", "해석", "소수", "합성", "완화")      # 요청마다 새 인스턴스라 상태·기록·프록시류는 노출하지 않음


class 판정모델:
    def __init__(self, db경로=None):
        self._클래스 = {}
        self._잠금 = threading.Lock()
        self._db경로 = db경로
        self._번호 = itertools.count(1)

    def 클래스(self, 기능들):
        """기능 조합 → 특수화된 판정틀 클래스 (허용·충돌 검사는 컨트롤러의 스키마 미들웨어가 먼저 했음)"""
        키 = tuple(sorted(기능들))
        cls = self._클래스.get(키)
        if cls is None:
            with self._잠금:
                cls = self._클래스.get(키)
                if cls is None:
                    믹스인들 = tuple(V.믹스인[f] for f in 기능들) or (H.판정틀,)
                    cls = 가속.특수화(type("요청조합_" + "_".join(키), 믹스인들, {}))
                    self._클래스[키] = cls
        return cls

    def 단건(self, 기능들, 일):
        return self.클래스(기능들)().판정(*일)

    def 일괄(self, 기능들, 일들):
        d = self.클래스(기능들)()
        r = 가속.일괄판정(d, 일들)
        return r if r is not None else [d.판정(*일) for 일 in 일들]

    # ── 저장소: 요청 기록 (key → value, JSON만, 매개변수 질의) ──
    def 기록(self, 경로, 상태, 소요ms):
        if self._db경로 is None:
            return []
        db = 저장소.열기(self._db경로)
        try:
            return 저장소.저장(db, "백엔드기록", [(f"요청.{os.getpid()}.{next(self._번호)}",
                                               {"경로": 경로, "상태": 상태, "ms": round(소요ms, 3),
                                                "시각": round(time.time(), 3)})])
        finally:
            db.close()
