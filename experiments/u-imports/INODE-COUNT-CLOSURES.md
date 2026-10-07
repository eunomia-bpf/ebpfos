# Private inode byte accounting — 2026-10-07

Three original Linux `2d3e88d9f` / LLVM18.1.3 bodies compile, pass the stock
verifier and run in a private compiled caller context. Each body has a closed
singleton source closure; all three are linked and admitted together.

| Original source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `inode_set_bytes` | 1 | 1 | 1 |
| `__inode_add_bytes` | 1 | 1 | 1 |
| `__inode_sub_bytes` | 1 | 1 | 1 |

The existing C++ write analysis records nine source write sites, covering
exactly `inode.i_blocks` (eight bytes at offset 112) and `inode.i_bytes` (two
bytes at offset 108). Source stores, arithmetic shifts, carry/borrow branches
and original prototypes are retained. No compiler rule or kernel change is
needed. The declarations describe the source footprint; they grant no shared
write authority. Static subprogram checking preserves the actual caller's
writable allocation facts.

The fixture owns an unpublished, ordinary 504-byte source-layout inode.
The original `inode_set_bytes` export constructs its accounting fields;
the test then adds and subtracts, or subtracts and adds, through the original
source exports. BTF-generated fixture declarations include size and offset
assertions. No live native inode is supplied, copied, replaced or routed.

Separate four-vCPU native and eBPF KVM guests match **1,024 paired cases,
zero differences**. Sixty-four initial/delta combinations are repeated with
eight guard patterns per operation order. Inputs include zero, 511, 512, 513,
1,023, 65,535, 1 MiB and the signed 64-bit maximum, as appropriate. The native
arm independently checks the full block count and remainder after the first
operation, and both fields must return to their initial values after the
inverse operation. Every other inode byte and both surrounding guards remain
unchanged. Counter underflow tests the original unsigned block encoding;
it does not describe a valid live filesystem accounting state.

Fresh stock admission of the exact same object in the **canonical** four-vCPU
guest reports **6,690 analyzed instructions**, unchanged **1,000,000** budget,
max states 4 / total 118 / peak 113. Loaded kernel BTF records all three source bodies
and the driver: **four JIT subprograms, 721 JIT bytes**. The loader's
`functions=2` denotes fixture operation orders, not source-body count.
Differential execution uses the separately identified `e5604910b` test bed
with NET/test-run support. Saved canonical raw BTF is used; the overwritten
canonical ELF is not an input.

Limits: this is private integer-field accounting, with sequential fixture
invocations. Source locking prerequisites for a shared inode, concurrent
observation, inode allocation/lifetime and ownership transfer remain open.
`inode_get_bytes` is not selected or credited: its full closure includes spin
locking, preemption and contention code. No callee is omitted from the three
tested bodies. [Write design](../../docs/idioms/kernel-writes.md).

ELF/program-set and closure-entrypoint checks, the runtime reference-model
host tests and **154** current M2 host tests pass. All 16 recorded source/tool/
object identities match. Retired product Python producers remain 0/82;
the core removal audit finds no new binding/substitution mechanism. Twelve
foreign dirty performance recipes remain preserved under AGENTS.md.

U's distinct source pilots move **20→23 compiled/admitted/running (+3 each)**.
None of these three bodies is in the 1,012-function BusyBox trace. M2's latest
independently published headline remains **32/21,462**, pending this evidence
join; complete-subsystem/switching admissions remain zero, all-eBPF boot
untested. This is an idiom pilot, with no broad rollout.

Raw: `results/u-inode-count-closures-20261007.tar.gz`: source-write and closure
audits, admitted BTF membership, separate-oracle cases, full serial/verifier
logs and identities. Large IR/objects remain in `.build/u-inode-count-closures/`.
The existing kernel build is reused; unused candidate extraction artifacts
are deleted.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot inodecounts \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-inode-count-closures \
  --results results/u-inode-count-closures-20261007/repeat
```
