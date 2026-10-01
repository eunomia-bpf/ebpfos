# M1 block module status (2026-10-01)

- Native baseline works: pinned kernel `7cdde962e973` built with `brd=m`,
  one 32 MiB disk. `brd.ko` registers `block_device_operations.submit_bio`.
- Real 4-vCPU, 1 GiB KVM run loaded `brd.ko`; 1 MiB random write/read on
  `/dev/ram0` matched SHA-256 and `cmp`. Raw console and provenance:
  `results/m1-native-20261001T091122Z/`.
- Inventory: source 443 lines / 10,152 bytes; 39 undefined module symbols
  (`results/m1-20261001/brd-undefined.txt`); ELF text/data/BSS
  5,340/1,388/40 bytes. State to migrate includes disk contents and page
  counts; `gendisk`, `bio`, backing pages, xarray, and its lock are currently
  kernel-side crossings.
  `cond_resched` appears in teardown; there is no explicit IRQ, DMA, or timer.
- Unmodified `brd.c` compiles to BPF LLVM IR via the arch port with Clang
  18.1.3 (`results/m1-20261001/brd-bpf/`). Shared `asm/string.h` now emits
  constant-size chunks and a byte tail: the normal BPF ELF build passes with
  no `memcpy`/`memset` imports (`results/m1-20261001/brd-arch-string/`). The
  ELF still has no arena-owned state or BPF program entry and retains raw
  Linux pointer imports.
- Real 4-vCPU KVM loader diagnostic: libbpf rejects the ELF at
  `__register_blkdev` missing BTF (`OPEN_FAIL -2`); the stock verifier was
  not reached. Raw log: `results/m1-bpf-load-20261001/guest.log`.
- Shared arch addition: `asm/string.h`, 47 lines / 1,066 bytes. M1-only arch
  additions: 0; L1 services: 0. The lane-local compiler and runner are
  diagnostics.
- Generated `block_device_operations.submit_bio` route runs with the native
  module's control plane. Real 4-vCPU KVM direct I/O stayed active across a
  native-to-native quiesce/switch/resume; 512 pages compared and 1,024 routed
  native entries counted: `results/m1-native-20261001T092749Z/guest.log`.
- `llvm-extract` isolated the unchanged `submit_bio` closure (3 definitions,
  19 declarations) at `results/m1-20261001/brd-arch-string/brd-submit.ll`.
  Bio/page/xarray accesses are still direct Linux pointer operations.
- Next: cut the closure into arena-owned `brd_device` state and typed block
  effects for bio iteration, backing pages/xarray, and lock handles. Then
  admit a provider on the stock verifier and switch the route to it with
  checksum-preserving rollback. Arena compat gives isolation, not verification.
