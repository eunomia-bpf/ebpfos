# Original fill closure and callback dependency join — 2026-10-07

**87/21,462 configured-image source functions have a recorded closure admission
in checked private caller contexts (0.4054%).** The new source root is
`memset_orig`; callback graph corrections add no admission. Forty-eight
selections contain77,888 separate native/BPF paired cases with zero
differences. Complete subsystem admission, concurrent migration-and-back and
two-view KVM tests remain **0/0/0**.

## Original assembly fill

Producer commits0e7eaec0 and2f2fca54 record the original matching configured
assembly, not a replacement function. The saved source census attributes the
172-byte,48-instruction `memset_orig` to
`kernel/arch/x86/lib/memset_64.S`; matching object bytes and the complete
original instruction body are retained. The function has no external native
implementation in the measured closure. Its pointer signature comes from
the private C caller, not an established arbitrary kernel entry context.

The replay freezes committed C++ LLVM MC, pointer-state and optimization
passes, plus the committed C driver. A Clang virtual-file overlay supplies
that driver at its original path without overwriting another lane's edits.
Lifted and final bitcode are byte-identical. Initial object replay differed
because LLVM BTF line emission reads the source file again, observing the
edited shared driver. Running the same standard `llc-18` executable with the
frozen source in an isolated file tree reproduces the **entire original ELF
object byte-for-byte**, including BTF. This changes only the files visible
to the compiler; no compiler/verifier semantics or bytecode is altered.
The initial discrepancy and the unsuccessful cross-filesystem hard-link
setup are recorded. The shared checkout is untouched by the replay.

| Artifact | SHA-256 |
| --- | --- |
| Lifted bitcode | `5fdc358932f014dd868a5db2ac7729bea4258d8f0e40818964ffba9e44d86858` |
| Final bitcode | `5fd05b88428814cf08d7d6957c86b4ebecb47823f854b909bb183e00c91ae0a2` |
| Exact BPF object | `c8b2170930be226100f4187f74008f11112e936dad6d0c35892eeebfdbf88b3a` |

A fresh KVM run on the saved canonical image uses four vCPUs. The stock
verifier records `write_closure_driver` and `memset_orig` in the same admitted
program:4,184 analyzed instructions, unchanged1,000,000 instruction limit,
maximum states per instruction4, total/peak states118/51.

Separate recorded native and BPF guests each complete1,024 cases. Native
Linux identifies as7.1.8 #10; BPF execution identifies as
7.1.8-00269-gb809cfaaf37b-dirty #63. The latter execution image's hash was not
recorded, so it is not claimed identical to the canonical image; the fresh
canonical admission uses the exact reproduced object. The native oracle
calls the original assembly. Lifted-native execution is diagnostic only.

[review-fill.py](review-fill.py) decodes the actual compressed guest streams
and compares them with their saved decoded output. Independently derived
states check the entire128-byte destination and128-byte source, the returned
pointer's equality flag, and the second result word:262,144 buffer bytes and
34,816 reported values per guest. Fill lengths are0..96 and destinations
start at eight offsets8..15. Both input banks repeat the same512 seeds; they
are not1,024 distinct input states. Unmodified bytes and source storage must
stay intact. Controls reject a missing bank and an incorrect source byte
even if both guest streams would agree on that error.

The raw pre-scaled-guard object is retried on the same four-vCPU canonical
image. It still rejects with `invalid access to map value, value_size=256
off=262 size=1`:2,982 instructions, states4/49/42. The source's masked
nonzero count is shifted; the verifier loses the relation and follows an
impossible zero quotient through a wrapping countdown. The generic
[scaled nonzero guard](../../docs/idioms/scaled-nonzero-guards.md) rule shares
the source-equivalent quotient with its existing guard where KnownBits proves
the discarded bits zero. It introduces no new predicate or verifier budget.
This is the24th historical rejected fixture selection, not a whole-function
rejection or a claim that every fill length is now verified.

The read-only C++ census of the unmodified lifted body retains
`loop_no_static_bound` and `tagged_pointer_candidate`. Caller bounds,
address-bit use and the source return value are checked in this program;
no blanket loop, pointer, object-ownership or field-authority coverage is
inferred. There is no concurrency, migration, fault/MMIO or arbitrary-length
claim.

## Callback dependencies, with the current admission ledger

SC's committed source argument/return effect graph (839e5c68/c9f9c7b2)
lowers21 closed indirect flows and encodes14 private callback parameters.
Its generated dispatch retains every permitted target as a dependency;
unattributed writes, copies and registrations keep field target sets open.
The join retains374 typed binding nodes and21 generated dispatch helpers.
Neither category adds original kernel functions to the21,462 denominator.

The before/after comparison uses the **same86-root ledger and nine assembly
bodies**, isolating the callback change before adding the new fill result.
All original source idiom records and saved image names are identical.

| Root | Previous barrier | Current barrier |
| --- | --- | --- |
| `perf_event_bpf_event` | Unresolved indirect closure | Unavailable callee body |
| `perf_event_comm` | Unresolved indirect closure | Unavailable callee body |
| `perf_event_ksymbol` | Unresolved indirect closure | Unavailable callee body |
| `perf_event_task` | Unresolved indirect closure | Unavailable callee body |
| `perf_event_text_poke` | Unresolved indirect closure | Unavailable callee body |
| `perf_iterate_sb` | Unresolved indirect closure | Unavailable callee body |
| `perf_unwind_deferred_callback` | Unresolved indirect closure | Unavailable callee body |
| `vc_t416_color` | Unresolved indirect closure | Closed graph, unverified |

No root gains or loses an admission from that graph update. SC's13-body,
5,120-pair artificial ops/callback test is outside the configured source
denominator and is not added to the headline. Runtime target-set publication,
callback retirement and per-view bindings remain switching obligations.

After the independent fill qualification, the disjoint image barriers are:
487 without source bodies;13,716 reaching unavailable bodies;1,316 reaching
unresolved indirect calls;5,856 closed but unverified;87 admitted in recorded
contexts. Ten original assembly definitions supplement20,965 original LLVM
definitions. Of5,943 closed graphs,2,676 have no detected idiom (not inferred
admitted). Conditional field-write gain518 and subsequent global-write,
unknown-loop and per-CPU gain1,178 are unchanged. Traced roots:172 closed,
840 open. Legacy first-failure association remains339/367 (92.4%), with28
mismatches and438 unclassified failures; those are not current load verdicts.

## Evidence and remaining work

Raw:`results/m2-fill-source-effects-round-20261007.tar.gz`. It contains the
frozen C++/C sources, original selected assembly object, recorded guests,
exact artifact comparisons, successful and rejected canonical load logs,
selected lifted/final IR, read-only census, separate callback transition
comparison, complete closure and candidate tables, and32 passing report
tests. Whole kernel IR/images stay in the canonical directory. None of the82
removed Python generators has reappeared or was called.

The candidate recommendation still requires resolving a **complete** pipe
closure and compiling its entry/object-binding, quiescence, migration,
publication, rollback and independent handover runtime. Original partition
and view inventories keep their stated original-IR scope. These new assembly
accesses and callback bindings require complete user/holder and object-domain
analysis before switching. The34 conditional model queries and23
missing-premise controls establish no new source premise or concurrent
execution result in this round.
