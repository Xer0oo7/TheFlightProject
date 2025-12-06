"""
Timing test for flight conflict calculation.
Measures execution time for a single flight pair calculation.
"""

import sys
import os
import time

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.engine.test_engine import calculation


def test_single_calculation_timing():
    """Test timing for a single flight pair calculation."""
    
    print("=" * 70)
    print("Flight Conflict Calculation - Timing Test")
    print("=" * 70)
    
    # Sample Flight 1: Aircraft heading East near JFK Airport
    flight1 = {
        "lat": 40.6413,
        "lon": -73.8781,
        "alt_m": 3000.0,
        "speed_m_s": 250.0,  # knots
        "heading_deg": 90.0,  # East
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    # Sample Flight 2: Aircraft heading West, converging with Flight 1
    flight2 = {
        "lat": 40.6413,
        "lon": -73.6781,
        "alt_m": 3050.0,
        "speed_m_s": 250.0,  # knots
        "heading_deg": 270.0,  # West
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    print("\n--- Flight Pair Data ---")
    print(f"Flight 1: ({flight1['lat']:.4f}°, {flight1['lon']:.4f}°) @ {flight1['alt_m']:.0f}m")
    print(f"          Speed: {flight1['speed_m_s']:.0f} knots, Heading: {flight1['heading_deg']:.0f}°")
    print(f"Flight 2: ({flight2['lat']:.4f}°, {flight2['lon']:.4f}°) @ {flight2['alt_m']:.0f}m")
    print(f"          Speed: {flight2['speed_m_s']:.0f} knots, Heading: {flight2['heading_deg']:.0f}°")
    
    # Warm-up run (to avoid cold start effects)
    print("\n--- Warm-up Run ---")
    calc_warmup = calculation(flight1, flight2)
    result_warmup = calc_warmup.compute_conflict()
    print("Warm-up complete")
    
    # Timed run
    print("\n--- Timed Calculation ---")
    print("Starting timing...")
    
    start_time = time.perf_counter()
    
    # Step 1: Initialize calculation object (includes projection)
    init_start = time.perf_counter()
    calc = calculation(flight1, flight2)
    init_time = time.perf_counter() - init_start
    
    # Step 2: Compute conflict
    conflict_start = time.perf_counter()
    result = calc.compute_conflict(
        horiz_thresh_m=9260.0,  # 5 nautical miles
        vert_thresh_m=305.0,     # 1000 feet
        horizon_s=600.0          # 10 minutes
    )
    conflict_time = time.perf_counter() - conflict_start
    
    total_time = time.perf_counter() - start_time
    
    # Display timing results
    print("\n" + "=" * 70)
    print("TIMING RESULTS")
    print("=" * 70)
    print(f"\nInitialization Time (projection):  {init_time * 1000:.4f} ms ({init_time * 1_000_000:.2f} us)")
    print(f"Conflict Computation Time:         {conflict_time * 1000:.4f} ms ({conflict_time * 1_000_000:.2f} us)")
    print(f"{'-' * 70}")
    print(f"TOTAL EXECUTION TIME:              {total_time * 1000:.4f} ms ({total_time * 1_000_000:.2f} us)")
    print(f"                                   {total_time:.6f} seconds")
    
    # Display calculation results
    print("\n" + "=" * 70)
    print("CALCULATION RESULTS")
    print("=" * 70)
    print(f"\nTime to Closest Point (TCPA):      {result['tcpa_sec']:.2f} seconds")
    print(f"Within horizon (0-600s):           {result['in_horizon']}")
    print(f"Horizontal distance at TCPA:       {result['dist_at_tcpa_m']:.1f} m ({result['dist_at_tcpa_m']/1852:.2f} NM)")
    print(f"Vertical separation at TCPA:       {result['alt_diff_at_tcpa_m']:.1f} m ({result['alt_diff_at_tcpa_m']/0.3048:.0f} ft)")
    print(f"\nConflict Status:                   {'[!] CONFLICT DETECTED' if result['conflict'] else '[OK] No Conflict'}")
    
    # Performance analysis
    print("\n" + "=" * 70)
    print("PERFORMANCE ANALYSIS")
    print("=" * 70)
    print(f"\nBreakdown:")
    print(f"  - Initialization:  {(init_time/total_time)*100:.1f}% of total time")
    print(f"  - Conflict Check:  {(conflict_time/total_time)*100:.1f}% of total time")
    
    if total_time < 0.001:
        print(f"\n[OK] Excellent performance: < 1 ms per calculation")
    elif total_time < 0.01:
        print(f"\n[OK] Good performance: < 10 ms per calculation")
    else:
        print(f"\n[!] Performance note: > 10 ms per calculation")
    
    # Estimate throughput
    calculations_per_second = 1.0 / total_time if total_time > 0 else float('inf')
    print(f"\nEstimated throughput: {calculations_per_second:,.0f} calculations/second")
    print(f"For 100 flight pairs: ~{total_time * 100 * 1000:.2f} ms")
    print(f"For 1000 flight pairs: ~{total_time * 1000 * 1000:.2f} ms ({total_time * 1000:.2f} seconds)")
    
    print("\n" + "=" * 70)
    print("Test Complete")
    print("=" * 70)
    
    return {
        'init_time': init_time,
        'conflict_time': conflict_time,
        'total_time': total_time,
        'result': result
    }


def run_multiple_iterations(n=100):
    """Run multiple iterations to get average timing."""
    
    print("\n" + "=" * 70)
    print(f"Running {n} iterations for statistical analysis...")
    print("=" * 70)
    
    flight1 = {
        "lat": 40.6413,
        "lon": -73.8781,
        "alt_m": 3000.0,
        "speed_m_s": 250.0,
        "heading_deg": 90.0,
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    flight2 = {
        "lat": 40.6413,
        "lon": -73.6781,
        "alt_m": 3050.0,
        "speed_m_s": 250.0,
        "heading_deg": 270.0,
        "vertical_rate_m_s": 0.0,
        "timestamp_s": 1000.0
    }
    
    times = []
    
    start_batch = time.perf_counter()
    for i in range(n):
        start = time.perf_counter()
        calc = calculation(flight1, flight2)
        result = calc.compute_conflict()
        elapsed = time.perf_counter() - start
        times.append(elapsed)
    batch_time = time.perf_counter() - start_batch
    
    # Calculate statistics
    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)
    
    print(f"\nCompleted {n} iterations in {batch_time:.4f} seconds")
    print(f"\nStatistics:")
    print(f"  Average time:  {avg_time * 1000:.4f} ms ({avg_time * 1_000_000:.2f} us)")
    print(f"  Minimum time:  {min_time * 1000:.4f} ms ({min_time * 1_000_000:.2f} us)")
    print(f"  Maximum time:  {max_time * 1000:.4f} ms ({max_time * 1_000_000:.2f} us)")
    print(f"  Total time:    {batch_time:.4f} seconds")
    print(f"\nThroughput: {n/batch_time:,.0f} calculations/second")


if __name__ == "__main__":
    # Run single timing test
    timing_data = test_single_calculation_timing()
    
    # Run multiple iterations for statistical analysis
    run_multiple_iterations(100)