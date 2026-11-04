# Private scalar storage in source-bounded loops

The complete four-function BusyBox jump-limit group gains **one original
body and one complete KVM load**, `mprotect_folio_pte_batch`; there are no
losses. It processes 502 instructions with all five loaded global functions
accepted. `copy_from_kernel_nofault`, `count_mounts` and `xattr_resolve_name`
still reject the sequence of 8,193 jumps. These are scoped load results,
not execution of the original page-table mutator or containing WK acceptance.
[Every paired verdict](verdicts.csv).

WK's newer completed open-boundary run has the same four roots, no U
admission loss, 40 U failures and 93/1,012 admitted own bodies. This pair
uses the retained WK163005 lowering inputs, real compiled callees and its
matching P image, rather than mixing verdicts from the newer image. The
117 map-value argument failures are the next assigned storage group; V
retains pointer-provenance failures. The allocator scan still stops at a
scalar access at instruction 76; refresh still stops at the native
`pcpu_chunk` pointee restriction at instruction 35, both assigned to V.

## Compiler rule and proof

An alloca holding one integer of at most 64 bits can remain on the step's
physical stack when every exact-width, non-atomic access is in one basic
block and every load follows initialization there. Its address cannot be
observed, indexed or passed elsewhere. No value survives a back-edge cut.
The compiler retains every original volatile load and store; it neither
removes them nor uses their values to justify progress. This extends the
existing rule for local argument arrays to private scalar temporaries.

Before outlining hides direct source uses, the compiler also preserves its
existing checked, read-only argument description. The implementation is
shared with the type pass rather than copied. It excludes writes, pointer
loads, escapes and qualified address spaces. The generated untrusted
description grants no non-null, write, bounds or lifetime fact and keeps
the logical source signature for linking.

A closed numeric observation of an incoming address—such as its page-frame
number, truncated count or comparison—uses the existing scalar argument
record, just as an address used as an index already does. Every dereference
continues through its existing checked reader. This prevents register
`ptrtoint` from carrying a pointer capability into saved integer state.
Reconstructed writes, atomic accesses and unknown escapes remain excluded.

For the original page-table function, ScalarEvolution proves an
unpredicated maximum of 4,294,967,295 backedges. The existing two-level
synchronous helper completes at most 4,294,967,296 source traversals, stops
at the source return and saves 96 bytes of progress. Its independently
checked step retains the original memory operations and callees. There is
no compiler work cap, shortened source result, added source NULL check,
new native operation, kernel change or increased verifier limit.

## Measurement and controls

Raw results are retained and compressed under
`results/u-verifier-jumps-20261014/`. `scope-<id>-<arm>` contains each final
load receipt, verifier log and loader diagnostic. The final compiler source
and derived four-root artifacts are archived there; canonical IR, BTF and
images were read in place. [Tool/image identities](identities.csv) include
the exact before/after loop, argument and type passes. Their baseline source
is `f593bef54`; the other WK lowering tools and recipes stay fixed. All
four authority tables are identical between arms; the other three ELFs are
also identical. The measurement uses real four-CPU KVM, 4,096 MiB, the
unchanged L1 checker and its original budgets. Log level 4 changes diagnostic
volume only. All eight loads return complete, untruncated receipts within
their 30-second limits. No whole-image batch was run.

The representative preserves a private volatile scalar in the existing
bounded poll. The baseline rejects the jump sequence; the candidate loads
and executes. **560 complete records agree with original C executed in a
separate native Linux KVM guest**, including source timeout boundaries,
NULL inputs, large chunk counts and guard bytes. The executor checks every
record before printing it. [All comparisons](differential.csv). Final rebuilt
fixture objects and both executors are byte-identical to those actually
executed; no changed executable is credited with an earlier receipt. This
control does not execute the original page-table function or prove general
memory safety. [Control counts](controls.csv).

Twenty scalar-storage, 15 retained-interface, 12 numeric-observation and
15 existing packet controls pass. The numeric count counterexample fails
the baseline proof. The existing callback suite also passes, including its
complete host effect comparisons and refusal cases; host checks are
diagnostics. The factored type pass produces identical complete typed IR
on the compatibility fixture. Two broader legacy tests retain identical
baseline/candidate failures: the old three-parameter expectation now observes
six, and the old `indexed_forward` expectation meets the already-emitted
16-byte memory contract. Their failures are retained, not counted as passes.

## Counterexamples retained

Intermediate logs retain the original missing read description, narrow
pointer spill and continuing jump-limit failures. Attempted narrow-state
conversion/full-word storage did not solve the latter and is absent from
the final rule. Its BPF-only intrinsic also failed host-target selection;
that failed diagnostic is retained without execution credit. One initial
verbose guest timed out and supplies no verdict.

The diagnostic loader initially linked the stock archive, which silently
dropped the extra field authority despite the binder constructing its row.
The final loader links the matching image's L1 libbpf archive, just as WK
does, and retains the original source writer row. Earlier field-authority
stops in `first-`, `second-`, `third-`, `word-` and `aligned-` data are not
substituted for the final nofault result. `packets-` preserves the completed
preceding pair before the final complete type-pass comparison.

Manual annotations added: **0**, cumulative **1**. The remaining jump roots,
117 storage-argument group and containing WK run remain open.
