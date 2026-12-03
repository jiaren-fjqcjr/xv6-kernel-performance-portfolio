# Experimental Scope, Threats to Validity, and Kernel Limitations

## 1. Emulation & Host Hardware Constraints

- **TCG Emulation & vCPU Oversubscription**: Experiments run on `qemu-system-riscv64` (`5.1.0`) over a 2-vCPU Ubuntu 20.04 host (`Intel Core i9-14900HX`). Configurations with `CPUS = 3` (the official MIT 6.S081 Lock Lab setting) and `CPUS = 4` oversubscribe the 2 host vCPUs. Preemption of a guest virtual CPU holding a spinlock under TCG can amplify failed `#fetch-and-add` atomic test-and-set iterations relative to dedicated bare-metal RISC-V cores. All runs with `CPUS > 2` explicitly carry the `vcpu_oversubscribed_on_2vcpu_host` annotation.
- **Coarse Timer Resolution (`uptime` ticks)**: xv6 `uptime()` advances at timer interrupt granularity (~100 ms per tick in QEMU). Workloads completing in `< 5` ticks (such as lazy `sbrk` reservation of 4,096 untouched pages, which executes in `< 1` tick) are reported by exact raw tick counts rather than extrapolated speedup ratios. Sustained benchmarks scale iteration counts so baseline batches span at least ~20 ticks.

## 2. Metrics Interpretation Boundaries

- **Spin Count (`#fetch-and-add`) != Wall-Clock Blocking Time**: In MIT 6.S081's `kernel/spinlock.c`, `lk->nts` counts failed `__sync_lock_test_and_set` loop iterations inside `acquire()`. Reductions in `bcache_spins` and `spins / 1,000 acquires` directly measure spinlock contention relief, which does not automatically translate into proportional wall-clock throughput gains when VirtIO disk I/O, per-buffer `sleeplock`, or filesystem inode locks dominate execution time.
- **`vmresident` Leaf PTEs != Total System RAM**: The diagnostic `vmresident()` probe walks the target user virtual range `[base, base + n*PGSIZE)` with `walk(pt, va, 0)` and counts valid user leaf PTEs (`PTE_V | PTE_U`). Intermediate Sv39 L1/L0 page-table pages (e.g., ~8 L0 page tables spanning a 16 MiB virtual range) remain allocated until `uvmfree()` at process exit; quiescent `kmem` free-page checks distinguish retained page-table pages from data-page leaks.
- **Allocator Control in Buffer Cache A/B**: Because the full Lock Lab modifies both `kernel/kalloc.c` (per-CPU page freelists) and `kernel/bio.c` (hash-bucket buffer cache), all `bc-A` vs `bc-B` vs `bc-C` buffer-cache experiments hold `kernel/kalloc.c` identical so observed spin/throughput deltas are strictly attributable to `kernel/bio.c`. Full `lock` branch results (`kalloctest` + `bcachetest`) are reported separately under `LOCK_FULL`.

## 3. Known Architectural Boundaries of Teaching xv6

- **Fixed `NBUF = 30` Exhaustion Contract**: Following upstream xv6 semantics, if all `NBUF` buffers simultaneously have `refcnt > 0` (pinned by active callers/log), `bget()` triggers `panic("bget: no buffers")` rather than sleeping on a free-buffer condition variable.
- **Disk Bitmap Exhaustion (`balloc`)**: While writes exceeding `MAXFILE` (`65,803` blocks) cleanly return `-1` in `writei()`, exhausting all physical disk bitmap blocks in `balloc()` triggers upstream xv6's `panic("balloc: out of blocks")` (verified on an isolated disposable `FSSIZE=1200` image in `FS07`).
- **Normal Shutdown vs. Power-Loss Crash Recovery**: `FS08` validates persistence across a clean QEMU shutdown and reboot on a shared disk image; it does not claim asynchronous power-fail fault injection inside VirtIO DMA.
