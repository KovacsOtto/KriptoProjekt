
from benchmark import run_benchmark


if __name__ == "__main__":
    result = run_benchmark(
        memory_kib=8192,  
        time_cost=1,
        parallelism=1,
        runs=3,
    )

    print("Algoritmus:", result["algorithm"])
    print("Paraméterek:", result["parameters"])
    print("Mérések (ms):", result["measurements_ms"])
    print("Statisztika:", result["statistics_ms"])
    print("Környezet:", result["environment"])
