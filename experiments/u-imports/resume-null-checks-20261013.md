# Preserve NULL checks when a loop resumes

The returning-loop compiler now preserves a dominating pointer-argument NULL
check when dispatch resumes directly at a loop header. The exact before
compiler rejects the guarded fixture's store through `mem_or_null`; the
repaired compiler admits all six generated global bodies. **2,049/2,049**
completed results, output words and source effects match the same source on
separate native Linux. Original Linux admission and BusyBox closure gains
remain **0**; WK's next containing measurement is pending.

[83-row extract](resume-null-checks-20261013.csv),
[orchestration](resume-null-checks-20261013.py),
[extractor](resume-null-checks-extract-20261013.py).
Compressed raw: `results/u-resume-null-checks-20261013/`, including actual
before/after objects, selected Linux inputs, compiler executables, serial
output, verifier logs, native results and artifact hashes. Images were hashed
in place. No whole canonical IR, BTF or image was copied.

## Compiler change and safety

A saved-loop phase enters the original header without running its preheader.
That loses a preheader's pointer check in the verifier's independent analysis.
`returning_loop_steps.h` captures the input body's dominating branch facts
before mutation, using the shared source-condition analysis. On active
resumption it rechecks only those original, immutable pointer arguments.
Initial entry retains the existing effects and NULL exit; completed entry
retains idempotence, including completed calls with NULL arguments. Invalid
active NULL resumption returns private status 2 without writing source state,
result or progress. Child polling uses an explicit header-to-phase table,
so a restored check cannot obscure the saved-call phase.

For a valid invocation the dispatcher preserves its original arguments;
every captured source branch fact therefore still holds at that header.
The repeated check does not change a valid source execution. It supplies no
fact about a reloaded field, stored pointer, publication phase or lifetime.
An unchecked loop gains no check or nonnull contract: its before/after object
is byte-identical and both reject. LLVM optimization attributes do not seed
the rule. The full invocation/context and typed-record obligations remain in
the [central rule](../../docs/idioms/constant-loop-counts.md).

## Executed checks

The same fixture source, entry and image are used for the causal compiler
pair. Clang/LLVM 18 generates the objects; libbpf uses the C API. Actual KVM
uses four CPUs and 1 GiB. The unchanged Linux L1 image SHA256 is
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
separate native Linux is
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The instruction budget remains 1,000,000.

| Actual KVM input | Verdict | Processed instructions | States |
| --- | --- | ---: | ---: |
| Guarded fixture, before | Reject: `mem_or_null` store at 175 | 301 | 29 |
| Guarded fixture, after | Load; six independently checked globals | 668 | 68 |
| Unchecked fixture, before | Reject: `mem_or_null` store at 126 | 135 | 14 |
| Unchecked fixture, after | Same rejection; identical object | 135 | 14 |

The successful fixture includes one guarded loop, its guarded caller, and a
loop with two independently checked pointer arguments. Inputs cover NULL
source exits, both pointers NULL, aliased pointers, zero trips and up to 128
trips. Execution reports 3,765 pending returns and 7,991 entries. The 128
invalid active NULL resumes leave the entire private image unchanged;
restoring the original pointer completes with native output. All 2,048
ordinary completions also pass a repeated completed-entry check. Host
diagnostics pass 3,000 completions, plus existing 800 returning-call and
1,200 returning-loop controls; these are separate from KVM evidence.

The two priority BusyBox loop implementations and their real callers also
pass a fresh scoped KVM load with the repaired compiler. Four objects are
byte-identical to the preceding verified step. The bitmap caller's two
objects add its existing lowered argument check on resumption; its record
and source interface are unchanged. No substitute callee was introduced.

| Generated Linux implementation | BPF slots | Processed | States |
| --- | ---: | ---: | ---: |
| `_find_next_bit.step` | 143 | 177 | 15 |
| `find_next_clump8.step` | 216 | 275 | 23 |
| `find_next_clump8.group` | 343 | 402 | 39 |
| `pcpu_next_md_free_region.step` | 178 | 206 | 12 |
| `pcpu_chunk_refresh_hint.step` | 450 | 1,020 | 85 |
| `pcpu_chunk_refresh_hint.group` | 545 | 1,115 | 95 |

Each named implementation and its retained real helpers are independently
checked. These are generated finite implementations, not admission or
execution claims for the ordinary original entries.

## Two scoped Linux counterexamples

WK's completed `163930Z` rows list `count_strings_kernel` at the 8,193-jump
limit and `bpf_prog_array_length` as an infinite loop at 23. Only these two
units and their two original code-address dependencies were read from WK's
already prepared `212637Z` input. Real bodies were joined before lowering;
no substitute implementation was supplied. Both before and after produce
finite steps and groups, but neither admits in this check:

| Generated implementation | Before | After | Remaining cause |
| --- | --- | --- | --- |
| `count_strings_kernel.step` | Reject, 34 processed | Reject, 35 processed | Saved current-task pointer reloads as scalar |
| `count_strings_kernel.group` | Reject, 113 processed | Reject, 114 processed | Same typed-record obligation |
| `bpf_prog_array_length.step/group` | Open fails, -2 | Open fails, -2 | Referenced `dummy_bpf_prog` data has no native BTF binding |

The count loop restores its source argument check. The array loop restores
the lowered ABI's existing scalar-tail argument check; this proves neither
the Linux array argument nor its carried cursor nonnull. The array's open
failure is unmeasured admission, and the count loop's scalar rejection
requires a typed saved-pointer destination. These are remaining compiler
and binding work, not accepted loop replacements. No original Linux function
in this pair was executed. Compiled completion with the original context and
caller integration are still required before WK can credit original entries.

Manual annotations **+0, total 1**; new inferred parameter contracts **0**;
new KOperations **0**; kernel changes **0**. Restored checks are four existing
argument/header facts in the fixture, one existing fact in each additional
Linux implementation, and the bitmap caller's existing lowered argument
fact. All-writer field tables and zone/ring proofs are unchanged.
