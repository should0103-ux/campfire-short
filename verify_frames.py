# Fail loudly if any frame in 1..N is missing (a silent gap becomes a frozen video).
import os, sys
d, n = sys.argv[1], int(sys.argv[2])
have = {f for f in os.listdir(d) if f.startswith("k_") and f.endswith(".png")}
missing = [i for i in range(1, n + 1) if f"k_{i:04d}.png" not in have]
print(f"frames on disk: {len(have)}  expected: {n}  missing: {len(missing)}")
if missing:
    print("first missing:", missing[:15])
    sys.exit(1)
print("ALL FRAMES PRESENT")
