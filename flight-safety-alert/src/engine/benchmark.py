# benchmark.py
import subprocess
import re
import statistics
import sys
import os
import csv
import argparse
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm

ITER_RE = re.compile(
    r'Iteration\s*\d+\s*:\s*([0-9]*\.?[0-9]+(?:[eE][-+]?\d+)?)\s*(?:seconds|s)?',
    flags=re.IGNORECASE
)

def run_single(exe_path, timeout=30):
    """Run exe once, return stdout (string). Raises subprocess.TimeoutExpired on timeout."""
    # Use list form so spaces in path are handled
    proc = subprocess.run([exe_path], capture_output=True, text=True, cwd='.', timeout=timeout)
    return proc.returncode, proc.stdout, proc.stderr

def run_benchmark(executable, num_runs=10, timeout=30):
    times = []
    for i in range(1, num_runs + 1):
        try:
            retcode, out, err = run_single(executable, timeout=timeout)
            if retcode != 0:
                print(f"[run {i}] Non-zero exit ({retcode}). stderr snippet:\n{err.strip()[:300]}")
            # extract iteration times from stdout (can be multiple per run)
            matches = ITER_RE.findall(out)
            if not matches:
                print(f"[run {i}] No iteration times found in output (len stdout={len(out)}).")
            for m in matches:
                try:
                    times.append(float(m))
                except ValueError:
                    # skip malformed
                    print(f"[run {i}] Skipping malformed time: {m}")
        except subprocess.TimeoutExpired:
            print(f"[run {i}] Timeout after {timeout}s")
        except Exception as e:
            print(f"[run {i}] Exception: {e}")
    return times

def save_csv(times, filename="times.csv"):
    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["index", "time_seconds"])
        for i, t in enumerate(times, start=1):
            writer.writerow([i, t])
    print(f"Saved {len(times)} times to {filename}")

def plot_normal_distribution(times, outname="times_hist.png"):
    if not times:
        print("No times to plot.")
        return
    mean_time = statistics.mean(times)
    stdev_time = statistics.stdev(times) if len(times) > 1 else 0.0

    plt.figure(figsize=(8,5))
    plt.hist(times, bins=20, density=True, alpha=0.6, label='Data')
    xmin, xmax = plt.xlim()
    x = np.linspace(xmin, xmax, 200)
    if stdev_time > 0:
        p = norm.pdf(x, mean_time, stdev_time)
        plt.plot(x, p, linewidth=2, label='Normal fit')
    plt.title('Distribution of Iteration Times')
    plt.xlabel('Time (s)')
    plt.ylabel('Density')
    plt.legend()
    plt.tight_layout()
    plt.savefig(outname)
    plt.close()
    print(f"Saved plot to {outname}")

def print_stats(times):
    if not times:
        print("No times collected.")
        return
    mean_time = statistics.mean(times)
    stdev_time = statistics.stdev(times) if len(times) > 1 else 0.0
    print(f"Collected {len(times)} samples")
    print(f"Average time: {mean_time:.6f} s")
    print(f"Standard deviation: {stdev_time:.6f} s")
    print(f"Min time: {min(times):.6f} s")
    print(f"Max time: {max(times):.6f} s")

def find_default_exe():
    candidates = ["test_engine.exe", "./test_engine.exe", "../test_engine.exe"]
    for c in candidates:
        if os.path.exists(c):
            return os.path.abspath(c)
    # fallback: scan current dir for any .exe
    for f in os.listdir("."):
        if f.lower().endswith(".exe"):
            return os.path.abspath(f)
    return None

def main():
    parser = argparse.ArgumentParser(description="Run executable and parse 'Iteration N: <time> seconds' lines.")
    parser.add_argument("executable", nargs="?", help="Path to executable (optional). If omitted, auto-detect test_engine.exe")
    parser.add_argument("--runs", type=int, default=10, help="Number of times to run the exe (default 10)")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout (seconds) per run (default 30)")
    parser.add_argument("--csv", default="times.csv", help="CSV output filename")
    parser.add_argument("--plot", default="times_hist.png", help="Histogram output filename")
    args = parser.parse_args()

    exe = args.executable
    if not exe:
        exe = find_default_exe()
        if not exe:
            print("No executable provided and auto-detect failed. Place test_engine.exe in the same folder or pass path.")
            sys.exit(1)
        print(f"Auto-detected executable: {exe}")

    if not os.path.exists(exe):
        print(f"Executable not found: {exe}")
        sys.exit(1)

    times = run_benchmark(exe, num_runs=args.runs, timeout=args.timeout)

    print_stats(times)
    if times:
        save_csv(times, args.csv)
        plot_normal_distribution(times, args.plot)

if __name__ == "__main__":
    main()
