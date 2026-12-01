import sys, time, statistics
sys.argv=['x']; exec(open('비교.py').read().split("d2, d3 = ")[0])
d2, d3 = V2.미분판정기(), V3.판정틀()
def per(f, R, off):
    t = time.perf_counter()
    for i in range(R): f(i + off)
    return (time.perf_counter() - t) / R * 1e6
res = {k: [] for k in ["warm v2","warm v3","warm 맨손","cold v2","cold v3","cold 맨손"]}
off = 0
for rnd in range(7):
    res["warm v2"].append(per(lambda i: d2.실행(2j,2000,0.3,6), 1500, 0))
    res["warm v3"].append(per(lambda i: d3.판정(2j,2000,0.3,6), 1500, 0))
    res["warm 맨손"].append(per(lambda i: 맨손(2j,2000,0.3,6), 1500, 0))
    off += 1000
    res["cold v2"].append(per(lambda i: d2.실행(2j,2000,0.1+i*1e-7,6), 500, off))
    res["cold v3"].append(per(lambda i: d3.판정(2j,2000,0.1+i*1e-7,6), 500, off+10**5))
    res["cold 맨손"].append(per(lambda i: 맨손(2j,2000,0.1+i*1e-7,6), 500, off+2*10**5))
for k, v in res.items(): print(k, "중앙값", round(statistics.median(v), 1), "us  (범위", round(min(v),1), "~", round(max(v),1), ")")
