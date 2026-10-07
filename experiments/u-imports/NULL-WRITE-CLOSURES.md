# Complete private pointer-clearing bodies — 2026-10-07

The generic C++ write analysis now enumerates complete zero-valued BTF pointer
fields, keeping the original store or memset. Both selected source functions
are complete singleton closures from the configured canonical image.

| Source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `pidfs_prepare_pid` | 1 | 1 | 1 |
| `bpf_dynptr_set_null` | 1 | 1 | 1 |

Before this rule, the same extracted IR stops at `write is not an exact scalar
BTF field`. After it, the exact source prototypes and bodies remain as static
members of one compiled fixture program. There are two direct compiled calls
and zero external source implementations. The write contract records three
scalar fields and three pointer clears: `pid.ino`, `pid.stashed`, `pid.attr`,
and `bpf_dynptr_kern.data`, `.size`, `.offset`. The source store/memsets,
alignment and ordering remain unchanged. No kernel or verifier change is made.

Fresh canonical four-vCPU KVM admission reports **5,977 analyzed instructions**
(unchanged 1,000,000 limit), three JIT subprograms and 752 JIT bytes. The loader
reads the actual admitted kernel BTF and records both source bodies and the
driver. Separate four-vCPU native/BPF guests execute **1,024 paired cases with
zero differences**, comparing all cleared fields, guards and unrelated pid
bytes. The descriptor begins with NULL or a real non-owning pointer to a live
private stack word; that word stays unchanged. Pid construction starts with
NULL pointer cells, varied `ino`, and deterministic unrelated bytes whose
pointer representations are neither interpreted nor dereferenced.

This is private construction/borrow clearing. It neither releases a pointee
nor implements destruction, ownership transfer, reference publication or
shared-object authority. The descriptor fixture is ordinary private memory,
not a verifier-owned resource disguised as a dynptr. Full source lifecycle
and caller contexts remain necessary before applying this subset elsewhere.
[Design and limits](../../docs/idioms/kernel-writes.md#private-pointer-clearing).

Source IR/raw BTF/config and admission image: canonical Linux `2d3e88d9f` /
LLVM18.1.3. Differential execution reuses the separately identified post-removal
`e5604910b` test bed with NET/test-run enabled. The overwritten canonical ELF
is not used. All 53 host write-contract cases pass, including complete NULL,
volatile NULL, mixed/nested zero spans and refusal of partial/nonzero/copy/
atomic pointer writes, mismatched pointer layouts and nondefault-address-space
NULL stores. Existing scalar/atomic/range/copy checks still pass;
accepted operations are compared before and after analysis. Remaining
ELF/closure-entrypoint host checks pass.

U's distinct source pilots move **12→14 compiled, admitted and running (+2
each)**. Neither new function is in the 1,012-function BusyBox trace. M2's
latest independently joined headline is **24/21,462** (`80999f7d`); this new
pair awaits its join. Complete-subsystem/switching admissions remain zero and
all-eBPF boot is untested. No broad rollout is performed.

Raw: `results/u-null-writes-closures-20261007.tar.gz`, including
`before-contract.log` (old-rule refusal), `final/` (initial bad image path),
`retry/` (first successful object), `final-artifact/` (final orchestration,
identities, write reports, actual BTF members and serial/verifier logs), host
checks and the retired-producer audit. Initial harness failures remain:
the canonical image path was mistyped; an atomic refusal fixture initially
tried to emit BPF instead of using a type-only BTF reference. A diagnostic
request for the unrelated full `dentry` type also found ambiguous BTF tags;
the pilot uses only the exact source argument layouts, without guessing that
pointee's definition. Large IR, objects and tools remain in
`.build/u-null-writes-closures/`; the existing kernel image is reused.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot nullwrites \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-null-writes-closures \
  --results results/u-null-writes-closures-20261007/repeat
```
