"""Compare the demo's angular errors with the paper (arXiv 2504.15121 / ICRA 2026).

Pass criterion (fixed before the first full run):
  A. 3F2N subset (mean of the bundled knight and torus scenes), for every
     sigma in {0.1, 0.2, 0.3}: Affine CD s10 d8 < PCA 9x9, Affine Conv 9x9 < PCA 9x9,
     Affine Conv 9x9 < Cross and Affine CD < Cross (the ordering of paper Fig. 9).
  B. Sphere (paper Table III setup), sigma 0.2 and 1: Affine kxk < PCA kxk for
     k = 3, 5, 9, 15 ("with the same kernel size the affine-based method performs
     significantly better").
usage: evaluate.py results.tsv
"""
import csv
import math
import sys
from collections import defaultdict

# Fig. 9 (all 24 3F2N scenes), read off the plot, +-1 deg.
FIG9 = {
    "0.1": {"cd_s10d8": 23.0, "affine9": 27.0, "st_s10d8": 30.5, "pca9": 42.5, "cross": 47.5},
    "0.2": {"cd_s10d8": 28.5, "affine9": 33.0, "st_s10d8": 37.0, "pca9": 47.3, "cross": 52.5},
    "0.3": {"cd_s10d8": 32.2, "affine9": 36.7, "st_s10d8": 41.5, "pca9": 51.7, "cross": 54.8},
}
# Table III (sphere, 1024x1024).
TABLE3 = {
    "0.2": {"affine3": 19.15, "affine5": 6.92, "affine9": 2.22, "affine15": 0.97,
            "pca3": 27.44, "pca5": 11.22, "pca9": 3.62, "pca15": 1.55},
    "1": {"affine3": 51.74, "affine5": 30.52, "affine9": 10.47, "affine15": 3.94,
          "pca3": 50.36, "pca5": 42.85, "pca9": 35.30, "pca15": 24.42},
}
METHODS_A = ["cd_s10d8", "affine9", "st_s10d8", "pca9", "cross"]


def main():
    rows = list(csv.DictReader(open(sys.argv[1], encoding="ascii"), delimiter="\t"))
    a = defaultdict(dict)
    b = defaultdict(dict)
    for r in rows:
        val = float(r["err_deg"])
        if r["part"] == "A":
            a[(r["sigma"], r["method"])][r["scene"]] = val
        else:
            b[r["sigma"]][r["method"]] = val
    checks = []

    if a:
        print("\n[A] 3F2N subset: mean angular error (deg), mean of scenes; paper Fig. 9 (24 scenes) in ()")
        sigmas = sorted({k[0] for k in a}, key=float)
        print("sigma  " + "".join(f"{m:>18}" for m in METHODS_A))
        mean = {}
        for s in sigmas:
            line = f"{s:<6} "
            for m in METHODS_A:
                vals = list(a[(s, m)].values())
                mean[(s, m)] = sum(vals) / len(vals) if vals else math.nan
                ref = FIG9.get(s, {}).get(m)
                cell = f"{mean[(s, m)]:.2f}" + (f" ({ref:.1f})" if ref else "")
                line += f"{cell:>18}"
            print(line)
        for s in ("0.1", "0.2", "0.3"):
            if (s, "affine9") not in mean:
                continue
            for lo, hi in (("cd_s10d8", "pca9"), ("affine9", "pca9"),
                           ("affine9", "cross"), ("cd_s10d8", "cross")):
                ok = mean[(s, lo)] < mean[(s, hi)]
                checks.append(ok)
                print(f"  check A sigma={s}: {lo} {mean[(s, lo)]:.2f} < {hi} {mean[(s, hi)]:.2f}: "
                      f"{'ok' if ok else 'NO'}")

    if b:
        print("\n[B] Sphere: mean angular error (deg); paper Table III in ()")
        for s in sorted(b, key=float):
            for k in (3, 5, 9, 15):
                af, pc = b[s].get(f"affine{k}", math.nan), b[s].get(f"pca{k}", math.nan)
                ok = af < pc
                checks.append(ok)
                print(f"  sigma={s:<4} k={k:<2}: affine {af:6.2f} ({TABLE3[s][f'affine{k}']:5.2f})  "
                      f"pca {pc:6.2f} ({TABLE3[s][f'pca{k}']:5.2f})  affine<pca: {'ok' if ok else 'NO'}")

    passed = bool(checks) and all(checks)
    print(f"\n[demo] RESULT: {'PASS' if passed else 'FAIL'} ({sum(checks)}/{len(checks)} ordering checks hold)")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
