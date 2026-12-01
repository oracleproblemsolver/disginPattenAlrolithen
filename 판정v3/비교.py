import sys, time, tracemalloc, importlib.util, math, glob
import numpy as np
def load(name, path):
    sys.path.insert(0, path)
    spec = importlib.util.spec_from_file_location(name, path + "/핵심.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    sys.path.pop(0); return m
V2 = load("v2", "../판정패턴"); V3 = load("v3", ".")

def 맨손(z, n, p, k):          # 패턴·클래스 없이 같은 계산
    r, φ = V3.파데(z * 1e-3, 2)
    d = V3.분포_점화식(n, p)
    N = V3.격자(n); w = d * V3.서로소_마스크(n, k); s = float(w.sum())
    h = np.cos(N * φ)
    if r != 1.0: h *= r ** N
    return float(w @ h) / s

def 순진(z, n, p, k, 표본=300, seed=0):   # 스텝 루프 + 몬테카를로
    rng = np.random.default_rng(seed); zz = complex(*[0,0]); acc = []
    s = (1 + z*1e-3/2 + (z*1e-3)**2/12) / (1 - z*1e-3/2 + (z*1e-3)**2/12)
    for _ in range(표본):
        m = rng.binomial(n, p)
        if math.gcd(m, k) != 1: continue
        y = 1+0j
        for _ in range(m): y *= s
        acc.append(y.real)
    return sum(acc)/len(acc)

def per(f, R):
    t = time.perf_counter()
    for i in range(R): f(i)
    return (time.perf_counter() - t) / R * 1e6

d2, d3 = V2.미분판정기(), V3.판정틀()
print("값 일치:", abs(d2.실행(2j,2000,0.3,6) - d3.판정(2j,2000,0.3,6)), abs(맨손(2j,2000,0.3,6) - d3.판정(2j,2000,0.3,6)))
R = 4000
for 이름, f in [("v2", lambda i: d2.실행(2j,2000,0.3,6)), ("v3", lambda i: d3.판정(2j,2000,0.3,6)), ("맨손", lambda i: 맨손(2j,2000,0.3,6))]:
    print("warm", 이름, round(per(f, R), 1), "us")
V2.분포_점화식.cache_clear(); V3.분포_점화식.cache_clear()
for 이름, f in [("v2", lambda i: d2.실행(2j,2000,0.1+i*1e-6,6)), ("v3", lambda i: d3.판정(2j,2000,0.2+i*1e-6,6)), ("맨손", lambda i: 맨손(2j,2000,0.3+i*1e-6,6))]:
    print("cold", 이름, round(per(f, 2000), 1), "us")
print("순진(루프+표본300)", round(per(lambda i: 순진(2j,2000,0.3,6), 3), 1), "us, 값", 순진(2j,2000,0.3,6), "정확", d3.판정(2j,2000,0.3,6))
# 효과 비용
R = 10**6
e2 = V2.통지(1.0); p2 = V2.판정기()
t=time.perf_counter()
for _ in range(R): p2.요청(V2.통지(1.0))
a=(time.perf_counter()-t)/R*1e9
p3 = V3.판정틀(); 통지3 = V3.통지
t=time.perf_counter()
for _ in range(R): p3.요청(통지3, 1.0)
b=(time.perf_counter()-t)/R*1e9
def 빈(x): return None
t=time.perf_counter()
for _ in range(R): 빈(1.0)
c=(time.perf_counter()-t)/R*1e9
print(f"효과 1회(생성+디스패치): v2 {a:.0f}ns, v3 {b:.0f}ns, 맨 함수호출 {c:.0f}ns")
print("효과 메모리: v2", sys.getsizeof(V2.통지(1.0)), "B/개, v3 0 B (인스턴스 없음)")
# 메모리 peak
for 이름, M, f in [("v2", V2, lambda: V2.미분판정기().실행(2j,2000,0.4321,6)), ("v3", V3, lambda: V3.판정틀().판정(2j,2000,0.4322,6))]:
    tracemalloc.start(); f(); cur, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
    print("메모리", 이름, "peak", round(peak/1024,1), "KB 잔류", round(cur/1024,1), "KB")
tracemalloc.start(); 맨손(2j,2000,0.4323,6); cur, peak = tracemalloc.get_traced_memory(); tracemalloc.stop()
print("메모리 맨손 peak", round(peak/1024,1))
