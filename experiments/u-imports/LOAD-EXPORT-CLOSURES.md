# Private load-accounting exports — 2026-10-07

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `calc_load_fold_active` | 1 | 1 | 1 | 1 |
| `get_avenrun` | 1 | 1 | 1 | 1 |
| `calc_load_n` | 1 | 1 | 1 | 1 |
| `calc_global_load_tick` | 1 | 1 | 1 | 0 |
| `do_timer` | 1 | 1 | 1 | 0 |
| `calc_global_load` | 1 | 1 | 1 | 0 |

The original Linux `2d3e88d9f` / LLVM18.1.3 bodies are linked together with
their complete source callee closure and original source data definitions.
The timer's direct call to averaging remains compiled. Folding, load export
and repetition-based averaging are leaf bodies in this LTO input; the power
helper is already inlined in the original `calc_load_n`. All six source
bodies occur in the actual loaded program's BTF, alongside the fixture.
Zero undefined object symbols or external source implementations remain.
The three new bodies have saved matching-image function addresses but do
not occur in the historical 1,012-function BusyBox trace. Their credit is
configured-image closure credit, not newly executed BusyBox code.

## Written design and execution form

The [design](../../docs/idioms/kernel-writes.md#folding-and-exporting-the-same-private-instance-pilot-design)
preceded the run. Existing C++ LLVM/BTF analysis keeps the source operations
and derives twelve write records: the eight prior tick/timer/average records,
one eight-byte `rq.calc_load_active` leaf from folding, and three eight-byte
output-buffer ranges at offsets 0, 8 and 16. Buffer extent, alignment and
lifetime come from the actual compiled caller, not the range declaration.
No compiler case for these function names or new L1 operation is needed.
The original power/rounding loop remains compiled; no repetition cap or
source guard is inserted. Source atomics, volatility and compiler barriers
remain intact through the existing section and instruction passes.

The compiled owner uses the same unpublished 2,944-byte source-layout queue
and isolated 48-byte source globals as the preceding tick pilot. It calls
the source folding export twice with opposite adjustments before using the
tick/timer/average path in both orders. The folding export constructs the
numeric active-count value consumed by that path. The owner then supplies
an aligned, guarded 24-byte buffer to the original `get_avenrun`, with
source-valid shift counts 0–63 and offset values including all-one words.
It also calls `calc_load_n` with the resulting source state, its source
one-minute exponent 1884, and zero, small and single-high-bit repetition
counts up to `1U << 31`.

Each answer records 24 full unsigned words: the complete final global state,
intermediate and final queue leaves, both folding returns, all three exported
load words, and the repetition-based averaging return and inputs. Every
unrelated queue byte, padding and surrounding guard is checked; output
buffer guards are checked too. No hashes replace state comparison. Queue
pointer cells stay NULL. The fixture directly initializes private scalar
inputs; it is not a scheduler constructor or a shared run-queue lifecycle.
Answer copies are test observations, not native object copy-in/writeback.

## Measured result

Separate **four-vCPU native and BPF KVM guests match 1,024 paired cases,
zero differences**. All six bodies run on every case. In each 512-case order,
488 first folding calls and 480 second folding calls return nonzero deltas;
the remaining calls exercise the unchanged-active branch. All 64 defined
shift counts occur. The original power loop executes zero through 32
iterations: its inputs include all 32 single-bit counts plus small counts
0–7 and 16–23 (44 distinct repetition values). Eight cases per order use
the highest single-bit count, requiring 32 iterations. These are bounded
test observations, not an exhaustive check of all 32-bit inputs.

The exact object passes fresh stock admission in the canonical four-vCPU
NET=n image: **21,572 analyzed instructions**, unchanged **1,000,000 limit**,
max states per instruction 17 / total 957 / peak 257; **seven JIT
subprograms, 2,644 JIT bytes**. The loaded BTF records every source body.
Execution uses the separately identified `e5604910b` NET/test-run bed.
All 27 input/source/artifact identities are read back unchanged. Saved IR,
raw BTF, config, map and canonical image are used; the overwritten canonical
ELF is not used. There is no kernel change, native binding or substitution.

All **76 write-contract controls** and **219 M2 working-checkout host tests**
pass. Compiling the current shared driver without the export extension also
matches all 1,024 rows of its preceding recorded native guest run; that
regression is a host diagnostic, not a new guest execution claim.
Removed Python product generators remain **0/82**. Python orchestrates the
C++ tools, builds and comparisons; it generates no product code.

U's distinct source contributions move **36→39 compiled/admitted/running
(+3 each)**; private writers/consumers **32→35**. The other three bodies
repeat previous proofs. M2's latest published set is **55/21,462**
(`bb364a4f`); the preceding tick and these three bodies await its independent
join. Locking, allocation/ownership and owned-reference pilots remain zero.
Shared authority, scheduler lifetime/construction, interrupts, SMP, complete
subsystems, switching and all-eBPF boot/BusyBox remain unproven. No general
idiom coverage or arbitrary entry-context admission follows from this pilot.

Raw: `results/u-load-export-closures-20261007.tar.gz`, **63 byte-verified
files, 669,816 payload bytes**, SHA-256
`82c29eebe58d8e8fe0b15b733729d6e90dcbd99636377f444efb9cda6ccab32c`.
It contains all paired outputs, stock logs, actual loaded membership,
coverage, identities, fixture source/types and host diagnostics. Cited
source/final IR, object, source-BTF declarations, plugins and executables
remain under `.build/u-load-export-closures/`. Redundant inspection,
intermediate and native objects (193,119,782 bytes) and expanded raw files
were deleted after hash checks and full archive byte readback.
Object SHA-256:
`fd0a6d7a6e3626985e610730fec95722ec89fb21bd81fbca90c893ab0b5ad0cb`.
Final IR SHA-256:
`d0610b0d2669242af1e8dbdf36a79ba0d70a24036b67f7bff698a45f6be76215`.

## Reproduce

```sh
python3 experiments/u-imports/run-write-closures.py --pilot loadexports \
  --source-linker .build/u-global-write-closures/component-link \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --admission-image /workspaces/canonical/20261006-2d3e88d9f/image.bzImage \
  --build .build/u-load-export-closures \
  --results results/u-load-export-closures-20261007
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-load-export-closures/write-contract
python3 -m unittest discover -s experiments/m2-busybox-set -p 'test_*.py'
```
