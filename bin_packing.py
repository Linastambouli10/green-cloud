"""Offline vector packing with integer CPU and RAM demands."""

from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class VM:
    id: int
    cpu: int
    ram: int


def order_vms(vms, cpu_capacity, ram_capacity):
    """Sort by dominant normalized demand; use integer keys for exact ties."""
    if cpu_capacity <= 0 or ram_capacity <= 0:
        raise ValueError("Server capacities must be positive")
    if len({vm.id for vm in vms}) != len(vms):
        raise ValueError("VM IDs must be unique")
    if any(not (0 < vm.cpu <= cpu_capacity and 0 < vm.ram <= ram_capacity)
           for vm in vms):
        raise ValueError("VM demands must be positive and fit on an empty server")
    return sorted(vms, key=lambda vm: (
        -max(vm.cpu * ram_capacity, vm.ram * cpu_capacity), vm.id))


def pack(ordered_vms, cpu_capacity, ram_capacity, algorithm):
    """Pack a validated, ordered workload. Return VM lists in server opening order."""
    if algorithm not in ("FFD", "BFD"):
        raise ValueError(f"Unknown heuristic: {algorithm}")
    first_fit = algorithm == "FFD"
    groups = []
    remaining = []
    for vm in ordered_vms:
        selected = None
        best_score = None
        for index, (cpu_free, ram_free) in enumerate(remaining):
            if vm.cpu > cpu_free or vm.ram > ram_free:
                continue
            if first_fit:
                selected = index
                break
            # Equivalent to normalized slack after placement: the VM subtracts
            # the same amount from the score of every candidate server.
            score = cpu_free * ram_capacity + ram_free * cpu_capacity
            if best_score is None or score < best_score:
                selected, best_score = index, score
        if selected is None:
            selected = len(groups)
            groups.append([])
            remaining.append((cpu_capacity, ram_capacity))
        cpu_free, ram_free = remaining[selected]
        remaining[selected] = (cpu_free - vm.cpu, ram_free - vm.ram)
        groups[selected].append(vm)
    return groups


def validate_placement(vms, groups, cpu_capacity, ram_capacity):
    if Counter(vms) != Counter(vm for group in groups for vm in group):
        raise ValueError("Placement must contain every original VM exactly once")
    for group in groups:
        if (not group or sum(vm.cpu for vm in group) > cpu_capacity
                or sum(vm.ram for vm in group) > ram_capacity):
            raise ValueError("Placement contains an empty or over-capacity server")


def lower_bound(vms, cpu_capacity, ram_capacity):
    cpu = sum(vm.cpu for vm in vms)
    ram = sum(vm.ram for vm in vms)
    return max((cpu + cpu_capacity - 1) // cpu_capacity,
               (ram + ram_capacity - 1) // ram_capacity)
