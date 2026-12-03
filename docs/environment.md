# Experimental Environment & Kernel Configuration

- **Upstream Base**: MIT 6.S081 Fall 2020 (`xv6-labs-2020`, RISC-V Sv39)
  - File System baseline: `74a81c619dcb9f5daad16b227d799c30c4d563ab`
  - Lazy Allocation baseline: `b34ddc999a5554d62d981971dd35b63c0c311c5c`
  - Lock / Buffer Cache baseline: `a4eaf20da42a8777be05502dc342633ec97c3029`
- **Emulator**: `QEMU emulator version 5.1.0` (`-machine virt -bios none -m 128M -nographic`, VirtIO MMIO disk)
- **Cross-Compiler**: `riscv64-linux-gnu-gcc (Ubuntu 9.4.0-1ubuntu1~20.04) 9.4.0` (`-Wall -Werror -O -fno-omit-frame-pointer -ggdb`)
- **Host Resources**: Ubuntu 20.04 LTS (`x86_64`), `2` host vCPUs (`Intel Core i9-14900HX`), ~3.8 GiB RAM (runs with `CPUS >= 3` explicitly record guest vCPU oversubscription)
- **Kernel Compile-Time Constants**:
  - `PGSIZE = 4096`, `BSIZE = 1024`, `NBUF = 30`, `MAXOPBLOCKS = 10`, `LOGSIZE = 30`
  - `NCPU = 8`, `NPROC = 64` (`10` under `LAB_FS`), `NOFILE = 16`, `NFILE = 100`
  - `FSSIZE = 200000` blocks (`LAB_FS`) / `10000` blocks (`LAB_LOCK`)
  - File System `MAXFILE`: `268` blocks (`274,432` B) in Baseline A -> `65,803` blocks (`67,382,272` B) in Extended B/C
