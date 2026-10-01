# M1 block module status (2026-10-01)

- Native `brd=m` works on pinned kernel `7cdde962e973`: 4-vCPU KVM
  `/dev/ram0` 1 MiB write/read SHA-256 and `cmp` pass.
  Raw: `results/m1-native-20261001T091122Z/guest.log`.
- Inventory: unchanged `brd.c` 443 lines / 10,152 bytes, `brd.ko` has 39
  undefined symbols and text/data/BSS 5,340/1,388/40 bytes. No explicit
  IRQ, DMA, or timer; `cond_resched` occurs in teardown. Page contents,
  xarray, its lock, `bio`, and `gendisk` cross the proposed boundary.
- Unmodified `brd.c` builds to BPF ELF via the shared arch port with Clang
  18.1.3 and 19.1.1 (`results/m1-20261001/brd-arch-string/`,
  `results/m1-20261001/brd-clang19-nog/`). Clang 19 crashes with `-g` on
  this source, so its successful build used `-g0`.
- Shared arch `asm/string.h`: 109 lines / 2,533 bytes, including dynamic
  chunked memcpy/memset and arena copy/fill; M1-only arch additions: 0.
  Clang 19 `-mcpu=v4` emits BPF arena casts; dynamic arena routines load on
  the stock verifier in 4-vCPU KVM (1,795 insns):
  `results/m1-effect-20261001T094803Z/guest.log`. Clang 18 emitted scalar
  arena dereferences rejected by the verifier.
- Block L1 cost: 3 scoped bio kfuncs plus scope (62 lines / 1,898 bytes),
  segment UAPI (13 lines / 266 bytes). A component-flagged probe using all
  three effects loads on the stock verifier in 4-vCPU KVM:
  `results/m1-effect-20261001T093612Z/guest.log`.
- Generated `block_device_operations.submit_bio` route leaves the native
  module's control plane intact. In 4-vCPU KVM, direct I/O continued across
  native-to-native quiesce/switch/resume: `results/m1-native-20261001T092749Z/`.
  A later 512-page run switched to an unpublished provider, faulted once,
  retried natively, and compared all bytes: `results/m1-native-20261001T095815Z/`.
  That image also contained concurrent uncommitted L1 admission changes;
  rerun against their committed kernel before treating it as a stable build.
- `llvm-extract` isolated unchanged `submit_bio` closure: 3 definitions,
  19 declarations in `results/m1-20261001/brd-arch-string/brd-submit.ll`.
  It still directly accesses Linux `bio`, page, xarray, and `brd_device`.
- Outstanding: lower those accesses to typed effects/handles, migrate owned
  state into arena, load the resulting provider, and perform checksummed
  takeover plus rollback. Arena compat gives isolation, not verification.
