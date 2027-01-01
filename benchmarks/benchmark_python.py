
import time
import statistics

RUNS = 10
EXPECTED = 49999995000000


def benchmark():
    i = 0
    total = 0

    while i < 10000000:
        total += i
        i += 1

    return total


# Warm-up
assert benchmark() == EXPECTED

times = []

for run in range(RUNS):
    start = time.perf_counter()

    result = benchmark()

    elapsed = time.perf_counter() - start

    assert result == EXPECTED

    times.append(elapsed)

    print(f"Run {run + 1}: {elapsed:.6f} seconds")


print("\n========== PYTHON RESULTS ==========")
print(f"Median:  {statistics.median(times):.6f} seconds")
print(f"Average: {statistics.mean(times):.6f} seconds")
print("All results verified!")
