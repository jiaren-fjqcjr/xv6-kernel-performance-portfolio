# xv6 (RISC-V) Kernel Mechanism Extensions & Concurrency Evaluation

Quantitative A/B/C evaluation, concurrency bug auditing, and boundary verification on the **MIT 6.S081 Fall 2020 (`xv6-riscv`, Sv39)** teaching kernel across three isolated kernel subsystems: **Doubly-Indirect File System & Symbolic Links**, **Demand-Paged Lazy Heap Allocation**, and **Hash-Partitioned Buffer Cache**.

> **Academic Integrity Notice**: In strict compliance with the [MIT 6.S081 Collaboration Policy](https://pdos.csail.mit.edu/6.S081/2020/general.html), this public repository contains **only** sanitized experimental datasets (`results/`), statistical plots, high-level synchronization/invariant specifications (`docs/`), and standalone plotting scripts (`tools/`). No lab solution source code or patches are published here.

## Headline Measured Results

All primary performance and contention figures use **7 alternating AB/BA pairs** following warmup on isolated per-run disk images (`QEMU emulator version 5.1.0`, `riscv64-linux-gnu-gcc (Ubuntu 9.4.0-1ubuntu1~20.04) 9.4.0`, 128 MiB guest RAM, 2-vCPU host).

| Subsystem | Controlled Workload | Baseline `A` (Upstream) | Audited & Hardened `C` | Paired Outcome (7-Pair Median / Verified) |
|---|---|---|---|---|
| **File System (`FS`)** | `bigfile` + `FS02–FS10` + 10-round 300-blk `unlink` | `268` blocks (`274,432` B), no symlinks | **`65,803` blocks** (`67,382,272` B, ~64.26 MiB) + `symlink` (`O_NOFOLLOW`, depth<=10) | **245.5x** addressable file capacity; **0 leaked bitmap blocks** across 10 create/unlink cycles |
| **Lazy Allocation (`LA`)** | `16 MiB` (`4,096` pages), `stride=16` (`6.25%` touch), `CPUS=1` | `4096` mapped leaf PTEs (`16,777,216` B); `12.00` ticks | **`256` mapped leaf PTEs** (`1,048,576` B); `1.00` ticks | **93.75% heap data-page reduction** (`15728640` B saved); paired tick delta `-0.9167` (100%-touch delta: `1.0000`) |
| **Buffer Cache (`BC`)** | `CPUS=3`, `3` workers, `30,720` 1-B reads (`kalloc` held identical) | `19957.00` failed spins (`323.5361` / 1k acq) | **`1364.00` failed spins** (`22.1077` / 1k acq) | Paired spin reduction **`0.862553`** (IQR `0.416704`); sustained R=3 throughput delta `0.0370` |

## Key Engineering & Audit Contributions Beyond Course Baselines

1. **Buffer Cache TOCTOU Duplicate-Insertion Fix (`bc-B -> bc-C`)**:
   - Identified and resolved a concurrent cold-miss race across `release(bucket_lock) -> acquire(steal_lock) -> acquire(bucket_lock)` where failing to re-scan `bucket[idx]` for `(dev, blockno)` allowed two workers to steal two slots for the same disk block (`B02`), plus fixed a 13x `bcache_steal` registration loop bug in `binit()`.
2. **Lazy Allocation Guard-Page Remap & Syscall Hardening (`la-B -> la-C`)**:
   - Unified fault handling into `uvm_lazyalloc()`, preventing kernel `panic("remap")` when user code faults on already-mapped non-user pages (`PTE_V=1, PTE_U=0` stack guard page under a forged `sp`), added missing lazy fault resolution in `copyinstr()`, and fixed 32-bit `uint` negative-`sbrk` underflow wraparound (`L05`).
3. **Bucket-Count Sensitivity (`1 / 7 / 13 / 17` Buckets) & Multi-Factor Scaling**:
   - Evaluated spin contention and eviction migration across `CPUS=1..4`, `workers=1..16`, hot vs. cold caches, hash-bucket collisions, and working sets exceeding `NBUF=30`.

## Repository Layout

- `results/summary.csv` — Per-variant medians, IQRs, resident PTE counts, spin metrics, and pass counts (`259` groups across `831` executed QEMU runs).
- `results/pair_deltas.csv` — Per-pair relative changes (median & IQR) with checksum verification counts.
- `results/plots/` — Vector SVG visualizations (`fig1`–`fig5`).
- `docs/environment.md` — Toolchain, QEMU flags, host topology, and kernel compile-time constants.
- `docs/evaluation.md` — Controlled A/B/C attribution protocol and statistical rules.
- `docs/lock_ordering.md` — Two-tier spinlock/sleeplock DAG and field protection table.
- `docs/limitations.md` — TCG vCPU oversubscription, tick resolution, and teaching-kernel boundaries.
- `tools/plot_results.py` — Standalone verification script for public CSVs and SVG charts.

---

## Related

- Kernel source (fs / lazy allocation / buffer-cache branches) is kept in a private repository in line with the MIT 6.S081 collaboration policy; access is available on request.
- Companion project: [TinyWebServer-Optimized](https://github.com/Jiaren-FJQCJR/TinyWebServer-Optimized) (C++ epoll HTTP server performance engineering).
