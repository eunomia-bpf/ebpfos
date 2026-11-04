# Preserve original caller nullability before the native boundary

The selected WK144219 ownership group, **20 functions**, gains **one independently
verified body and one complete KVM load: `has_pid_permissions`**. No admissions
are lost. Nineteen ELFs and all20 field-authority tables stay byte-identical;
all20 original function bodies compare unchanged with LLVM's function diff.
The [CSV](data.csv) retains all40 verdicts, four invalid caller refusals, the
baseline representative refusal, two source facts and2,048 differential records.
WK acceptance remains pending; this is scoped feedback, not a new BusyBox total.

WK163005 was published during this step's commit. Its largest U group is now
**19 ownership failures**, all included in this20-function pair; the scoped gain
is within those19. [Current membership](wk-current.csv) records `free_fs_struct`
moving to V's earlier typed-caller stop, without admission. U owns51 failures
and loses no admitted body; WK assigns its sole admission loss (`cputime_adjust`)
to V. Both allocator stops remain as stated below. This readback adds no compiler
or KVM run and does not transfer the old-image gain to the new image. WK163005's
compiler predates this rule and still rejects `has_pid_permissions`.

Two generic compiler gaps caused the missing contract. The shared source proof
refused pointer members extracted from ordinary aggregate call returns, even
after an exact source NULL check. `proc_pid_readdir` carries such results through
a pointer PHI. Three other original callers already had source non-null evidence;
the aggregate rule now proves the fourth. Independently, native preparation
removed caller bodies before argument inference. A smaller call graph could no
longer reconstruct facts about those original callers.

The compiler now computes source nullability on the complete original image
before replacing native bodies. A separate compiler attribute retains the fact
through subsequent extraction/inference, without an LLVM optimization `nonnull`
promise. Late BTF emission checks every remaining BPF caller. The existing native
forwarding rule may use that retained address fact to describe a required typed
argument; every caller still supplies type, bounds, address space and modeled
lifetime. This inference path applies to pointer-bearing native records, which
cannot use the scalar-memory alternative. Plain scalar buffers retain their
existing memory interface. No NULL check, source instruction, field lifetime,
native prototype, KOperation, verifier rule or budget changes.

Re-running complete-source inference clears and recomputes the retained facts;
adding a NULL caller invalidates them. Later subset inference may clear its own
inference but cannot erase the already established source interface. Aggregate
extraction adds only source-origin eligibility: an unguarded result establishes
no non-null fact; integer-built/inserted, poison and intrinsic aggregate origins
remain refused. Existing qualification and source guard checks remain.

The original-image read-only analysis finds **1,224 argument candidates in12
rounds**. Among these20 roots, it retains the task argument of
`has_pid_permissions` and the output-address argument of `unshare_fd`. The latter
already had its memory requirement and does not change its ELF. This is source
analysis, not a whole-image compilation or admission batch. No canonical IR, BTF
or image was copied, and no field read receives a non-null promotion.
The group gains one generated trusted argument contract; these compiler results
are separate from the zero manually supplied type/field annotations.

The paired scope uses identical stock typed-input drivers in both arms (V's
existing task producer), actual retained callees and the matching WK144219 image.
Before, the caller already supplies current task, but the independently checked
body sees an untrusted task and rejects `ptrace_may_access`. After, the caller
satisfies the stronger typed contract and the original body admits at26 processed
instructions. The other19 roots remain rejected. The original four caller bodies
were inspected for nullability; their modeled lifetimes and complete closures
are not established by this scope. In particular, source RCU borrows do not gain
an ordinary trusted lifetime from this address fact.

For the selected comparison, `source_contracts.cpp` reads the original image and
replays only proved facts into matching physical pointer arguments in the20
retained pre-type units. Source parameter names, positions and debug identities
must match; the diagnostic recognizes the existing encoded BTF names. This is
selected pipeline replay, not a rerun of whole-image preparation. The production
pass retains facts directly before the boundary, without this replay adapter.

**309 host controls pass**:148 source argument, four boundary-retention,15 BTF
emitter,51 native-forwarding,36 field-authority and55 pointer-writer controls.
The new scalar-buffer controls prevent unnecessary trusted-object requirements.
Source instructions remain unchanged and effective pointer-field promotions stay
zero. Initial diagnostic attempts found arguments absent from retained nodes and
encoded subprogram names; their zero-mapping receipts remain, without admission
credit. A diagnostic build also needed its missing LLVM instruction header before
any negative object could be emitted.

The representative returns a nullable pointer inside an aggregate, checks it,
then calls a separately verified function with a conditional native consumer or
an original task-priority read. Its all-caller fact is retained before the small
producer is inlined. The baseline rejects its caller for fixed-memory authority
erasure; its body is not independently checked and never runs. The candidate
verifies `guarded_owner`, loads at43 processed instructions and matches **2,048
complete records** against a fresh, separately booted native Linux:1,024 NULL
returns,512 priority reads and512 native owner calls. Both NULL and scalar7
callers reject for the actual original and representative, load-only. This does
not execute the original procfs body or either allocator.

Raw compressed evidence: **`results/u-boundary-nullability-20261014/`**.
`scope-*` is one4-CPU/4096-MiB KVM, named level-2 logs, unchanged limits;
`controls-*` is a separate load-only guest; `fixture-after-*` and
`fixture-native-*` are separate4-CPU/1024-MiB execution guests. The matching image
is `c481874c98abc3bd365fe9127c825ab6fd5abfba7b9a40f6f1226c5addda618b`,
BTF `3685344d118b69e3f7d322fb32b11f8aac8c5f373292519fd1823f8bd56b3a7d`,
checker `215e4ffe8`; native image
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
`identity.json.gz`, `compiler-controls.tar.gz`, `derived-products.tar.gz` and
the exact recipe logs retain source/binary identities and selected inputs.
Both type compilers use the same earlier U source snapshot, differing only in
this rule. After restricting retained-fact forwarding for scalar buffers, the
final compiler regenerated all20 paired ELFs and the representative exactly as
measured; `measured-objects.json.gz` retains that comparison. No earlier source
compiler identity is substituted for the final compiler or actual checked ELFs.

Reproduce from the preceding study's20 retained prefixes, build the frozen
baseline/candidate type plugins, compile `source_contracts.cpp`, and run it on
the canonical IR with the selection JSON and this study's build directory. Run
`prepare.py` and `scope.py`. Build `fixture.cpp`, `inline_producer.cpp`,
`strip_entry.cpp` and `bad_calls.cpp` against LLVM18, then `fixture.py build`,
`fixture.py native`, `fixture.py after`, `controls.py`, `report.py`. Exact argv,
screening source and host-control inputs are archived. Native oracle/executors
are unchanged from the [guarded-object study](../../../../experiments/u-imports/guarded-object-inputs-20261014/analysis.md). Queued WK compiler
`583f59017` predates this rule; containing acceptance is still needed.

`pcpu_next_md_free_region` still stops on scalar memory access;
`pcpu_chunk_refresh_hint` still stops on the native pointee restriction.
**Manual annotations added0; production total1.**
