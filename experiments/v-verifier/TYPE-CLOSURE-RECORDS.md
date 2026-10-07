# Record cursor/copy closures, 2026-10-07

`rb_iter_head_event` passes with its original `rb_event_length` callee:
**one new configured-image function admitted and running, 1,024 paired
returns and forty-word post-states, zero differences**. Both source bodies
remain direct BPF subprograms. Exact-object canonical stock admission and
M2's source/body/execution evidence join succeed. The callee was already
counted; this adds one function. Neither candidate root is BusyBox-traced.

`rb_validate_buffer` compiles with the same original decoder but fails stock
admission at the record cursor's alignment. Its separate native oracle
completes 1,024 cases; there is no paired execution or accepted gain. This
is an outstanding range/alignment obligation, class (b), rather than missing
BTF or an invalid BPF instruction form.

## Source and caller contracts

The pinned original IR is Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57`,
LLVM 18.1.3. Recursive extraction and the C++ closure audit retain every
source callee, with no imported globals or unresolved indirect calls. The
iterator's complete final graph contains the eBPF entry, fixture constructor,
`rb_iter_head_event` and `rb_event_length`. The validator has the analogous
four-body graph. No source algorithm is reproduced in the fixture.

Fixture declarations come through libbpf's C BTF API from the pinned raw BTF,
SHA256 `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The changed shared ELF is recorded but not used for type generation or
re-pinned. Source layouts are a 16-byte page header with a flexible tail,
64-byte page descriptor, 96-byte iterator and four-byte event header.

The driver constructs private whole source objects. These selected reader
closures have no construction export to invoke. The iterator receives a real
96-byte initialized source tail and a persistent 64-byte test-owned output
buffer. The latter is ordinary BPF data-map storage, not a native subsystem
import; the separate native oracle uses its own static buffer. Private source
objects remain stack-backed, including their actual typed pointer fields.
Pointer results compare NULL, output identity, or unexpected identity.

The 1,024 inputs cover all 32 event tags, both delta-zero/one cases, four
aligned cursor positions and four profiles: normal, cached result, insufficient
output capacity, and a stale page stamp. There are 256 cache hits, 88 successful
copies and 680 resets. Successful copy lengths are 4, 8, 12, 16, 20, 24, 28 and
32 bytes; stale-stamp resets also preserve the bytes already copied before
reset. No unexpected result identity occurs.

Every row compares all iterator fields, normalized pointer identities, source
timestamp/commit, all 96 source-tail bytes and all 64 output bytes, plus fixture
link/descriptor metadata. There is no digest or shortened scalar result.
The source's capacity, commit, timestamp and reset checks remain unchanged.
The `cpu_buffer` field is NULL and unused: this is not a per-CPU pilot.

## Visible compiler form

The optional C++ LLVM pass
[`memory_loops.cpp`](../../tools/componentizer/idioms/memory_loops.cpp)
uses LLVM's `expandMemCpyAsLoop` utility for dynamic nonvolatile memcpy.
Baseline TTI selects scalar byte transfers, avoiding the source x86 TTI's
possible vector operations. The original destination, source and length are
unchanged. Zero length copies zero bytes; nonoverlap remains the intrinsic's
precondition. No cap, runtime admission check, opaque service or source branch
is introduced. Every load, store and loop backedge is verified. Volatile,
atomic and overlapping transfers are outside this prototype.

The C++ assembly lifter recognizes an empty, void, operand-free x86 statement
with only compiler-memory and unused flag clobbers. It preserves the memory
clobber, side effects and call properties and drops only the unused x86 flag
constraints. All three source compiler barriers remain in the final graph.
Nonempty assembly and hardware fences do not use this rule. This x86 fixture
does not prove concurrent producer ordering or another architecture's mapping.

The representation carries actual allocation capabilities through the
source's page/iterator fields and direct calls. BTF describes those layouts;
it does not manufacture bounds or lifetime. Source-private visibility agrees
across LLVM, ELF and BTF; all four bodies retain function records. No trusted
cast, special verifier or ELF/bytecode rewriting is used. Both compiler forms
remain opt-in pilots; broad rollout stays stopped.

## Failed controls and remaining limits

The validator uses a private 64-byte initialized tail and commit profiles
0/4/8/24. Its native returns include 0, 1, 2, 3 and the full-width `-1` error.
After the decoder call, stock state represents the cursor's low bits as
unknown, so the next four-byte header read rejects:

```text
misaligned stack access off (0xffffffffffffffc0; 0x7)+0 size 4
processed 190 insns (limit 1000000) max_states_per_insn 1 total_states 9 peak_states 9
```

The iterator's initial 64-byte source allocation also rejects. The verifier
retains the actual page/output pointer identities and reaches the byte-copy
loop, but cannot relate head/commit/length strongly enough to bound every
source byte inside that allocation:

```text
invalid variable-offset read from stack R0 var_off=(0x0; 0xfffffffffffffff8) off=0 size=1
processed 934 insns (limit 1000000) max_states_per_insn 3 total_states 26 peak_states 26
```

The successful fixture supplies a genuine larger allocation, not a larger
annotation. All added bytes are initialized and compared. It leaves the
source's narrower logical checks unchanged and does **not** establish their
relational proof for the rejected 64-byte context. The stock verifier proves
this caller's actual source/destination bounds. General record validation,
Linux linked-list traversal, live producer publication, concurrent page
replacement/reclamation and independently callable public exports remain
unproven. Shared-field write authority is not established by private fixtures.

## Execution and evidence

Each native and eBPF run uses a separate four-vCPU KVM guest, 3,072 MiB, with
the same logical fixtures. Execution image: Linux
`7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
stock verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
The successful program processes 1,334 instructions, maximum four states per
instruction, 40 total/peak states; JIT size 1,808 bytes. Limits are unchanged.

Fresh four-vCPU canonical-image admission of the **exact same object**
retains all four function records and reports the same 1,334/40 statistics.
The canonical image does not support this test-run operation; no execution
there is claimed. M2 joins pinned raw-BTF source inputs, complete graphs,
verified bodies and the paired KVM outputs. These are component-closure
tests, not an all-eBPF boot or live-kernel substitution.

Compiler diagnostics additionally compare original and loop-lowered source
natively on the host: 1,024 returns/post-states, zero differences. The assembly
regression reports 12,096 matching host bit-update pairs, with shared, escaped,
unaligned and locked controls rejected. Host tests are not execution evidence.

Compressed untracked evidence; every listed payload was checked:

| Archive under `results/` | Payloads | Bytes | SHA256 |
| --- | ---: | ---: | --- |
| `v-record-validation-2d3e88d-20261007.tar.gz` | 50 | 55,974,728 | `6f70a6dacabee0edcac2ae04d95315513c32991ed67b78c072e9d0f2829e1af0` |
| `v-record-iterator-2d3e88d-20261007.tar.gz` | 62 | 66,931,007 | `d64c098d3454fe833532bedfbb9e9e1b29a05ab95f7d45c87b3070afda54fd16` |
| `v-record-iterator-extent-2d3e88d-20261007.tar.gz` | 65 | 66,120,585 | `31cede61aa81cc64ddda00b405e5129e74dd1732acb1468b56e71bc42abe6862` |
| `v-record-iterator-canonical-admission-2d3e88d-20261007.tar.gz` | 13 | 6,797,690 | `58e4bf284b49b67716d8239ce2efa27a274a1198f4bde8c523626d528756d86f` |

Successful object SHA256:
`63883211867ae0538464bfabeae271b7e8777bb6e0f2047c40b17eb785238045`.
Archives retain source/final IR and graphs, exact declarations, compiler and
fixture snapshots, commands, native/eBPF raw outputs, stock failures and
image identities. Expanded results and unused build intermediates are removed;
one lane build directory is reused.

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --fixture record-iterator --retain-members --memory-loops \
  --results results/v-record-iterator-repeat \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
# The record-validation fixture retains the unresolved alignment control.
```

**End counts:** one new accepted/running function, **12 distinct V
configured-image accepted/running functions**, seven BusyBox-traced functions
unchanged, 23,360 paired cases. Across these two selected roots, final
classes **(a)/(b)/(c): 0/1/0**. The successful iterator alone is 0/0/0;
its rejected smaller-allocation control is not an additional terminal root.
