# Python File Processing Engine: Performance Benchmarking

## 1. Purpose

This exercise investigates the performance and memory trade-offs between native Python streaming, full pandas DataFrames, and chunked pandas processing. It also evaluates how chunk size influences throughput and peak memory, and why precise financial arithmetic can affect performance.

The goal is not to declare one library universally fastest. It is to select an appropriate processing strategy for a specific workload and memory budget using repeatable measurements.

## 2. Test Environment

| Property | Value |
|---|---|
| Machine | Apple MacBook Pro |
| RAM | 16 GB |
| Operating system | Ventura 13.0 |
| Python version | 3.10.12 |
| Data location | ./data/input/large_file.csv |
| Benchmark date | 29/12/2026 |

## 3. Workloads

### A. File inventory

- Scan input directories containing **5** and **1,000** small files.
- Extract path, name, extension, size, creation timestamp where supported, and modification timestamp.
- Write inventory records incrementally using Python `csv` without retaining all metadata in a list.
- Measure elapsed time, successful files per second, and peak tracked allocations.
- code: file_investory.py

### B. CSV generation

Generate **1,000,000 synthetic insurance claims** using incremental CSV writing rather than collecting all records in memory.

| Dataset property | Value |
|---|---|
| File | `large_file.csv` |
| Data rows | 1,000,000 |
| Header rows | 1 |
| Columns | 6 |
| Approximate size | 45.3 MB|
| Column names and types |"CLAIM_ID", "EMPLOYER_ID", "CLAIM_DATE", "CLAIM_AMOUNT", "CLAIM_STATUS","STATE"|
- code: generate_large_csv.py

### C. CSV aggregation

Read the same claims CSV and compute:

1. Total input rows / claims.
2. Total claim amount.
3. Average claim amount.
4. Count of claims by status.

Compare these implementations:

- **Native Python:** `csv.DictReader`, streaming row-by-row, with `Decimal` for claim amounts.
- **Full pandas:** `read_csv` into a complete DataFrame, using a `Decimal` converter, then aggregating. Code: pandas_claims_processor.py
- **Chunked pandas:** `read_csv(chunksize=...)` with the same converter and per-chunk aggregations; combine only aggregate results, not full rows. Code: python_native_csv_reader.py

## 4. Measurement Methodology

1. Use the **same input file and equivalent calculations** for each implementation.
2. Start `time.perf_counter()` immediately before processing; stop only after reading and all aggregations finish.
3. Start `tracemalloc` before processing; record peak tracked allocations and stop tracking after the run.
4. Run each configuration **three times**, or document a different repeat count. Record each run and report the **median** duration and a variability measure (minimum/maximum or range). Optionally report mean.
5. Verify record counts, total amount, and status counts for every run. Exclude failed or incomplete runs and explain why.
6. Keep conversion, missing-value handling, and status-count logic consistent. Record any differences in parsing or data types.
7. Note that filesystem cache, CPU scheduling, background activity, and first-run effects can influence results.

**Units:** `tracemalloc` returns bytes. Convert to KiB by dividing by 1,024 or MiB by dividing by 1,048,576. `tracemalloc` does not measure total process RAM or all native-library allocations.

**Throughput:** `successful_records / elapsed_seconds` (records/second) or `successful_files / elapsed_seconds` (files/second), as appropriate.

## 5. Results to Re-run and Complete
### 5.1 File inventory

| File count | Runs | Median time (s) | Peak tracked memory (KiB) | Median throughput (files/s) |
|---:|---:|---:|---:|---:|
| 5 | 7 | 0.0006152 | 270.9345 | 11378.2622 Kib |
| 1,000 | 5 | 0.03203 seconds | 383.349 KiB | 31204.6159 |


### 5.2 Processing engine comparison

| Method | Runs | Median time (s) | Peak tracked memory (MiB)| Median throughput (records/s) |
|---|---:|---:|---:|---:|---:|
| Native `csv.DictReader` + `Decimal` | 3 | 5.6584 seconds | 189.76 KiB | 176729 |
| Full pandas + `Decimal` converter | 3 | 1.2297 seconds | 197276.59 KiB | 813206 |
| Chunked pandas + `Decimal`, 10,000 rows | 3 | 1.2873 | 4270.201171875 | 776811 |

### 5.4 Chunk-size comparison

| Chunk size | Chunks for 1M rows | Runs | Median time (s) | Peak tracked memory (MiB) |
|---:|---:|---:|---:|---:|---:|
| 10 | 100,000 | 3 | 102.552516 | 10553.580078 |
| 20 | 50,000 | 3 | 50.718895 | 5786.1484 |
| 200 | 5,000 | 3 | 5.5797177 | 1827.723632 |
| 1,000 | 1,000 | 3 | 2.1684326 | 1637.587890 |
| 10,000 | 100 | 3 | 1.310877 | 4448.8974609375 |
| 50,000 | 20 | 3 | 1.188659999 | 17996.71191 |
| 100,000 | 10 | 3 | 1.16127683292 | 35180.43164 |
| 200,000 | 5 | 3 | 1.22229362 | 69553.5625 |

### 5.5 Correctness and reconciliation

| Check | Expected / reference | Actual | Pass? |
|---|---|---|---|
| Input data rows | 1,000,000 |  1,000,000 | YES |
| Total claim amount | 2,874,625,000.00 | 2,874,625,000.00 | YES |
| Average claim amount | 2,874.625 | 2,874.625  | YES |
| Approved count | 333,334 | 333,334 | YES |
| Rejected count | 666,666| 666,666 | YES |
| Sum of all status counts | 1,000,000 | 1,000,000 | YES |
| Identical outputs across methods | Yes | Yes | Yes |

**Financial precision:** The CSV may contain two-decimal monetary values. Using `Decimal` supports exact decimal accumulation. Record the rounding policy used to display averages; do not treat missing amounts as zero without documenting that policy. A `Decimal` converter generally creates an object-dtype pandas column, so this is not the same benchmark as native NumPy numeric vectorisation.

## 6. Initial Observations (to validate with repeated runs)

- Incremental CSV writing and reading kept Python-managed memory allocations low in early tests.
- Full pandas processing was much faster than the row-by-row Python implementation in the initial experiment, but used substantially more tracked memory.
- Chunked pandas retained much of the speed advantage while reducing peak tracked memory.
- Very small chunk sizes introduced substantial per-chunk overhead.
- Increasing chunk size beyond roughly 10,000–100,000 rows showed diminishing speed benefits in initial single-run tests, while tracked memory rose.
- **Provisional choice:** 10,000 rows per chunk for this workload. Revisit after repeated runs and RSS measurements; the optimal value depends on the memory budget and workload.


## 8. Reproducibility Checklist

- [X] Document Python, pandas, and OS versions.
- [X] Record the exact dataset schema and generator seed, if used.
- [X] Preserve equivalent aggregations and conversion rules across methods.
- [X] Record all individual run results, not only the best run.
- [X] Confirm every run processes all 1,000,000 records.
- [X] Confirm all output totals reconcile.
- [X] Report median duration and units for every memory metric.
- [X] State whether memory values are `tracemalloc`, RSS snapshot, or peak RSS.
- [X] Keep generated large files out of version control.

## 9. Conclusion
- **Performance Plateaus**: Increasing chunk size from 100,000 o 200,000 produces almost no improvement in the execution time. However, tracked memory increases by approximately 147%
- **Bigger Chunks arent Necassrily Better**: The fastest configuration is not always the most efficient.
- **Optimal Configuration:** For my current workload, i would select 10,000 rows per chunk. It provides:
    - Exection time close to the fastest configuration 
    - Relatively low memory consumption
    - A reasonable balance between speed and memory
However, when processing even larger datasets, this configuration can be revisted based on the experiment results. 


