
import statistics
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "benchmark.cin"
EXECUTABLE = ROOT / "benchmark.exe"

EXPECTED = "49999995000000"

COMPILE_RUNS = 5
RUNTIME_RUNS = 10


def run_command(command):
    return subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True
    )


def main():
    compile_times = []
    runtime_times = []

    print("=== Cinder Benchmark ===\n")

    # Compilation benchmark
    print("[1/2] Measuring compilation time...")

    for i in range(COMPILE_RUNS):
        start = time.perf_counter()

        result = run_command([
            sys.executable,
            str(ROOT / "cinder.py"),
            str(SOURCE)
        ])

        elapsed = time.perf_counter() - start

        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr)
            sys.exit(1)

        compile_times.append(elapsed)
        print(f"Build {i + 1}: {elapsed:.4f} seconds")

    # Runtime warm-up
    print("\nWarming up executable...")

    warmup = run_command([str(EXECUTABLE)])

    if warmup.returncode != 0 or warmup.stdout.strip() != EXPECTED:
        print("Warm-up failed or produced an incorrect result.")
        print(warmup.stdout)
        sys.exit(1)

    # Runtime benchmark
    print("\n[2/2] Measuring runtime...")

    for i in range(RUNTIME_RUNS):
        start = time.perf_counter()

        result = run_command([str(EXECUTABLE)])

        elapsed = time.perf_counter() - start

        if result.returncode != 0 or result.stdout.strip() != EXPECTED:
            print("Runtime test failed.")
            print(result.stdout)
            sys.exit(1)

        runtime_times.append(elapsed)
        print(f"Run {i + 1}: {elapsed:.6f} seconds")

    # Results
    print("\n========== RESULTS ==========")

    print("\nCompilation:")
    print(f"Median: {statistics.median(compile_times):.4f} seconds")
    print(f"Average: {statistics.mean(compile_times):.4f} seconds")

    print("\nRuntime:")
    print(f"Median: {statistics.median(runtime_times):.6f} seconds")
    print(f"Average: {statistics.mean(runtime_times):.6f} seconds")

    print("\nAll benchmark results verified successfully!")


if __name__ == "__main__":
    main()
