# Scheduler compiled providers and native entry contracts

Both targeted KVM arms link and restore **278 functions, including236/827
scheduler originals**. The sole new binding is `set_cpus_allowed_fair`:
core91/331, fair26/87, rt5/42, deadline17/76. [All23 files](files.csv) and
[all827 originals](functions.csv) retain the remaining counts. No file is
complete. The807 compiled count is the preceding WK own-body result, reused
rather than remeasured here.

The generic preparation change separates a callable compiled body from an
eligible native entry. `ondemand_prepare.py --body-only` preserves the source
call ABI, runs ordinary storage, C export, code generation, field extraction
and closure audits, and records `status=compiled` without a native entry site.
Such a body can supply a checked import to another compiled function. The
existing C++ import linker still checks the complete retained source/packet
ABI and calling convention before joining definitions; original write
declarations remain attached. Actual replacements still undergo native entry
ABI restoration, type checks, entry planning and the normal kernel verifier.
The runtime ignores compiled-only rows as entries. No Python IR transform,
new native binding, kernel change or verifier relaxation is introduced.

The scoped class contains77 compiled-but-unlinked callers selected from saved
missing-definition audits. Of53 required providers,14 existing compiled
bodies are recovered,22 more compile in the first39 attempts, and4 more
compile after newly available dependencies in a second6-attempt wave:
**40 available providers,13 unresolved**. [Providers](providers.csv) and
[waves](provider-waves.csv) retain every refusal. Fresh preparation of the
same77 caller roots emits **3 before,30 after**; missing-body first stops
fall **71→23**, with other later stops becoming visible. These overlapping
cause counts are preparation results, not admissions. [Caller rows](arrivals.csv),
[binding causes](binding-classes.csv).

Crucially, the three common emissions have byte-identical objects and field
tables, including the newly linked `set_cpus_allowed_fair`.
[Comparisons](common-objects.csv). This run establishes27 additional emitted
caller objects and48 advances past missing-definition stops; it does **not**
establish an admission gain caused by the provider change. No fresh before
guest is claimed. Both after guests offer307 emitted entries (277 prior plus30
fresh) and carry40 compiled-only metadata rows, which are ignored for native
entry activation. They admit278 and reject29; all277 prior bindings survive.

[KVM arms](arms.csv) retain278 peak active bindings, two switch waves,
278 restorations, zero cold-link/controller errors and zero duplicate
observations in each arm. The ordinary workload succeeds; the injected-failure
arm reports the expected workload failure and still restores every binding.
All **4184 entry-byte observations match**. [Entry observations](entry-bytes.csv).
These are actual verifier and native-entry linking observations, not evidence
of individual function hits, Linux return/state equivalence or per-call cost.
There are no new timing samples. The separate native oracle remains in
`results/sch-native-link-20261016-01/baseline-kvm/native/`; it is not rerun here.

The29 remaining emitted callers expose real verifier errors: scalar memory
access, insufficient reference extent, negative list offsets, unbounded
alignment, missing trusted arguments, pointer-store typing and write
authority, plus invalid compiled-global arguments. For example,
`yield_to_task_fair` retains a stored-value type rejection; `dequeue_task_rt`
retains trusted-R2 rejection; `dequeue_task_dl` retains invalid
`update_curr_dl` arguments. U/V own those checks and source facts; P/SC own
unavailable native/indirect interfaces. RT can consume the newly verified
binding immediately without waiting for the remaining bodies. Full actual
diagnostics remain beside each caller in the raw KVM directory.

WK's13:31 ranking also identifies42 native-entry argument refusals. All42
are freshly prepared and inspected against source IR, native BTF and emitted
ELF BTF. Every refused formal has a real non-debug use: unused-argument
erasure cannot fix this class. The38 trace forwarders receive native `void *`
but pass a compiled `bpf_raw_tp_link *` (96-byte record) to `bpf_trace_run1`
through `bpf_trace_run4`. This corrects the initial guess of `bpf_prog` based
on a reachable debug declaration. The four other entries require larger
memory spans: `idle_inject_timer_fn`80→88 bytes, `get_avenrun`8→24,
`min_vruntime_cb_rotate`24→240, and `select_idle_core`8→536870912.
The last is the compiler's inferred range, not a demonstrated allocation.
[All42 contracts](entry-contracts.csv), [argument uses](entry-uses.csv).
P/SC need source callback-registration/context contracts for the38 forwarders;
U/V need actual container, range and source-access evidence for the other4.
No pointer erasure, fabricated extent or native contract relaxation is made.

Existing C++ join controls pass:24 packet controls with1285 host return/store
pairs and12 source-C controls with4097 pairs. Four actual scheduler bodies
compile as providers while ordinary preparation retains native ABI/site
refusals. All42 fresh entry-contract refusals remain enforced.
[Control counts](control-counts.csv), [join cases](controls.csv),
[entry distinction](entry-distinction.csv). Host checks supply no KVM credit.
[Diagnostics](diagnostics.csv) retain the incomplete LLVM `Module` include,
an abandoned duplicate source-group selection, an incomplete printed provider
summary, and the disproved unused-pointer hypothesis separately from results.

Raw evidence is `results/sch-body-providers-20261016-01/`: commands, source
members, preparation logs, verifier logs and `kvm/{compiled,failure}` receipts.
The existing execution image is
`results/sch-native-link-20261016-01/execution-image/`: Linux7.1.8 build6,
LLVM18.1.3, BPFv4,7369 original registered IDs, vmlinux SHA256
`20746965c34b94bdb942648ed127f23402a1fdb207b14ba43b256196015b48ae`.
It retains the historical2048 subprogram cap and is **not** the
pristine stock256 configuration. This is a focused159-original source check
and307-entry guest offer, never a whole-image batch. No budgets are changed.

The frozen compiler/tool/header archive includes the preceding checked CPU
storage implementation; the preparation source is the tested owned pair.
The runtime/controller are frozen from the preceding SCH orchestration archive,
excluding concurrent live RT changes. Exact before/after/provider/entry inputs
and intermediates are retained in `inputs.zip`; recipes and executable runtime
are retained in `orchestration.zip`. [Archive readback](archives.csv).
The source producer remains separately compressed at
`results/sch-native-link-20261016-01/source-producer-vmlinux.gz`.

The stable `current-functions.json.gz` preserves the277 prior artifact triples
and adds `set_cpus_allowed_fair`, for278 verified linked/restored bindings.
Separately, `compiled-providers.json.gz` contains40 stable **unverified**
provider triples without entry sites. Both are under the raw run directory;
the latter is only input to ordinary checked caller compilation and is never
an activation or verification manifest. After feature commit `31ec26b59` was pushed, all three archives passed a
second full readback and the owned build tree was removed. All954 stable
artifact paths remain:834 for278 verified entries and120 for40 unverified
provider bodies. Zero SCH build trees remain. Borrowed and raw evidence
remain. [Retirement](retirement.csv).
