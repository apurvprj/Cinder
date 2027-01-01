
import subprocess
import time
import statistics

EXPECTED = "49999995000000"
RUNS = 20

PROGRAMS = {
    "Cinder O1": "benchmark.exe",
    "C++ O2": "benchmark_cpp.exe",
}


def run_program(executable):
    start = time.perf_counter()

    result = subprocess.run(
        [f".\\{executable}"],
        capture_output=True,
        text=True,
        check=True
    )

    elapsed = time.perf_counter() - start

    if result.stdout.strip() != EXPECTED:
        raise RuntimeError(
            f"{executable} produced incorrect output: {result.stdout}"
        )

    return elapsed


results = {}

for name, executable in PROGRAMS.items():
    print(f"\n========== {name} ==========")

    # Warm-up
    run_program(executable)

    times = []

    for i in range(RUNS):
        elapsed = run_program(executable)
        times.append(elapsed)

        print(f"Run {i + 1}: {elapsed * 1000:.3f} ms")

    median = statistics.median(times)
    average = statistics.mean(times)

    results[name] = median

    print(f"Median:  {median * 1000:.3f} ms")
    print(f"Average: {average * 1000:.3f} ms")


cinder = results["Cinder O1"]
cpp = results["C++ O2"]

print("\n========== FINAL COMPARISON ==========")
print(f"Cinder O1: {cinder * 1000:.3f} ms")
print(f"C++ O2:    {cpp * 1000:.3f} ms")

if cinder < cpp:
    print(f"\nCinder is {cpp / cinder:.2f}x faster in this benchmark.")
elif cpp < cinder:
    print(f"\nC++ is {cinder / cpp:.2f}x faster in this benchmark.")
else:
    print("\nBoth have the same median runtime.")

print("\nAll benchmark outputs verified.")
