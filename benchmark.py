

import os
import platform
import statistics
import sys
import time

from argon2.low_level import Type, hash_secret


MIN_MEMORY_KIB = 8 * 1024
MAX_MEMORY_KIB = 256 * 1024
MIN_TIME_COST = 1
MAX_TIME_COST = 5
MIN_PARALLELISM = 1
MAX_PARALLELISM = 4
MIN_RUNS = 3
MAX_RUNS = 10


def _validate_parameters(memory_kib, time_cost, parallelism, runs):
    """Ellenőrzi a mérés paramétereit, mielőtt erőforrást foglalnánk."""

    values = (memory_kib, time_cost, parallelism, runs)
    if any(type(value) is not int for value in values):
        raise ValueError("Minden paraméternek egész számnak kell lennie.")

    if not MIN_MEMORY_KIB <= memory_kib <= MAX_MEMORY_KIB:
        raise ValueError("A memória 8192 és 262144 KiB közötti lehet.")

    if not MIN_TIME_COST <= time_cost <= MAX_TIME_COST:
        raise ValueError("Az iterációszám 1 és 5 közötti lehet.")

    if not MIN_PARALLELISM <= parallelism <= MAX_PARALLELISM:
        raise ValueError("A párhuzamosság 1 és 4 közötti lehet.")

    if not MIN_RUNS <= runs <= MAX_RUNS:
        raise ValueError("Az ismétlések száma 3 és 10 közötti lehet.")

    if memory_kib < 8 * parallelism:
        raise ValueError("A memória túl kicsi a megadott párhuzamossághoz.")


def run_benchmark(
    memory_kib=65536,
    time_cost=3,
    parallelism=2,
    runs=5,
):
    """Argon2id hash-generálási időt mér több ismétlésben.

    A memória értéke KiB-ban értendő.
    Minden mérés új, véletlen sót használ.
    A mérések során nem mentjük el a hash-eket vagy a jelszót.
    """

    _validate_parameters(
        memory_kib, time_cost, parallelism, runs
    )

    test_password = b"SecureLab-benchmark-test-only"

    def hash_once():
        salt = os.urandom(16)
        start = time.perf_counter_ns()

        hash_secret(
            secret=test_password,
            salt=salt,
            time_cost=time_cost,
            memory_cost=memory_kib,
            parallelism=parallelism,
            hash_len=32,
            type=Type.ID,
        )

        end = time.perf_counter_ns()
        return (end - start) / 1_000_000

    hash_once()

    measurements = [hash_once() for _ in range(runs)]

    return {
        "algorithm": "Argon2id",
        "parameters": {
            "memory_kib": memory_kib,
            "memory_mib": memory_kib / 1024,
            "time_cost": time_cost,
            "parallelism": parallelism,
            "runs": runs,
        },
        "measurements_ms": [round(x, 3) for x in measurements],
        "statistics_ms": {
            "mean": round(statistics.mean(measurements), 3),
            "median": round(statistics.median(measurements), 3),
            "min": round(min(measurements), 3),
            "max": round(max(measurements), 3),
            "stdev": (
                round(statistics.stdev(measurements), 3)
                if len(measurements) >= 2
                else 0
            ),
        },
        "environment": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "processor": platform.processor() or "Nem ismert",
        },
        "methodology": (
            "perf_counter_ns; külön bemelegítő futás; "
            "minden méréshez új, 16 bájtos só."
        ),
    }
