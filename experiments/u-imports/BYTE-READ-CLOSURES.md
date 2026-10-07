# Private byte-stream and cursor closure — 2026-10-07

The transitional removal remains delivered by `a2df0567`; its
[inventory and build results](../../docs/history/2026-10-06-transitional-removal.md)
remain the removal record. This step extends the
[field-write design](../../docs/idioms/kernel-writes.md) with an explicit byte
view of a source `void *`, exercised in a closed private caller context.
It adds no native binding, argument helper or kernel change.

## Compiler rule

`write_contract.cpp` declares an existing non-atomic `i8` store from a BTF
`void *` formal only when every address-graph terminal is that same formal.
All GEPs must use byte elements in address space zero; PHIs, selects and
bitcasts retain the root. Loaded/erased/mixed roots, record projections,
larger stores and pointer representations refuse. The existing exact typed
scalar rules handle the cursor. Symbolic byte offsets retain their original
SSA expression, width and stores. This is a source-write declaration, not a
permission, inferred object layout, allocation bound or lifetime proof.
The stock verifier still checks the actual caller's storage.

The orchestration option `--memory-loops` invokes the existing C++ pass using
LLVM's standard nonvolatile dynamic memory-intrinsic expansion. One dynamic
memcpy becomes its original length-controlled byte loop. No cap, additional
bounds guard, substituted algorithm or source rewrite is introduced. The
native oracle uses the original intrinsic and source branches. Its memcpy
non-overlap precondition remains required. Code generation uses default LSR,
without the rounded-index or coupled-bound pilot options.

## Measured outcomes

| Caller context / diagnostic | Compiled source bodies | Stock admitted | Running | Paired cases / differences |
| --- | ---: | ---: | ---: | --- |
| Constant available windows 0, 32, 64 | 3 | 3 | 3 | 1,024 / 0 |
| Earlier variable window `(seed >> 3) & 63` | 3 | 0 | 0 | None: 1,024 native cases, no BPF cases |
| Previous write-contract tool on the same lowered input | Stopped before codegen | Not attempted | Not attempted | No execution claim |

The successful object contains `memory_read_from_buffer`, `chacha_permute`
and `chacha_block_generic`, linked into one driver with no undefined source
implementation. All three source FUNC records are present in both the
running program and the fresh canonical admission. ChaCha provides the
source bytes through its original compiled export. Both ChaCha members were
already covered; **one new memory reader moves completed U compiled/admitted/
running coverage 51→52**, private writes 47→48. The aggregate includes two
previous inlined queue-body diagnostics excluded from M2's image-root count.
M2 currently publishes **72/21,462**; this new source admission awaits its
join. No traced-root, shared-object, complete-subsystem or boot credit is
inferred.

For the same current lowered source, the previous C++ declaration tool exits
with `write has no exact argument/extent contract`. This step removes that
compiler barrier. The variable-window failure is a different earlier caller
context, **not** a before/after demonstration that its bounds are fixed.
It stops at `invalid access to map value, value_size=264 off=264 size=1`,
after 3,920 analyzed instructions (states 4/52/52). The stock analysis does
not establish the relation between the cursor and remaining copy length.
Narrowing the pilot to constant windows proves neither arbitrary extents nor
that broader caller. Its exact final IR/object and failure are retained.

## Execution and observations

Separate native and BPF runs use real KVM with four vCPUs. The private driver
owns a ChaCha state, distinct 64-byte source/output buffers and a signed
64-bit cursor, each with guards: **all 264 state/guard bytes** are observed.
It also records the complete intermediate 64-byte output after the first
read, both calls' returns/cursors, final output and input selection. Two
selections × 512 seeds exercise zero, partial, full and clamped copies,
available windows 0/32/64, offsets 0/1/31/63/64/65/−1/S64_MAX and a second
read into the output suffix. Original error and exhausted-offset branches
remain. Guard checks and observations belong to the test fixture, not the
compiled source's admission path. This remains bounded differential evidence.

Fresh admission on the canonical stock image processes **8,304 instructions**
with unchanged limit 1,000,000; max states per instruction 4, total 126,
peak 86. The execution bed reports four JIT subprograms / **2,793 bytes**.
The declaration retains **22 write records**: 17 ChaCha fields, two stack
records, its output-buffer record, the memory-reader byte store and the cursor
store. **93 write-contract host controls** and **279 current M2 host tests**
pass. A host test initially raced a relink of its executable and received
EACCES; its raw diagnostic remains. Sequencing the completed build before
running a copied executable resolved that orchestration race.

## Identities, evidence and reproduction

Input: canonical Linux `2d3e88d9f`, LLVM18.1.3, saved matching IR/BTF/config
and image under `/workspaces/canonical/20261006-2d3e88d9f/`. The overwritten
canonical `vmlinux` ELF is not used. Execution bed: clean kernel
`e5604910b9cd2999d749654d202118fa727c1c83` (Linux 7.1.8 with NET test-run
support), image SHA256 `171cf5a0b3e34cb7e5f766e4cd75a52ccdf3b009f71593361bad1c177ab100ca`.
Canonical admission image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Unchanged upstream verifier SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Exact successful object SHA256
`2492fdf898813cdd4cf0b71248b332e93987d4314b7ec7e342a9535ff1485bab`.

Raw: `results/u-byte-read-closures-20261007.tar.gz`, **82 files / 3,303,410
payload bytes**, SHA256
`829acce2499272ec696ee70d4eb8c4f5e32b37900bfe754a084bf5e3160a133d`.
Every archived member was byte-checked before deleting the expanded run.
Includes commands, input/artifact hashes, source-write tables, original-tool
refusal, all guest outputs and the broader-context rejection. Cited original
source/oracle IR, memory-loop input, final IR, objects and runners remain in
`.build/u-byte-read-closures/`; the rejected final/object remain under its
`variable-window-control/`. Duplicate source/oracle copies were byte-checked
against the retained originals before removal; 56,915,304 redundant build
bytes were pruned. Deleted Python producer presence remains **0/82**.

```sh
python3 experiments/u-imports/run-write-closures.py \
  --pilot bytereader --memory-loops \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-byte-read-closures \
  --results results/u-byte-read-closures-20261007
```

Shared write authority, ownership publication, isolated C subobject bounds
inside map storage and complete locking/allocator/reference producer closures
remain open. No rollout or general idiom handling is claimed.
