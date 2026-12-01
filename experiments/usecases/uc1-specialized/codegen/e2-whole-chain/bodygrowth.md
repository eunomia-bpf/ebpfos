# What makes the compiled bodies longer

## Question

The read path costs 18.8 ns more per operation than Native and the fork path
27.2 us more, and the earlier report attributed the read gap to body growth
(`vfs_read` 116 to 181 instructions) rather than to the entry. This asks what
that growth is, in the two categories a copied body can differ by: how it
reaches a global's value, and what it keeps on the stack.

## Two mechanisms, measured

`dataloads.py` counts the three ways a body can get a global's value:
materialized immediate, RIP-relative operand, or address in a register then a
load. `stackuse.py` counts frame-pointer presence, frame size, and stores to
and loads from frame slots.

| Read chain | Native | Compiled |
|---|---:|---:|
| Instructions | 637 | 951 |
| Immediate constants | 1 | 8 |
| RIP-relative operands | 3 | 0 |
| Address-then-load | 0 | 4 |
| Frame stores | 26 | 102 |
| Frame loads | 35 | 70 |
| Frame bytes, summed | 448 | 720 |
| Functions using a frame pointer | 3 of 7 | 7 of 7 |

| Fork chain | Native | Compiled |
|---|---:|---:|
| Instructions | 2,183 | 2,854 |
| Immediate constants | 6 | 42 |
| RIP-relative operands | 53 | 0 |
| Address-then-load | 2 | 49 |
| Frame stores | 20 | 105 |
| Frame loads | 76 | 131 |
| Frame bytes, summed | 424 | 936 |
| Functions using a frame pointer | 8 of 14 | 14 of 14 |

**The stack is the read path's growth, but not because of the frame pointer.**
[chain-members.md](chain-members.md) corrects the membership used here: the
chain is seven functions, `filemap_read` is not one of them, and the chain's
own extra stores are 26, of which `vfs_read` carries 14. `filemap_read` alone grows 214 to 317
instructions, and its frame stores go from 13 to 58 while its frame grows from
328 to 400 bytes: 45 extra stores and 9 extra loads for one function, with no
change in how it reaches globals. `__x64_sys_pread64` grows 6 to 47 and
`rw_verify_area` 28 to 62 with no frame traffic at all, so those two are the
historical stock-JIT probe-load range tests; the other recorded bodies also
carry frame traffic. These tests are not object-selection or replacement checks.

**The address form is fork's.** The fork figures cover the fourteen functions
named here, which `copy_process` does call but alongside about sixty others;
[fork-list.md](fork-list.md) checks the list and states that scope. The fork chain's 53 RIP-relative operands
become zero, and 49 address-then-load sites appear where Native had 2. Those
copies materialized the address first; a final-image ELF relocation can
instead retain a relative operand, as the later address-model controls show.
A Native body that folds a constant into an immediate
(6 sites) instead loads it through a materialized address (42).

Two concrete instances, both from `vfs_read`:

```
native:  movabsq $0x123456789abcdef, %rdx     ; the folded POISON_POINTER_DELTA
compiled: movabsq $-0x7d907ac8, %rsi          ; address of the same global
          movq (%rsi), %rsi                    ; then the value
```

and from `filemap_read`'s prologue, where Native keeps values in callee-saved
registers and the compiled body spills each one to a fixed slot
(`movq %rbx, -0x178(%rbp)` and four more).

## What this does and does not explain

It explains the direction and roughly the size of the read gap: 101 extra
frame stores across the chain's thirty-eight bodies that keep a symbol, led by
`iov_iter_zero` and `vfs_read` ([chain-spills.md](chain-spills.md)). It does not decompose fork's 27.2 us into the
address form's share and everything else; doing that cleanly needs a build
with the spills or the absolute addresses removed, which is an emission change
and a separate decision.

These static counts do not measure the gain from changing an emitter.
Symbolic AOT relocation can preserve relative addressing, while allocation
and native-frame changes must preserve call, recovery and unwind contracts.
The frame-pointer experiments in `frames.md` do not establish frame-pointer
removal as the source of the gap.

## Consequence for the target

The 5% the transform saves and the roughly 10% the image costs are separate
quantities. The old 2.7 ns entry comparison does not isolate probe-test cost
or partition the remaining 18.8 ns read gap. `filemap_read` is outside the
seven-function chain identified above; the broader 38-body source-origin
record has its own scope. Generic spill and symbolic-address improvements
need own-input emission comparisons and matched execution measurements
before their effect on the Native threshold can be stated.

## Limits

- Static counts only, from the two images the boots ran; no per-site timing.
- The classifiers are text rules over `llvm-objdump` output. "Address then
  load" needs the filled register to be dereferenced within two instructions,
  so a longer chain counts as an immediate; that biases the address count low.
- Frame bytes are summed across functions, not per call depth, so they are a
  body-size proxy rather than a stack-depth figure.

## Evidence

`dataloads.json`, `stackuse.json` and `bodies.json` in this directory, all
produced by the scripts beside them from `TREE/inputs/{native,aot}.vmlinux`.


## Generic address-load folding opportunity, 2026-11-14

PERF scanned the retained BPF unit objects with the existing `addressing.py`
(`--objects TREE/units`), through the shared tree queue, job 806 at compiler
input scanner commit 44257df308. This is a static input census, independent of
the currently unmatched Native/AOT images:

| Property | Observed sites |
| --- | ---: |
| Retained BPF objects scanned | 31,886 |
| Adjacent LD_IMM64 followed by a load that overwrites the address register | 11,743 |
| Load is also a direct branch target | 99 |
| Remaining symbolic candidates | 11,644 |
| Remaining literal-address candidates | 0 |

The candidates occur in 6,252 function records, including the direct-branch
exclusions. The rule examines every retained object with the same instruction
pattern; it uses no function selection list. The queued scan took ten seconds.
Raw: `TREE/raw/attribution/20261114-address-baseline/address-candidates/address-folding.json`.

The existing account above describes the emitted code, not a restriction of
x86 relocation: a symbol-relative load can use its own RIP-relative relocation
at the final link. The proposed JIT fold consumes the adjacent pair and emits
one memory instruction instead of address formation followed by that same
load. It must retain operand width, sign extension, symbol/addend identity,
branch entry and exception continuation semantics. Weak PIC references need
their GOT semantics. The 11,644 symbolic sites are an opportunity bound;
indirect entries, existing probe handling, final addressing range and relocation
forms can reduce the implemented set. Placeholder zero in a BPF relocation
is never treated as a resolved constant address.

This scan changes no compiled body, verifier rule, runtime check or image.
It establishes neither semantic equivalence nor a speedup. JIT implementation
is coordinated with VERIFIED; own-definition body comparison, fixed controls,
a rebuilt booting image and ten pinned alternating workload pairs remain the
acceptance path. The paired workload figures in the PERF replay report remain
historical until that path runs.

### Relocation and load shapes, 2026-11-14 09:38 UTC

Queue834 ran the extended generic scanner on34,644 retained unit objects,
with7,058 function records containing adjacent address/load pairs. It finds
13,432 pairs,108 direct-branch-target exclusions and13,324 remaining symbolic
candidates. This input cohort differs from job806's31,886 objects; the change
in candidate count is not an optimization delta.

| Eligible symbolic input shape | Sites |
| --- | ---: |
| Unsigned8-bit load | 1163 |
| Unsigned16-bit load | 62 |
| Unsigned32-bit load | 6022 |
| Unsigned64-bit load | 5994 |
| Signed32-bit load | 83 |
| Nonzero load displacement | 4748 |
| Explicit R_BPF_64_64 relocation | 13324 |
| Undefined target in the individual BPF object | 13324 |
| Weak symbol binding | 1 |
| Nondefault ELF symbol visibility | 0 |
| Pseudo symbolic address without relocation | 0 |

The five width/sign classes partition all13,324 candidates exactly. The
32/64-bit unsigned forms account for12,016 sites. Every address has an explicit
relocation, so the shared AOT symbol/addend resolver is the relevant integration
point, not a literal-address encoding shortcut. Undefined in one BPF object
means that the unit does not define its kernel target; it does not establish
that the Native image cannot resolve it. The one weak binding still needs
its existing GOT/PIC behavior. The4748 nonzero displacements must be combined
with the symbol's existing addend before the final PC-relative relocation.

These are input opportunities only. Indirect/recovery entries, the actual
post-load instruction modes, source PIC handling and final relocation range
remain obligations. This scan emits no code and measures no speed ratio.
Raw: `TREE/raw/attribution/20261114-address-shapes/address-candidates/address-folding.json`;
receipt `/workspaces/store/queue/job-834/trials/1794648226723642294/receipt.json`.
The receipt's elapsed interval includes waiting for the previous tree writer.

The maintainer's subsequent image/label separation also changes what should be
optimized next: CORE's image will export each definition through the trusted
load, independently of verification labels. The old397 verifier-created probe
loads may therefore disappear without another JIT change. That is a prediction
to check on the next actual image, not a measured count. PERF keeps the native
probe-range-prelude proposal at analysis stage and will first inspect CORE's
booting image and measure the existing register-allocation change.

### Incoming entries and the current implementation boundary, 2026-11-15

The static scanner now includes JCOND targets, which also encode ordinary-call,
store and KOperation exception continuations. It distinguishes computed JA-X
from a direct jump and reports symbolic candidates in functions containing
computed jumps or NativeSequence calls as overlapping uncertainty classes.
It does not decode NativeSequence payloads again and does not prove that an
unmarked candidate can be fused. Job 1080 queues this inspection after CORE's
ordinary isolation producer; its new counts are pending and are not a speedup.

The existing kernel interfaces identify how a future emitter can reuse the
actual JIT's control-flow information. Ordinary JMP/JMP32 cases already resolve
their target instruction indexes; `bpf_jit_get_call_exception` supplies call,
store and KOperation recovery indexes. Parsed NativeSequence records expose
their goto deltas at `sequence.insn + 1 + delta`. Recording those existing
decoded destinations during the first sizing pass could avoid introducing
another payload parser. A computed-jump class with unresolved destinations
would keep its existing emission; no function is rejected or moved to Native
for an optimizer's lack of information.

That implementation still needs entry/call/address-taken coverage, stable
second-instruction coordinates and LD_IMM64 continuation markers across all
JIT passes. `bpf_insn_is_indirect_target` returns false with a null verifier
environment, so it supplies no absence fact during AOT export. The optimizer
must not use a verifier verdict to rewrite emitted code. Symbol/type/addend,
load width, sign, weak/GOT behavior and original recovery remain separate
obligations of the existing shared encoders and ELF linker. This is an
implementation route for the previously recorded optimization, not an emitted
fold or a new measured gain.

### AOT emitter implementation, 2026-11-15

The x86 JIT now records ordinary and JMP32 branch destinations and exception
continuations during its first sizing pass, and reuses the already parsed
NativeSequence goto records. Later passes can combine a symbolic LD_IMM64
and an immediately following ordinary scalar load that overwrites the same
register. A destination at the load keeps both instructions. Computed jumps
keep the existing emission throughout that function. This is optimizer state,
independent of verifier results, with no new admission rule or invocation work.

The shared symbol resolver and ELF linker still own symbol identity and final
displacements. PIC and kernel-model ordinary symbols can use one RIP-relative
load with the original symbol addend plus load offset; unsigned 8/16/32/64-bit
and signed 8/16/32-bit loads retain their extension. Weak/GOT references,
explicit assembly operands, literal addresses and probe loads keep their
existing encoders. The original BPF instruction coordinates remain in the
map, including the invalid LD_IMM64 continuation marker. Allocation failure
for the optimization's entry bitmap retains ordinary encoding.

The existing address-model control now has an optional load mode. It exports
all seven scalar load widths for PIC and kernel models through the actual
guest JIT, retains the resulting disassembly, links those bytes to a symbol
provider, and executes them in KVM across varying byte patterns. Its results
are pending the queued rebuilt Native base. Neither static opportunity totals
nor the implementation establish execution correctness or a workload gain.

## Current isolation body diagnostic, November 16

Question: what instruction and frame-traffic gap remains after the installed
image's symbolic address/load changes? This is a static body diagnostic on
the same isolation ELF pair as the completed application cohort 1130.

Setup: stackuse.py at 292b3da99e now disassembles independent bodies in a thread
pool bounded by its host affinity. It ran on CPUs 4–23 and completed by 09:34:35
UTC, without a build or guest. Native ELF is 153,380,904 bytes, mtime seconds
1794811809; compiled ELF is 177,495,968 bytes, mtime 1794817702. Producer 1125
uses kernel 8630c440b1. The read selection comes from the retained specialization
package's source_origins record at inputs/usecases/specialization/specialized/
package/entries.json (4,716,137 bytes, mtime seconds 1794510715). It is an older
source-origin selection applied to current bodies, not a newly captured dynamic
read call graph. Thirty-three names have separate symbols in both current
images. The legacy fourteen-function fork selection is still a bounded subset,
as fork-list.md explains.

| Scope | Native instructions | Compiled instructions | Native frame stores / loads | Compiled frame stores / loads | Native / compiled summed frame bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Retained read-origin selection | 1808 | 2857 | 35 / 47 | 116 / 128 | 304 / 896 |
| Legacy fork subset | 2287 | 3591 | 22 / 74 | 109 / 206 | 448 / 984 |
| vfs_read within the read selection | 158 | 235 | 7 / 1 | 19 / 9 | 88 / 144 |
| shmem_get_folio_gfp within the read selection | 366 | 547 | 8 / 21 | 18 / 53 | 56 / 128 |
| shmem_file_read_iter within the read selection | 151 | 199 | 5 / 8 | 13 / 17 | 32 / 96 |
| copy_process within the fork subset | 893 | 1158 | 13 / 45 | 52 / 142 | 88 / 176 |

[Reported metrics](path-body-totals-20261116.csv) retain the image side explicitly.
The full per-definition JSON remains at
TREE/raw/attribution/20261116-symbol-load-optimization/path-bodies/stackuse.json.

Conclusion: address/load encoding repairs leave substantial static frame
traffic: 81 additional stores and 81 additional loads over this retained read
selection, and 87 stores / 132 loads over the legacy fork subset. These are
frame operands, including locals and ABI saves; they are not a count of
allocator spills or their execution frequency. The frame-byte sum is not
maximum stack depth. The reported instruction counts use ELF function sizes,
include padding and unselected alternatives, and retain the existing textual
classifier's limits. None of the observed differences is a per-site latency
measurement or a whole-image coverage number.

The historical vfs_read 116→181 report belongs to its earlier image pair;
current 158→235 must not be subtracted from it as an optimization delta.
Current application ratios are in the performance analysis; pinned process
and syscall pairs 1132 remain separate. This CPU 4–23 host diagnostic overlaps
1132's fork collection, so that collection also lacks an exclusive-host claim.
No optional register-allocation or JIT change was applied on these observations.

### Remaining address shapes and allocation-object attribution

After the current body diagnostic, 52e0c75b52/485e5df38f extend the existing
all-object address scanner without changing emission. Job 1137 completes in
14.2 seconds; 1138 completes in 12.4 seconds. Both inspect the same 36,136
retained objects. [Selected input metrics](address-shapes-20261116.csv) are
static opportunity data, with full per-function JSON retained in raw.

There are 70 distinct-register r0 loads immediately followed by EXIT; five
loads are direct branch targets, leaving 65 symbolic candidates, three in
functions with NativeSequence calls. None intersects the retained read-origin
selection. This small return-only relaxation therefore supplies no observed
read-path target and was not added to the emitter.

The broader distinct-register class has 8,935 adjacent address/load pairs:
300 are direct branch targets and 8,635 have symbolic addresses after that
exclusion. Of those, 3,275 occur in functions containing NativeSequence calls;
these are overlapping uncertainty observations. The address may still be live,
so 8,635 is not a foldable-site count. Only eight intersect the retained
read-origin names, all within iov_iter_zero and all carrying NativeSequence
uncertainty. No liveness fact is inferred from verifier acceptance or a final
zero relocation placeholder. The implemented same-register class remains
13,909 pairs, 108 direct-branch exclusions and 13,801 symbolic candidates;
these are input opportunities rather than measured emitted folds.

Raw roots:
TREE/raw/attribution/20261116-terminal-address-opportunities/address-candidates
and TREE/raw/attribution/20261116-distinct-address-opportunities/address-candidates.
The later input population differs from November 14's scan; count differences
are not an optimization delta.

Separately, stackuse.py now compares frame-object IDs before greedy allocation
and after virtual-register rewriting. Job 1139 completes all 231 compilations
in 2.45 seconds, actual source 0ca062ab06, with no guest or image build.
Across its 33 source-ABI definitions, 29 stores and 74 loads address newly
introduced frame objects, while 34 stores and two loads address original
objects. Source-ABI vfs_read has only one store / four loads to its single
introduced object; most of its frame stores are original local-object traffic.
The performance analysis retains all rows and the five contributing definitions.

This separates an observed allocator boundary from the earlier x86 textual
frame counts; it does not subtract the two measures or equate every new object
with a particular dynamic spill cost. Ordinary locals, ABI saves, stack depth,
execution frequency and the current Native gap remain distinct quantities.
Deferred spilling/local reassignment still do not improve these totals, and
the prior wider-eviction setting saves one static store only. The current
Native threshold remains unmet by a demonstrated specialization. No production
allocator setting or new JIT fold is applied on these diagnostics.
