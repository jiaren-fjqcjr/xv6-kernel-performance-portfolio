# Buffer Cache Lock Ordering & Field Protection Specification

> **Policy Note**: Consistent with the MIT 6.S081 Collaboration Policy, this document describes high-level synchronization invariants, lock acquisition graphs, and verification methodology without publishing lab solution source code.

## 1. Two-Tier Synchronization Model

xv6 separates **cache metadata synchronization** from **per-block I/O & content serialization**:

1. **Spinlocks (`struct spinlock`)**:
   - Protect in-memory hash bucket circular lists, buffer identity transitions, and reference counts across short, non-blocking critical sections with local interrupts disabled (`push_off` / `pop_off`).
   - Partitioned into `BKSIZE = 13` bucket spinlocks (`bcache_b0` .. `bcache_b12`) plus a dedicated cross-bucket eviction coordinator spinlock (`bcache_steal`).
2. **Sleeplocks (`struct sleeplock b->lock`)**:
   - Protect the 1,024-byte payload (`b->data`) and validity state (`b->valid`) across blocking VirtIO disk reads, writes, and log transactions.
   - **Strict Separation Rule**: No `bcache` spinlock is ever held when calling `acquiresleep(&b->lock)` or performing VirtIO disk I/O, and `brelse()` releases `b->lock` *before* acquiring the home bucket spinlock.

## 2. Field Protection Table

| Structure / Field | Reader / Mutator Paths | Protecting Lock | Invariant |
|---|---|---|---|
| `bcache.bucket[k].next / prev` | `bget`, `brelse` | `bcache.lock[k]` | Valid circular doubly-linked list; total nodes across all `k` equals `NBUF` (`30`). |
| `b->dev`, `b->blockno` | `bget` (lookup & recycle) | `bcache.lock[home]` (+ `bcache.steal_lock` & `bcache.lock[donor]` on steal) | Immutable while `b->refcnt > 0`; at most one active slot holds a given `(dev != 0, blockno)`. |
| `b->refcnt` | `bget`, `brelse`, `bpin`, `bunpin` | `bcache.lock[bhash(dev, blockno)]` | `b->refcnt >= 0`; a buffer is eligible for local reuse or cross-bucket migration iff `b->refcnt == 0`. |
| `b->valid`, `b->data[BSIZE]` | `bread`, `bwrite`, filesystem callers | Per-buffer `sleeplock b->lock` | Reset (`b->valid = 0`) while installing new `(dev, blockno)` before releasing bucket spinlocks and acquiring `b->lock`. |

## 3. Lock Acquisition DAG (Deadlock Freedom)

```text
  [Fast Path: Cache Hit / Local Reuse / brelse / bpin / bunpin]
     bcache.lock[idx]  ---> (release) ---> acquiresleep(&b->lock)

  [Slow Path: Cross-Bucket Eviction & Migration]
     bcache.lock[idx]  ---> (release FIRST: no bucket -> steal edge!)
          |
          v
     bcache.steal_lock
          |
          v
     bcache.lock[idx]          (Re-check 1: (dev, blockno) hit? Re-check 2: local refcnt == 0?)
          |
          v
     bcache.lock[donor]        (donor = (idx + step) % BKSIZE, step in 1..BKSIZE-1 => donor != idx)
          |
          v
     (release donor, idx, steal_lock) ---> acquiresleep(&b->lock)
```

### Why Deadlock Cannot Occur on `bcache` Spinlocks
1. **No Self-Deadlock**: `donor = (idx + step) % BKSIZE` for `1 <= step < BKSIZE` guarantees `donor != idx`, so `bcache.lock[idx]` is never acquired twice by the same CPU.
2. **No AB/BA Cycle Between Buckets**: A CPU holds two bucket spinlocks (`lock[idx]` and `lock[donor]`) **only while holding `bcache.steal_lock`**. Because `bcache.steal_lock` serializes all multi-bucket acquisitions, two CPUs cannot simultaneously hold `lock[A]` waiting for `lock[B]` and `lock[B]` waiting for `lock[A]`.
3. **No `bucket -> steal_lock` Inversion**: The miss path unconditionally releases `bcache.lock[idx]` *before* acquiring `bcache.steal_lock`. No code path (`bget`, `brelse`, `bpin`, `bunpin`) ever acquires `bcache.steal_lock` while holding any bucket lock.

## 4. Critical Defect Caught & Resolved During Audit (`impl` -> `opt`)

1. **TOCTOU Duplicate Block Insertion on Concurrent Cold Miss (`B02`)**:
   - *Symptom*: In the initial implementation (`bc-B`), after dropping `bcache.lock[idx]` and acquiring `bcache.steal_lock` + `bcache.lock[idx]`, `bget()` re-checked `bucket[idx]` only for `b->refcnt == 0` without re-scanning for `(dev, blockno)`. When two processes concurrently missed on the same uncached block while `bucket[idx]` had zero idle buffers, the first process stole a buffer and inserted `(dev, blockno)` with `refcnt = 1`; the second process then failed the `refcnt == 0` check and stole a *second* buffer for the same `(dev, blockno)`, violating single-copy cache coherence.
   - *Resolution (`bc-C`)*: Re-scan `bucket[idx]` for `(dev, blockno)` immediately after re-acquiring `bcache.lock[idx]` under `bcache.steal_lock`, before attempting local `refcnt == 0` reuse or cross-bucket stealing.
2. **13x `bcache_steal` Lock Registration Inflation**:
   - *Symptom*: Initializing `bcache.steal_lock` inside the `for (i = 0; i < BKSIZE; i++)` loop registered the same spinlock pointer 13 times in `kernel/spinlock.c`'s lock statistics table, multiplying `bcache_steal` spin and acquire counts by 13x in `/statistics`.
   - *Resolution (`bc-C`)*: Initialize `bcache.steal_lock` once prior to the bucket initialization loop and assign distinct `"bcache_b0"` .. `"bcache_b12"` diagnostic names so per-bucket contention is directly observable.
