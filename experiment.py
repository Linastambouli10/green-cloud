"""Generate synthetic workloads, benchmark both heuristics, and export results."""

import argparse
import json
import platform
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd

from bin_packing import VM, lower_bound, order_vms, pack, validate_placement


SIZES = (100, 500, 1_000, 5_000)
PROFILES = ("balanced", "cpu_heavy", "ram_heavy", "complementary")
ALGORITHMS = ("FFD", "BFD")
CPU_CAPACITY, RAM_CAPACITY = 100, 128


def sample_workload(size, profile, seed):
    rng = np.random.Generator(np.random.PCG64(seed))
    light = rng.uniform(0.05, 0.25, size=(2, size))
    heavy = rng.uniform(0.35, 0.70, size=(2, size))
    if profile == "balanced":
        cpu, ram = rng.uniform(0.10, 0.55, size=(2, size))
    elif profile == "cpu_heavy":
        cpu, ram = heavy[0], light[1]
    elif profile == "ram_heavy":
        cpu, ram = light[0], heavy[1]
    elif profile == "complementary":
        cpu_heavy = rng.random(size) < 0.5
        cpu = np.where(cpu_heavy, heavy[0], light[0])
        ram = np.where(cpu_heavy, light[1], heavy[1])
    else:
        raise ValueError(f"Unknown profile: {profile}")
    return [VM(i, int(c), int(r)) for i, (c, r) in enumerate(
        zip(np.rint(cpu * CPU_CAPACITY), np.rint(ram * RAM_CAPACITY), strict=True))]


def benchmark(vms, repetitions, reverse):
    cpu_total = sum(vm.cpu for vm in vms)
    ram_total = sum(vm.ram for vm in vms)
    bound = lower_bound(vms, CPU_CAPACITY, RAM_CAPACITY)
    timings = {algorithm: [] for algorithm in ALGORITHMS}
    server_counts = {}
    for repetition in range(repetitions):
        order = ALGORITHMS[::-1] if (repetition + reverse) % 2 else ALGORITHMS
        for algorithm in order:
            start = perf_counter_ns()
            ordered = order_vms(vms, CPU_CAPACITY, RAM_CAPACITY)
            groups = pack(ordered, CPU_CAPACITY, RAM_CAPACITY, algorithm)
            timings[algorithm].append((perf_counter_ns() - start) / 1e6)
            validate_placement(vms, groups, CPU_CAPACITY, RAM_CAPACITY)
            servers = len(groups)
            if servers < bound or server_counts.setdefault(algorithm, servers) != servers:
                raise RuntimeError("Inconsistent server count")
    for algorithm, servers in server_counts.items():
        yield dict(algorithm=algorithm, servers=servers, lower_bound=bound,
                   gap_servers=servers - bound, gap_pct=100 * (servers - bound) / bound,
                   cpu_pct=100 * cpu_total / (servers * CPU_CAPACITY),
                   ram_pct=100 * ram_total / (servers * RAM_CAPACITY),
                   runtime_ms=median(timings[algorithm]))


def export_results(rows, output):
    frame = pd.DataFrame(rows).sort_values(["profile", "size", "seed", "algorithm"])
    frame.to_csv(output / "runs.csv", index=False)
    metrics = ["servers", "cpu_pct", "ram_pct", "runtime_ms", "gap_pct"]
    summary = frame.groupby(["profile", "size", "algorithm"])[metrics].agg(["mean", "std"])
    summary.columns = ["_".join(column) for column in summary.columns]
    summary.to_csv(output / "summary.csv")
    paired = frame.pivot(index=["profile", "size", "seed"], columns="algorithm",
                         values="servers").reset_index()
    paired["bfd_minus_ffd"] = paired["BFD"] - paired["FFD"]
    paired.to_csv(output / "paired.csv", index=False)

    fig, axes = plt.subplots(2, 2, figsize=(6.8, 3.6), sharex=True, sharey=True)
    for ax, profile in zip(axes.flat, PROFILES, strict=True):
        subset = paired[paired["profile"] == profile]
        means = subset.groupby("size")["bfd_minus_ffd"].mean()
        ax.boxplot([subset.loc[subset["size"] == size, "bfd_minus_ffd"]
                    for size in means.index], tick_labels=[f"{size:,}" for size in means.index],
                   widths=0.42, medianprops={"color": "#134e65"})
        ax.scatter(range(1, len(means) + 1), means, color="#963b2f", s=17, zorder=3)
        ax.axhline(0, color="0.4", linewidth=0.8, linestyle="--")
        ax.set_title({"balanced": "Balanced", "cpu_heavy": "CPU-heavy", "ram_heavy": "RAM-heavy",
                      "complementary": "Complementary"}[profile])
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
    fig.supxlabel("Number of VMs", fontsize=10)
    fig.supylabel("Servers: BFD minus FFD", fontsize=10)
    fig.tight_layout()
    fig.savefig(output / "paired.pdf", bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--quick", action="store_true", help="Run two seeds at 100 and 500 VMs")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    sizes, seeds, repetitions = (SIZES[:2], range(2), 1) if args.quick else (SIZES, range(10), 3)
    rows = []
    for profile_index, profile in enumerate(PROFILES):
        for size in sizes:
            for seed in seeds:
                rng_seed = 20261208 + 100_000 * profile_index + 10 * size + seed
                vms = sample_workload(size, profile, rng_seed)
                for result in benchmark(vms, repetitions, seed % 2):
                    rows.append(dict(profile=profile, size=size, seed=seed,
                                     rng_seed=rng_seed, **result))
    export_results(rows, args.output)
    metadata = dict(python=platform.python_version(), os=platform.platform(),
                    numpy=np.__version__, pandas=pd.__version__, matplotlib=matplotlib.__version__,
                    repetitions=repetitions, cpu_capacity=CPU_CAPACITY, ram_capacity=RAM_CAPACITY,
                    sizes=sizes, seed_indices=list(seeds), profiles=PROFILES)
    (args.output / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n")
    print(f"Exported {len(rows)} validated paired measurements to {args.output}")


if __name__ == "__main__":
    main()
