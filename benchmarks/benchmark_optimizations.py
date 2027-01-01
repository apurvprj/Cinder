
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "benchmark.cin"

EXPECTED = "49999995000000"
RUNS = 10

results = {}

for level in range(4):
    executable = ROOT / f"benchmark_O{level}.exe"

    print(f"\n========== O{level} ==========")

    # Compile
    start = time.perf_counter()

    compile_result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "cinder.py"),
            str(SOURCE),
            "-O", str(level),
            "-o", str(executable)
        ],
        capture_output=True,
        text=True,
        cwd=ROOT
    )

    compile_time = time.perf_counter() - start

    if compile_result.returncode != 0:
        print(compile_result.stdout)
        print(compile_result.stderr)
        sys.exit(1)

    print(f"Compile time: {compile_time:.4f} seconds")

    # Warm-up and verify
    warmup = subprocess.run(
        [str(executable)],
        capture_output=True,
        text=True
    )

    if warmup.returncode != 0 or warmup.stdout.strip() != EXPECTED:
        print("Incorrect output!")
        print(warmup.stdout)
        sys.exit(1)

    # Runtime measurements
    times = []

    for _ in range(RUNS):
        start = time.perf_counter()

        result = subprocess.run(
            [str(executable)],
            capture_output=True,
            text=True
        )

        elapsed = time.perf_counter() - start

        if result.returncode != 0 or result.stdout.strip() != EXPECTED:
            print("Runtime test failed!")
            sys.exit(1)

        times.append(elapsed)

    median = statistics.median(times)
    average = statistics.mean(times)

    results[level] = median

    print(f"Median runtime: {median * 1000:.3f} ms")
    print(f"Average runtime: {average * 1000:.3f} ms")

print("\n========== FINAL RESULTS ==========")

for level, runtime in results.items():
    print(f"O{level}: {runtime * 1000:.3f} ms")

fastest = min(results, key=results.get)

print(f"\nFastest: O{fastest}")
print("All benchmark outputs verified!")
