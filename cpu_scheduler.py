#!/usr/bin/env python3
import argparse
from collections import deque
import copy

# Dataset (exact)
BASE_PROCESSES = [
    {"pid": "P1", "arrival": 0, "burst": 7},
    {"pid": "P2", "arrival": 2, "burst": 4},
    {"pid": "P3", "arrival": 4, "burst": 1},
    {"pid": "P4", "arrival": 5, "burst": 4},
    {"pid": "P5", "arrival": 6, "burst": 3},
]

EN_DASH = "\u2013"


def format_gantt(gantt):
    return "".join(f"[{pid}:{s}{EN_DASH}{e}]" for (pid, s, e) in gantt)


def compute_metrics(processes, finish_times, first_start_times):
    metrics = {}
    total_wait = total_turn = total_response = 0.0
    for p in processes:
        pid = p["pid"]
        arrival = p["arrival"]
        burst = p["burst"]
        finish = finish_times[pid]
        first_start = first_start_times[pid]
        turnaround = finish - arrival
        waiting = turnaround - burst
        response = first_start - arrival
        metrics[pid] = {"W": int(waiting), "T": int(turnaround), "R": int(response)}
        total_wait += waiting
        total_turn += turnaround
        total_response += response

    n = len(processes)
    averages = {
        "Waiting": round(total_wait / n, 1),
        "Turnaround": round(total_turn / n, 1),
        "Response": round(total_response / n, 1),
    }
    return metrics, averages


def fcfs(processes):
    procs = sorted(processes, key=lambda p: (p["arrival"], p["pid"]))
    time = 0
    gantt = []
    finish_times = {}
    first_start = {}
    for p in procs:
        pid = p["pid"]
        arrival = p["arrival"]
        burst = p["burst"]
        if time < arrival:
            time = arrival
        first_start[pid] = time
        start = time
        end = start + burst
        gantt.append((pid, start, end))
        finish_times[pid] = end
        time = end
    return gantt, finish_times, first_start


def sjf_nonpreemptive(processes):
    procs = copy.deepcopy(processes)
    remaining = {p["pid"]: p["burst"] for p in procs}
    arrived = []
    time = 0
    gantt = []
    finish_times = {}
    first_start = {p["pid"]: None for p in procs}
    completed = set()
    # map pid to record
    by_pid = {p["pid"]: p for p in procs}

    while len(completed) < len(procs):
        # collect arrived and not completed
        available = [p for p in procs if p["arrival"] <= time and p["pid"] not in completed]
        if not available:
            # jump to next arrival
            next_arrival = min(p["arrival"] for p in procs if p["pid"] not in completed)
            time = next_arrival
            continue
        # pick shortest burst among available (tie: arrival then pid)
        available.sort(key=lambda p: (p["burst"], p["arrival"], p["pid"]))
        p = available[0]
        pid = p["pid"]
        if first_start[pid] is None:
            first_start[pid] = time
        start = time
        end = start + p["burst"]
        gantt.append((pid, start, end))
        time = end
        finish_times[pid] = end
        completed.add(pid)
    return gantt, finish_times, first_start


def round_robin(processes, quantum=2):
    procs = copy.deepcopy(processes)
    # sort arrivals to manage arrival order
    procs.sort(key=lambda p: (p["arrival"], p["pid"]))
    remaining = {p["pid"]: p["burst"] for p in procs}
    first_start = {p["pid"]: None for p in procs}
    finish_times = {}
    gantt = []

    time = 0
    idx = 0  # index to processes for arrivals
    ready = deque()

    # enqueue initial arrivals at time 0
    while idx < len(procs) and procs[idx]["arrival"] <= time:
        ready.append(procs[idx]["pid"])
        idx += 1

    while ready or any(remaining[pid] > 0 for pid in remaining):
        if not ready:
            # advance to next arrival
            if idx < len(procs):
                time = max(time, procs[idx]["arrival"])
                while idx < len(procs) and procs[idx]["arrival"] <= time:
                    ready.append(procs[idx]["pid"])
                    idx += 1
            continue

        pid = ready.popleft()
        if remaining[pid] <= 0:
            # already done (shouldn't normally happen)
            continue
        if first_start[pid] is None:
            first_start[pid] = time
        run = min(quantum, remaining[pid])
        start = time
        end = start + run
        gantt.append((pid, start, end))
        time = end
        remaining[pid] -= run

        # enqueue any new arrivals that happened by now
        while idx < len(procs) and procs[idx]["arrival"] <= time:
            ready.append(procs[idx]["pid"])
            idx += 1

        if remaining[pid] > 0:
            # put it at end of ready queue
            ready.append(pid)
        else:
            finish_times[pid] = time

    return gantt, finish_times, first_start


def pretty_print_result(algo_name, gantt, metrics, averages):
    print(f"\n{algo_name}")
    print("Gantt:", format_gantt(gantt))
    print("Per-process (W / T / R):")
    # print per-process in PID order (P1..Pn)
    for pid in sorted(metrics.keys(), key=lambda x: int(x[1:]) if x[1:].isdigit() else x):
        m = metrics[pid]
        print(f"{pid}: {m['W']} / {m['T']} / {m['R']}")
    print(f"Averages: Waiting {averages['Waiting']}, Turnaround {averages['Turnaround']}, Response {averages['Response']}\n")


def main():
    parser = argparse.ArgumentParser(description="Tiny CPU scheduler simulator")
    parser.add_argument("--algo", choices=["FCFS", "RR", "SJF"], required=True, help="Algorithm to run")
    parser.add_argument("--quantum", type=int, default=2, help="Time quantum for RR (default 2)")
    args = parser.parse_args()

    processes = copy.deepcopy(BASE_PROCESSES)

    if args.algo == "FCFS":
        gantt, finish_times, first_start = fcfs(processes)
        metrics, averages = compute_metrics(processes, finish_times, first_start)
        pretty_print_result("FCFS", gantt, metrics, averages)

    elif args.algo == "SJF":
        gantt, finish_times, first_start = sjf_nonpreemptive(processes)
        metrics, averages = compute_metrics(processes, finish_times, first_start)
        pretty_print_result("SJF (non-preemptive)", gantt, metrics, averages)

    elif args.algo == "RR":
        gantt, finish_times, first_start = round_robin(processes, quantum=args.quantum)
        metrics, averages = compute_metrics(processes, finish_times, first_start)
        pretty_print_result(f"Round Robin (q={args.quantum})", gantt, metrics, averages)


if __name__ == "__main__":
    main()
