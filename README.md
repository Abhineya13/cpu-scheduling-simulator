# CPU Scheduling Simulator

A small educational Python CLI that compares common CPU scheduling algorithms on a single CPU with arrival times, bursts and no context-switch overhead.

- **FCFS:** First Come, First Served.
- **SJF:** Non-preemptive Shortest Job First.
- **RR:** Round Robin with a configurable time quantum.
- Reports a scheduling timeline, per-process waiting, turnaround and response times, averages, and CPU utilisation.
- Supports custom workloads via CSV and includes built-in self-tests.

## Run

Requires Python 3.8+; no third-party packages.

```bash
python cpu_scheduler.py
python cpu_scheduler.py --algorithm rr --quantum 3
python cpu_scheduler.py --self-test
```

To use a custom workload, create a CSV with this structure:

```csv
pid,arrival,burst
P1,0,8
P2,1,4
P3,2,2
```

```bash
python cpu_scheduler.py --csv workload.csv
```

All durations are abstract time units. SJF chooses the shortest available job, not a job that has not yet arrived. RR admits arrivals at each slice boundary before re-queuing the running process. This is a teaching simulator, not an operating-system scheduler.
