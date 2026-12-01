# Compiler refusals (ORGR, 2026-10-27)

The inventory uses the retained current WK compiler checkpoint, not the older
completed census. It has 20,965 original functions and 629 compiler helpers;
16,830 originals and 524 helpers compiled. The ranked, disjoint first compiler
failures are in `compiler-failures.csv`. The largest classes are typed CPU/context
storage (2,011 units) and unresolved indirect calls (1,870). P owns the
whole-function native boundary and option C; this workstream does not change them.

`sites-*.csv` records every explicit stop, declined lowering and refusal-status
candidate found by the shared source audit, including C++ headers and Python
libraries. Each row cites the source condition and counts matching observed
first stops. Declining a transformation does not necessarily stop compilation.
These lexical candidate rows are deliberately broader than process refusals;
shared diagnostic literals can match several rows, so their counts must not be
summed. `latent_blocks=not_measured` preserves failures masked by earlier stops.
The inventory is not a claim that all alternative compiler paths were executed.
The exact source snapshot is under the configured durable workstream input directory.

The three requested Python audits (`audit_call_abi`, `audit_externs`,
`audit_invalid_access`) read saved failures and write reports. They do not call
the compiler or loader and block zero functions. `preflight` and
`plan/global_preflight` compute reports of direct and transitive assembly
obligations; no current compiler path consumes them as an exclusion list.
Their transitive counts are not compilation refusals. ORGC's STOP file was
present before the Python source audit; its moves are retained.

The prototype, physical ABI and source-layout checks in `component_link/link.cpp`
are link-time checks themselves. Keep them: LLVM coalesces declarations while
joining units, so the original conflicting declarations are absent from the
later verifier's input. Calling convention, extension/storage attributes,
scalar-packet layout and logical source pointees cannot all be recovered from
the resulting BTF. The native importer checks a source ABI before replacing its
body/declaration with matching-image metadata; deleting that check could label
a mismatched physical call with a matching logical prototype. No later check
recovers the removed source interface. Export-ABI refusals similarly protect
source convention reconstruction. These are source-preservation obligations,
not attempts to predict a verifier verdict. Context/effects/layout comparisons
at publication remain link-time checks. Machine-lifting and other incomplete
lowerings retain the source operation; backend failures remain declared native
whole functions through P's path.

## Non-null call refusal

Removed `checkMemoryCallContracts`, including the literal NULL and missing-arg
compiler exits. LLVM's IR verifier checks malformed call arity. The kernel
verifier checks actual global-call pointer states and emitted BTF memory
contracts (`kernel/kernel/bpf/verifier.c`, `btf_check_func_arg_match`, including
its non-NULL memory check). No BTF tag, source instruction or run-time check is
added or removed by this deletion.

`nonnull-results.csv` is the incremental whole-image compiler comparison.
All 17,354 previously emitted units were read from retained workspace files and
run through paired production subprogram passes differing only in this
refusal deletion. Every serialized output is identical. All 4,240 first
compiler failures use other diagnostics and are reused. Net compile gain and
loss are both zero; frozen 3,707/1,997 lists retain 3,388/1,997 compilations,
and the historical 1,465 list retains all 1,465. This is pass replay plus
unchanged-result reuse, not a fresh complete pipeline compilation or binding
replay. No KVM load, execution, admission gain or headline change is claimed.

Raw evidence is `results/orgr-nonnull-20261027/`: paired build commands, eight
complete pass-pair CSVs and their logs, the initially interrupted serial replay,
and host controls. Production compiler inputs and tools remain in the durable
workstream input directory from config. Six NULL/nullable/offset controls retain
identical instructions and contracts; a literal NULL that previously aborts the
pass now emits a BPF object. The first codegen control accidentally included an
unrelated fixture's x86 `nop`; extracting the actual NULL caller and callee
repairs that diagnostic. The broad writable-byte test has an existing
`loop_outputs` extent assertion failure (8 versus 17) with both pre-deletion
and post-deletion plugins, including the current type plugin. Its raw failures
remain; the affected NULL expectation is updated, and the separate six-case
control covers the changed behavior.


## Scalar-only diagnostic refusal

Changed the optional `--scalar-diagnostic` mode from exiting on the first
non-scalar source signature to reporting every such signature and continuing
normal linking. The backend, verifier and ordinary link checks still decide
whether the emitted program can be used. No calling convention is changed.

`scalar-results.csv` records fresh paired production linker runs over all
20,965 original names and each complete frozen list. All default source-IR
outputs are byte-identical before and after; enabling the diagnostic on the
candidate emits the same bytes too. The old flag exits 2 for all four sets;
the candidate exits 0. The optional predicate excludes 17,518 whole-image
signatures, including 2,780/1,554 from the 3,707/1,997 lists and 1,052 historical
1,465 names. These are source signatures excluded by the optional mode,
not new BPF compilations or verifier admissions. The active census does not
enable this flag: its incremental compile gain/loss is 0/0 and all frozen
compilations remain. No failed backend function is counted as compiled.

Raw commands, memory checks, outputs' hashes and diagnostics are under
`results/orgr-scalar-20261027/`. Each job started with at least 6 GB available
and ran serially. Regenerable IR outputs are under `/var/tmp/ebpfos-orgr/scalar`.
The shared pytest control passes: a real pointer body and a scalar body keep
identical BTF, graph, IR and BPF object bytes with and without the flag. The
preflight report control also passes without a compiler or loader invocation.
The system Python lacks pytest; the recorded rerun uses ORGT's test environment.
No KVM run, binding replay, body execution or admission gain is claimed.


## Python audits and final disposition

The Python audit began only after ORGC STOP existed. All four named audit
commands now open through the compiler driver. `audit-invalid-access` initially
failed to import the retired `run` module before parsing arguments. Restore
only its original serial-case reader (from historical source `1b53b52cce`)
inside the reporting library. Its NULL-register and map-extent report controls
pass under pytest, including recovery when a case's BEGIN line is missing.
This repairs a report; it removes no compiler or loader safety check and gains
no compilation. Raw original import failure, help output and controls are in
`results/orgr-python-audits-20261027/`; `python-audits.csv` is the small extract.

`decisions.csv` records the disposition by class. The four active compiler
failure groups account for every current first stop: 2,011 + 1,870 + 245 + 114
= 4,240 units. These are emission or source-preservation failures, with P owning
the whole-function native path. The 470 ABI and 30 non-null numbers belong to
the earlier completed census, cited by
`experiments/wk-whole-kernel/source-census-final-20261027/failures.csv`;
they are not current-checkpoint counts or gains from these deletions. The
current source checkpoint does not measure every optional/publication path.
Their unavailable total/latent counts stay explicit rather than being called
zero. No entry binding or verifier verdict is inferred from source-IR equality.

`results.csv` summarizes the two refusal deletions and the report repair.
The current compile gain/loss is 0/0 after each deletion; both required frozen
name lists lose nothing. First-stop counts are observations, not a proof that
no later refusal exists. Both compiler changes are separate ORGR commits.
