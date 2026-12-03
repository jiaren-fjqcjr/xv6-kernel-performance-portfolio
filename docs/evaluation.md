# Experimental Methodology & Evaluation Protocol (V2.0)

## 1. Three-Way Controlled Attribution (`A` vs `B` vs `C`)

Every kernel subsystem is evaluated across three isolated Git worktrees without merging unrelated labs into a confounded branch:

| Module | Baseline `A` (MIT 6.S081 Fall 2020) | Initial Implementation `B` | Audited & Hardened `C` |
|---|---|---|---|
| **File System (`FS`)** | `upstream/fs` (`74a81c6`): `12` direct + `1` L1 indirect (`268` blocks max), no symlinks | `impl/fs`: `11` direct + L1 + L2 doubly-indirect (`65,803` blocks), `sys_symlink` + `O_NOFOLLOW` | `style/fs` (`F1`): wires `symlinktest` into `UPROGS`, replaces out-of-range `bmap` panic with error return, zeroes freed L2/L1 index slots |
| **Lazy Allocation (`LA`)** | `upstream/lazy` (`b34ddc9`): eager `uvmalloc` inside `sys_sbrk` | `impl/lazy` (`f38fbd3`): demand allocation in `usertrap`, `copyin`, `copyout` | `style/lazy` (`L1`): unified `uvm_lazyalloc()` helper, prevents `panic("remap")` on mapped stack guard / non-writable PTEs, fixes 32-bit `uint` underflow wraparound in `sbrk`, adds `copyinstr` lazy page handling |
| **Buffer Cache (`BC`)** | `bc/base` (`a4eaf20`): single global `bcache.lock`, `NBUF=30` | `bc/impl`: 13 hash buckets + `steal_lock` (controlled with identical `kalloc.c`) | `bc/opt` (`B1`): fixes TOCTOU duplicate `(dev, blockno)` insertion after `steal_lock` acquisition, fixes 13x `bcache_steal` registration in `binit()`, adds per-bucket lock naming |

## 2. Pairing, Isolation, and Statistical Rules

1. **Per-Run Golden Image Isolation**: Before every QEMU invocation, a fresh copy of `fs.img.clean` is staged in `/tmp` and destroyed on exit, guaranteeing identical on-disk layout and cold initial buffer state across `A`, `B`, and `C`.
2. **Single-VM Mutual Exclusion & AB/BA Alternation**: At most one `qemu-system-riscv64` instance runs at any time (`flock` guard). Odd pairs execute `A -> B -> C`; even pairs execute `C -> B -> A`, neutralizing host thermal/background drift.
3. **Strict Separation of Timing and Diagnostic Builds**:
   - **Timing Worktrees** (`fs-*`, `la-*`, `bc-*`) contain zero diagnostic syscalls or extra page-table / freelists scans inside timed loops.
   - **Diagnostic Worktrees** (`fs-C-diag`, `la-*-diag`, `bc-*-diag`) are used exclusively to measure mapped leaf PTE counts (`vmresident`), trap vs. syscall fault counts (`vmstat`), quiescent free block/page counts, and cache coherence invariants (`bcachestat`).
4. **Per-Pair Relative Delta Medians**:
   - For each pair $i \in \{1 \dots N\}$, relative change is computed within pair $i$ first (e.g., $1 - \text{spins}_{C,i}/\text{spins}_{A,i}$ when $\text{spins}_{A,i} > 0$), and the **median** and **interquartile range (IQR = Q75 - Q25)** across all $N$ valid pairs are reported in `results/pair_deltas.csv`.
   - Checksums and operation counts (`visits` or `reads`) are verified across paired variants before accepting timing samples.
