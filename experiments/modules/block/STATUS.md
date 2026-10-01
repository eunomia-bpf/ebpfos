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
- Block L1 cost: 3 bio kfuncs (62 lines / 1,898 bytes), 2 handle-backed
  sparse-page kfuncs (63 lines / 1,778 bytes), bio scope (44 lines /
  1,021 bytes), segment UAPI (13 lines / 266 bytes), plus 2 object fields,
  init/destroy, and BTF registration. All 5 kfuncs load on the stock verifier
  in 4-vCPU KVM: `results/m1-effect-20261001T100400Z/guest.log`.
  Bio/page service KUnit passes 3/3 in 4-vCPU KVM:
  `results/m1-kunit-20261001T100502Z/guest.log`.
- Generated `block_device_operations.submit_bio` route leaves control plane
  native. A 4-vCPU KVM 512-page run switched to an unpublished provider,
  faulted once, retried natively, and compared all bytes:
  `results/m1-native-20261001T095815Z/`. That image included concurrent
  uncommitted L1 edits; a committed-kernel rerun remains necessary.
- `llvm-extract` isolated unchanged `submit_bio` closure: 3 definitions,
  19 declarations in `results/m1-20261001/brd-arch-string/brd-submit.ll`.
  It still directly accesses Linux `bio`, page, xarray, and `brd_device`.
- A single-arena component-flagged probe loads in a KVM image with concurrent
  uncommitted L1 admission edits: `results/m1-effect-20261001T100555Z/`.
  A second map is rejected; no persistent state layout is established.
- Outstanding: lower those accesses to typed effects/handles, migrate owned
  state into arena, load the resulting provider, and perform checksummed
  takeover plus rollback. Arena compat gives isolation, not verification.
