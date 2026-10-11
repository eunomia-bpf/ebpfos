# Nested source CPU indices — 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Generic finite boolean/select trees for GS arithmetic; original conditions, exact BTF offsets and per-global write authority | **1 focused original gain:** `account_system_time`, with real `account_guest_time` retained; both independently checked. Paired baseline rejects `ADD64mr`; matching L1 admits, **133 processed instructions**. **Next containing WK full run pending.** | **1,024/1,024** final source records match separate native Linux across four CPUs, all three slots, **64 zero results / 292 wrapping additions**, returned flags and unchanged neighboring bytes. |

Raw `results/u-cpu-finite-indices-20261011/` is compressed and retained;
[key data](cpu-finite-indices-20261011.csv) includes identities, every host
verdict and final differential pair. All 33 paired compiler products match
except `kop-bindings.so`; its two builds use the same frozen headers except
this rule. LLVM verification passes all **40** existing/extended host cases,
including nested unknown and out-of-object indices that still reject.
The 31-node threshold limits compiler expansion; it changes no source loop
or verifier budget. Each executed path performs one existing GS operation.

Canonical load: fixture-free committed L1 **3fde97bea**, image
`2cb639d4f871`, actual 2,368-byte writable-memory argument ABI; load only.
Differential: the existing [GS family carrier](percpu-xadd-20261011.md),
image `3e165cbc282b`, with private ordinary Linux per-CPU storage, versus
canonical native image `b068d04e3e74` in a separate guest. No new kernel
fixture or kernel change was built. This executes the instruction-family
source, not Linux time accounting. The first random-only 1,024 pairs also
matched; final inputs add explicit zero/wrap coverage.

Retained setup failure: the old carrier path had been rebuilt without its
storage; binding found **0** matching layouts and refused MOV/ADD before
KVM. The preserved family image restored the actual bindings. Annotations
**0 added / 1 total**. `init_cea_offsets` and `nr_processes` remain rejected:
remote source selection still needs a valid, live typed producer; nullable,
read-only `per_cpu_ptr` cannot supply it without further source proof.
