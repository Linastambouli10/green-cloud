# Green Cloud — Sujet 8

In this project, we compare First-Fit Decreasing (FFD) and Best-Fit Decreasing (BFD) for placing virtual machines (VMs) on physical servers. The goal is to use fewer active servers while respecting the CPU and RAM limits of each server.

## How to run the project

Use **Python 3.12**. Extract the ZIP and open a terminal in the folder containing `experiment.py`.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe experiment.py --output reproduced
```

### macOS or Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/python experiment.py --output reproduced
```

The tests should end with `OK`. The full experiment exports **320 result rows** to the `reproduced/` folder. The reference run took about 78 seconds after installing the dependencies. The time can vary by computer.

## What we tested

Each simulated server has 100 CPU units and 128 GB of RAM. We tested workloads of 100, 500, 1,000 and 5,000 VMs with four profiles: balanced, CPU-heavy, RAM-heavy and a mix of CPU-heavy and RAM-heavy VMs.

Both methods use the same workloads and process VMs in the same order. **FFD** uses the first server with enough CPU and RAM. **BFD** compares all servers that can fit the VM and chooses the one with the smallest sum of the remaining CPU and RAM fractions. Both methods open a new server if the VM cannot fit on an active server.

## Where to find the results

The `results/` folder contains the reference results. A new run saves its results in `reproduced/`.

| File | Contents |
| --- | --- |
| `runs.csv` | Server counts, CPU and RAM utilization, runtime and gap above the lower bound for each workload and method |
| `summary.csv` | Average results by workload size, profile and method |
| `paired.csv` | FFD and BFD server counts side by side for each workload |
| `paired.pdf` | Graph of the differences in server count |
| `environment.json` | Software versions and experiment settings |

To check your run, open `paired.csv`. BFD should use fewer servers on 30 workloads, FFD on 23, and both should use the same number on 107. The server count is an indirect indicator of energy use.

## Main project files

- `bin_packing.py` contains the two placement methods.
- `experiment.py` generates the workloads, runs the comparison and saves the results.
- `test_bin_packing.py` checks that the placement methods respect the rules.
- `requirements.txt` lists the Python packages used in the project.
- `report/` contains the report and its LaTeX source.