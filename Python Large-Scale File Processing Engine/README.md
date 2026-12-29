# Python File Processing Engine

> A production-oriented Python data engineering portfolio project focused on reliable file handling, memory-efficient processing, data quality, and measurable performance.

## 1. Project Overview

Data engineering teams regularly receive files from upstream systems in different formats, sizes, and quality levels. Before those files can be used in analytical pipelines, engineers must discover them, inspect their metadata, validate their structure, process their contents, handle failures, and produce traceable outputs.

This project builds a **reusable Python file-processing engine** incrementally, starting with a lightweight file inventory utility and progressing toward processing datasets larger than available memory. The emphasis is on understanding Python's file and memory behaviour rather than delegating the entire workload to a cloud data warehouse.

**Development environment:** Local macOS development on a MacBook Pro with 16 GB RAM, using Python and VS Code. Optional AWS deployment may be explored after local testing.

## 2. Business Scenario

An insurance organisation receives employer, claims, policy, payment, and transaction files from multiple upstream systems. Files may be missing, malformed, unexpectedly large, or inconsistent with agreed schemas. The processing engine should eventually provide a repeatable way to inventory, validate, transform, and route these files while preserving operational evidence.

## 3. Objectives

- Discover files and collect filesystem metadata without reading their contents unnecessarily.
- Process CSV, JSON, Parquet, compressed files, and selected Excel inputs.
- Validate file structures and records, separating accepted and rejected data.
- Process large files incrementally without loading the entire dataset into memory.
- Measure execution time, throughput, Python allocations, and process memory.
- Compare standard Python, pandas, Polars, and DuckDB on equivalent workloads.
- Add logging, configuration, automated tests, and reproducible benchmarks.
- Document engineering trade-offs, failure handling, and limitations.

## 4. High-Level Processing Flow (Target Design)

1. **Discover:** Scan an input directory and inventory available files.
2. **Inspect:** Determine file format, size, timestamps, and basic structural characteristics.
3. **Validate:** Apply configurable file-level and record-level checks.
4. **Process:** Read and transform records using memory-conscious techniques.
5. **Route:** Write valid outputs and send rejected records/files to an appropriate location.
6. **Observe:** Record processing status, errors, duration, memory, and throughput.

This is a target architecture. Not all components have been implemented yet.

## 5. Technology Stack

| Technology | Purpose | Status |
| --- | --- | --- |
| Python 3.12+ | Core application language | Development environment |
| `pathlib`, `csv`, `datetime` | Filesystem inventory and CSV output | Implemented |
| `time.perf_counter`, `tracemalloc` | Timing and Python allocation tracking | Implemented |
| pandas | Baseline DataFrame processing | Planned for processing benchmarks |
| PyArrow | Parquet and Arrow processing | Planned |
| pytest | Automated tests | Planned |
| psutil | Process RSS measurement | Planned |
| Polars, DuckDB | Alternative processing engines | Planned |
| AWS S3 / compute | Optional cloud execution | Future consideration |

## 6. Development Roadmap

### Phase 1: File Discovery and Inventory

**Goal:** Build a dependable utility that scans a directory and writes one inventory row per file.

Inventory fields:
- Absolute path
- File name and extension
- Size in bytes
- Creation timestamp where supported
- Last-modified timestamp

Engineering considerations:
- Use `pathlib` and filesystem metadata APIs.
- Skip subdirectories.
- Handle inaccessible or disappearing files without aborting the entire run.
- Write CSV records incrementally rather than retaining a full inventory in memory.
- Keep a separate processing log with success/failure information.

**Status:** Core utility implemented and refactored. Further edge-case testing and logging improvements may continue.

### Phase 2: Performance Baseline and Scaling

**Goal:** Understand how inventory performance changes with file count.

- Benchmark five-file and 1,000-file workloads, then scale toward 10,000 and 100,000 files where practical.
- Run repeated trials and report average duration and throughput.
- Track peak Python allocations with `tracemalloc`.
- Track process RSS with `psutil`; distinguish snapshots from true peak memory.
- Record machine, Python version, file counts, and test methodology.

**Status:** Initial five-file benchmarking implemented. Larger-scale testing is next.

### Phase 3: Multi-Format File Processing

**Goal:** Read, inspect, and convert common data exchange formats.

- CSV and JSON processing using Python's standard library.
- Parquet processing using PyArrow.
- Excel ingestion where appropriate.
- GZIP/ZIP handling and format-specific failure cases.
- File-to-file conversions with explicit schema and type handling.

**Status:** Planned.

### Phase 4: Large-File and Memory-Efficient Processing

**Goal:** Process datasets that cannot comfortably fit into available RAM.

- Stream records and use generators.
- Read large CSV files in chunks.
- Write outputs incrementally.
- Compare chunk sizes and their effects on throughput and memory.
- Test datasets at approximately 100 MB, 500 MB, 1 GB, and larger where local resources permit.

**Status:** Completed with a file having 1 million records.

### Phase 5: Data Quality and Rejection Handling

**Goal:** Make processing trustworthy and diagnosable.

- Required-column and data-type validation.
- Null, duplicate, and business-rule checks.
- Malformed-row detection and rejected-record outputs.
- Summary reports of accepted, rejected, and failed records.
- Configurable validation rules rather than source-specific hardcoding.

**Status:** Planned.

### Phase 6: Performance Comparison

**Goal:** Select tools based on evidence rather than assumptions.

- Compare standard Python, pandas, Polars, and DuckDB on equivalent datasets and transformations.
- Measure elapsed time, throughput, and memory.
- Document format, file size, hardware, software versions, and methodology.
- Explain when a particular engine is appropriate and what trade-offs it introduces.

**Status:** Planned.

### Phase 7: Production Engineering

**Goal:** Make the application maintainable, testable, and reproducible.

- Modular Python package structure.
- Configuration-driven execution.
- Structured logging and meaningful error messages.
- Unit and integration tests with pytest.
- Safe output writing, rerun behaviour, and recovery considerations.
- Dependency management and reproducible setup instructions.
- Optional AWS deployment after local validation.

**Status:** Planned.

## 7. Repository Structure

```text
python-file-processing-engine/
├── data/
│   ├── input/
│   ├── output/
│   └── rejected/
├── src/
├── tests/
├── README.md
├── requirements.txt
└── .gitignore
```

The current file inventory script may live at the project root during early development. Code will be reorganised into `src/` as the application becomes modular. Benchmark datasets and generated outputs should not be committed to Git.

## 8. Current Progress

- [x] Local Python environment and virtual environment created
- [x] Repository structure and `.gitignore` created
- [x] File inventory utility implemented
- [x] CSV inventory and processing-log outputs added
- [x] Per-file metadata retrieval and exception handling added
- [x] Incremental CSV writing implemented
- [x] Initial timing and memory-allocation measurements added
- [ ] Benchmark 1,000 files and document results
- [ ] Add process RSS measurements
- [ ] Implement multi-format processing
- [ ] Implement large-file streaming and chunking
- [ ] Add configurable data quality rules
- [ ] Benchmark processing engines
- [ ] Add automated tests and production packaging

## 9. Benchmark Methodology

Each benchmark should report:

| Metric | Definition |
| --- | --- |
| Successful files | Number of files successfully inventoried or processed |
| Duration | Elapsed seconds measured with `time.perf_counter()` |
| Throughput | Successful files or records divided by elapsed seconds |
| Peak Python allocations | Peak tracked allocations from `tracemalloc` |
| Process RSS | Resident memory measured using `psutil` or OS tooling |

Use repeated runs, document the dataset and environment, and avoid comparing measurements from different workloads as if they were equivalent. `tracemalloc` is not a measure of total process RAM, and a single RSS snapshot is not necessarily peak RSS.

## 10. Reliability and Security Considerations

- Do not commit secrets, personal data, virtual environments, or large generated datasets.
- Preserve error messages so failed files can be investigated.
- Avoid reporting success before the output record has been written.
- Make rerun behaviour explicit to avoid accidental duplicate outputs.
- Validate input paths and avoid relying on hardcoded user-specific directories.
- Recognise that filesystem creation timestamps and permissions vary by platform.

## 11. Project Outcomes

The intended deliverable is a reusable, documented Python application with measured performance characteristics, reproducible tests, and a clear explanation of engineering decisions. The repository will demonstrate Python fundamentals, filesystem behaviour, data quality, scalable processing patterns, and production-oriented software practices.

## 12. Scope

This project complements separate AWS/Snowflake ingestion and Snowflake/dbt medallion architecture projects. It deliberately starts **locally** and focuses on Python processing rather than rebuilding cloud orchestration or a warehouse ingestion framework.
