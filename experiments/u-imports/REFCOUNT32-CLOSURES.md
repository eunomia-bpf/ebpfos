# Complete private 32-bit counter bodies — 2026-10-07

The original configured `refcount_dec_if_one` and `refcount_warn_saturate`
bodies compile together with a private compiled fixture caller. Neither has
an external source callee. This extends the tested numeric counter subset;
it does not implement reference ownership, lifetime transfer or destruction.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `refcount_dec_if_one` | 1 | 1 | 1 |
| `refcount_warn_saturate` | 1 | 1 | 1 |
| Distinct bodies | 2 | 2 | 2 |

The existing C++ section pass removes only `.smp_locks` metadata. The existing
MC lifter handles the original locked 32-bit compare-and-exchange and its
success flag. The source volatile saturation store remains. Write analysis
records two exact four-byte `refcount_struct.refs.counter` footprints, one
atomic and one volatile, using the canonical `refcount_t` BTF layout. No
instruction-level rule, kernel change, native import or permission is added.
Canonical `CONFIG_BUG=n` has already eliminated warning output and the event
switch from source IR; the experiment does not remove an observable warning.

Separate real four-vCPU native/BPF KVM arms compare **1,024 paired cases,
zero differences** in returns, counter post-state and guards. Inputs cover
zero, one, nearby counts, signed boundaries, saturation boundaries and
wraparound bit patterns. The successful one-to-zero case and unsuccessful
CAS cases are both present. A compiled caller owns the full four-byte aligned
counter; no live native object is imported or taken over. These sequential
private observations do not establish races, alias invalidation or ownership.

The exact object passes a fresh stock load in the canonical image too:
**84 processed instructions**, unchanged 1,000,000 limit; three JIT
subprograms, 325 JIT bytes. Source IR/raw BTF/config/admission image are
canonical Linux `2d3e88d9f` / LLVM18.1.3. Paired execution uses the separately
identified post-removal `e5604910b` test bed with NET/test-run enabled. The
replaced canonical ELF is not used; the saved raw BTF matches the source pin.

The C/libbpf loader now records function membership from the loaded program's
kernel BTF. It preserves BTF diagnostics separately from program logs and
refuses to credit a typed closure when libbpf discarded optional BTF. This
addresses the observed discarded-BTF problem recorded by lane V. A fresh
function-info request asks only for the function array: reusing returned
map/JIT counts without their output buffers initially failed the metadata
query. Both initial failures remain in raw output. Code and verifier semantics
are unchanged by this reporting fix.

The min/max regression still has **3 compiled /3 admitted /3 running**,
1,024 paired eight-update cases and zero differences, with four source/driver
function records in both admitted images. Repeated controls add no functions.
All 41 host write-contract cases and the remaining ELF/closure-entrypoint
host checks pass.
U's distinct source pilots move **10→12 compiled, admitted and running (+2
each)**. M2's published headline is **21/21,462** after joining the preceding
min/max pilot; these two counter bodies await its independent join. Neither
is in the 1,012-function BusyBox trace. Whole-subsystem admission and all-eBPF
boot remain unproven; general lock/allocator/ownership producers remain open.

Raw: `results/u-refcount32-closures-20261007.tar.gz`: `final/` (commands,
identities, actual admitted BTF members, write reports, paired serial logs
and canonical admission), `minmax-control/`, `host-build.log`,
`host-contracts.log` and the initial
metadata-query failures. Large objects/IR stay in `.build/u-refcount32-closures/`
and `.build/u-minmax-closures/`; existing images are reused.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot refcount32 \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-refcount32-closures \
  --results results/u-refcount32-closures-20261007/repeat
```
