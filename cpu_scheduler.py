"""Compare three CPU scheduling algorithms using a synthetic workload."""

import argparse
import csv
from collections import deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int


@dataclass(frozen=True)
class Slice:
    pid: str
    start: int
    end: int


def validate(processes):
    if not processes:
        raise ValueError("At least one process is required.")
    if len({p.pid for p in processes}) != len(processes):
        raise ValueError("Process IDs must be unique.")
    for p in processes:
        if not p.pid or p.pid == "IDLE" or p.arrival < 0 or p.burst <= 0:
            raise ValueError("Use valid IDs, nonnegative arrivals and positive bursts.")


def schedule(processes, algorithm, quantum=2):
    """Return a timeline of CPU slices, including idle periods."""
    validate(processes)
    if algorithm not in {"fcfs", "sjf", "rr"}:
        raise ValueError("Unknown scheduling algorithm.")
    if quantum < 1:
        raise ValueError("Quantum must be positive.")

    pending = deque(sorted(processes, key=lambda p: (p.arrival, p.pid)))
    ready = deque()
    remaining = {p.pid: p.burst for p in processes}
    timeline = []
    clock = 0

    def admit():
        while pending and pending[0].arrival <= clock:
            ready.append(pending.popleft())

    while pending or ready:
        admit()
        if not ready:
            wake = pending[0].arrival
            timeline.append(Slice("IDLE", clock, wake))
            clock = wake
            admit()

        if algorithm == "sjf":
            process = min(ready, key=lambda p: (p.burst, p.arrival, p.pid))
            ready.remove(process)
        else:
            process = ready.popleft()

        duration = remaining[process.pid]
        if algorithm == "rr":
            duration = min(duration, quantum)

        timeline.append(Slice(process.pid, clock, clock + duration))
        clock += duration
        remaining[process.pid] -= duration
        admit()
        if remaining[process.pid]:
            ready.append(process)

    return timeline


def metrics(processes, timeline):
    """Calculate waiting, turnaround and response times per process."""
    first, finish = {}, {}
    for segment in timeline:
        if segment.pid != "IDLE":
            first.setdefault(segment.pid, segment.start)
            finish[segment.pid] = segment.end

    result = []
    for p in sorted(processes, key=lambda p: p.pid):
        turnaround = finish[p.pid] - p.arrival
        result.append({
            "pid": p.pid,
            "waiting": turnaround - p.burst,
            "turnaround": turnaround,
            "response": first[p.pid] - p.arrival,
        })
    return result


def print_report(processes, algorithm, quantum):
    timeline = schedule(processes, algorithm, quantum)
    rows = metrics(processes, timeline)
    print(f"\n{algorithm.upper()}" + (f" (quantum={quantum})" if algorithm == "rr" else ""))
    print("Timeline:", " | ".join(
        f"{s.start}-{s.end}:{s.pid}" for s in timeline))
    print(f"{'PID':<10}{'Waiting':>10}{'Turnaround':>12}{'Response':>10}")
    for row in rows:
        print(f"{row['pid']:<10}{row['waiting']:>10}"
              f"{row['turnaround']:>12}{row['response']:>10}")
    for key in ("waiting", "turnaround", "response"):
        average = sum(row[key] for row in rows) / len(rows)
        print(f"Average {key}: {average:.2f}")
    busy = sum(p.burst for p in processes)
    print(f"CPU utilisation: {100 * busy / timeline[-1].end:.2f}%")


def load_csv(path: Path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not {"pid", "arrival", "burst"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV needs pid, arrival and burst columns.")
        return [
            Process(row["pid"].strip(), int(row["arrival"]), int(row["burst"]))
            for row in reader
        ]


def self_test():
    jobs = [Process("A", 0, 5), Process("B", 1, 2), Process("C", 2, 1)]
    fcfs = schedule(jobs, "fcfs")
    assert fcfs == [Slice("A", 0, 5), Slice("B", 5, 7), Slice("C", 7, 8)]
    sjf = schedule(jobs, "sjf")
    assert [s.pid for s in sjf] == ["A", "C", "B"]
    rr = schedule(jobs, "rr", 2)
    assert rr == [
        Slice("A", 0, 2), Slice("B", 2, 4), Slice("C", 4, 5),
        Slice("A", 5, 7), Slice("A", 7, 8),
    ]
    assert metrics(jobs, fcfs)[1] == {
        "pid": "B", "waiting": 4, "turnaround": 6, "response": 4}
    assert schedule([Process("X", 3, 1)], "rr") == [
        Slice("IDLE", 0, 3), Slice("X", 3, 4)]
    for algorithm in ("fcfs", "sjf", "rr"):
        timeline = schedule(jobs, algorithm)
        assert timeline[-1].end == 8
        for p in jobs:
            assert sum(s.end - s.start for s in timeline if s.pid == p.pid) == p.burst
    try:
        schedule([Process("X", 0, 0)], "fcfs")
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid burst was accepted")
    print("All self-tests passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Optional process workload CSV")
    parser.add_argument("--algorithm", choices=["fcfs", "sjf", "rr", "all"],
                        default="all")
    parser.add_argument("--quantum", type=int, default=2, help="Round-robin time slice")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    try:
        jobs = load_csv(args.csv) if args.csv else [
            Process("P1", 0, 8), Process("P2", 1, 4),
            Process("P3", 2, 2), Process("P4", 4, 5),
        ]
        algorithms = ("fcfs", "sjf", "rr") if args.algorithm == "all" else (args.algorithm,)
        for algorithm in algorithms:
            print_report(jobs, algorithm, args.quantum)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
