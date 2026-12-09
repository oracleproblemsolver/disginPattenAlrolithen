"""모델 — 패턴 이름으로 판정기를 고르고 판정한다. 요청 하나 = 판정기 인스턴스 하나 (요청끼리 상태를 나누지 않는다)."""
import time
from itertools import count

import 인증구간
import 틀
from 보안 import 저장소
from 패턴들 import 등록부

허용패턴 = {이름: P for 이름, P in 등록부.items() if not P.필요}      # 주입이 필요한 패턴(DB캐시·중재)은 HTTP로 열지 않는다


class 판정모델:
    def __init__(self, db경로=None, 격리초=None):
        self.db경로, self._클래스, self._번호, self.격리초 = db경로, {}, count(), 격리초

    def 판정기(self, 이름들):
        키 = tuple(이름들)
        if 키 not in self._클래스:
            self._클래스[키] = 틀.조합(*(허용패턴[x] for x in 이름들))
        return self._클래스[키]()

    def 단건(self, 이름들, 일):
        if self.격리초:                                      # 별도 프로세스 + 시간·메모리 상한 (무한 루프·폭주도 503 값으로)
            return 틀.격리판정(type(self.판정기(이름들)), [일], 초=self.격리초)[0]
        return self.판정기(이름들).판정(*일)

    def 일괄(self, 이름들, 일들):
        if self.격리초:
            return 틀.격리판정(type(self.판정기(이름들)), 일들, 초=self.격리초)
        return self.판정기(이름들).일괄판정(일들)

    def 인증(self, 이름들, 일, 범위, 층들):
        d = self.판정기(이름들)
        문제 = d._문제()
        return 문제 if 문제 is not None else 인증구간.인증(d, 일, 범위, 층들)

    def 기록(self, 경로, 상태, ms, 사유=None):
        if self.db경로 is None:
            return []
        키 = f"요청.{time.strftime('%Y%m%dT%H%M%S')}.{next(self._번호)}"
        return 저장소.기록("백엔드기록", [(키, {"경로": 경로[:100], "상태": 상태, "ms": round(ms, 3), "사유": 사유})],
                         비우기=False, 경로=self.db경로)
