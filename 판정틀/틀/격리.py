"""격리 — 판정을 별도 프로세스에서 (자원 상한 · 시간 상한 · 프로세스 병렬)

    격리판정(판정기클래스, 항목들, 초, 메모리, 주입)
        자식 프로세스에서 메모리 상한(RLIMIT_AS)·CPU 시간 상한(RLIMIT_CPU)을 걸고 일괄판정을 돌린다.
        부모는 '초'만 기다린다. 무한 루프·메모리 폭주·인터프리터를 죽이는 패턴도 부모는 멀쩡하고,
        결과는 자원초과(503) 값이 된다. 바이트코드 검사가 못 막는 실행 중 폭주를 막는 마지막 경계.
        관찰 상태는 자식에 남는다 (결과만 돌아온다) — 요청 하나 = 판정기 하나인 서버에 맞다.
    병렬일괄(판정기, 항목들, K)
        항목을 K조각으로 나눠 fork 한 자식 K개가 계산하고(GIL 밖에서 진짜 병렬), 부모가 입력 순서로 모아 관찰에 알린다.
        상태적·판정 범위 상태·캐시·실행 패턴이 없는 조합만 (판정틀.가속가능) — 그래서 결과가 순차와 같다.
POSIX(fork·resource) 전용. 다른 환경에서는 같은 프로세스에서 순차로 돈다 (결과는 같고 격리만 없다).
"""
import multiprocessing as mp
import os

from 틀.결과 import 사건, 자원초과, 칸오류

try:
    import resource
    _포크 = mp.get_context("fork")
except (ImportError, ValueError):                            # Windows 등: 격리 없이 같은 프로세스에서
    resource = _포크 = None


def _자식(연결, D, 주입, 항목들, 메모리, cpu초):
    try:
        resource.setrlimit(resource.RLIMIT_AS, (메모리, 메모리))
        resource.setrlimit(resource.RLIMIT_CPU, (cpu초, cpu초 + 1))
        연결.send(("결과", D(**주입).일괄판정(항목들)))
    except BaseException as e:                              # noqa: BLE001 — 자식의 어떤 실패도 부모에게 이름만
        try:
            연결.send(("오류", type(e).__name__))
        except BaseException:                               # noqa: BLE001
            pass
    finally:
        연결.close()
        os._exit(0)


def 격리판정(D, 항목들, 초=5.0, 메모리=2 * 1024 ** 3, 주입=None):
    항목들 = list(항목들)
    if _포크 is None:
        return D(**(주입 or {})).일괄판정(항목들)
    부모, 자식 = _포크.Pipe(duplex=False)
    p = _포크.Process(target=_자식, args=(자식, D, 주입 or {}, 항목들, 메모리, max(1, int(초) + 1)), daemon=True)
    p.start()
    자식.close()
    나온 = None
    if 부모.poll(초):
        try:
            나온 = 부모.recv()
        except (EOFError, OSError):
            나온 = None
    else:
        p.kill()
        p.join(1)
        부모.close()
        return [자원초과("시간", f"{초:g}초를 넘음") for _ in 항목들]
    p.join(1)
    부모.close()
    if 나온 is None:
        return [자원초과("자원", "자식 프로세스가 결과 없이 끝남 (메모리·CPU 상한)") for _ in 항목들]
    종류, 값 = 나온
    if 종류 == "결과":
        return 값
    if 값 == "MemoryError":
        return [자원초과("메모리", f"{메모리 / 1024 ** 3:g}GB 를 넘음") for _ in 항목들]
    return [칸오류("격리", f"격리 프로세스 예외 {값}") for _ in 항목들]


_대상 = [None]


def _조각(범위):
    판정기 = _대상[0]
    return 판정기.일괄판정([판정기._병렬항목[i] for i in range(*범위)])


def 병렬일괄(판정기, 항목들, K):
    if _포크 is None or K <= 1 or len(항목들) < 2 * K:
        return 판정기.일괄판정(항목들)
    _대상[0] = 판정기
    판정기._병렬항목 = 항목들
    경계 = [round(i * len(항목들) / K) for i in range(K + 1)]
    with _포크.Pool(K) as 풀:
        조각들 = 풀.map(_조각, list(zip(경계[:-1], 경계[1:])))
    _대상[0] = None
    del 판정기._병렬항목
    결과 = [r for 조각 in 조각들 for r in 조각]
    for x, r in zip(항목들, 결과):                            # 관찰: 부모에서 입력 순서로
        if not isinstance(x, 사건):
            판정기._판정알림(판정기._입구(x if isinstance(x, tuple) else (x, None, None, None)), r)
    return 결과
