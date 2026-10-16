# Analysis and handoff to U, V, P and WK

The explicit-check hedge now admits **286/827 original bodies** against the
matched 150 reference without inserted NULL/backedge passes or prototype bounds
rules. This step adds
`sugov_should_update_freq` to the preceding 285, with no losses. The complete
split is 778 compiled / 286 admitted / 337 rejected / 155 unexamined /
49 uncompiled. These are body checks, not active replacements or closure.
[Every original](functions.csv), [counts](counts.csv).

Raw: `results/proto-sched-record-word-checks-20261016-01/`.
`identity.json.gz` retains WK062409Z / frozen compiler `fab7fa73a`,
LLVM18.1.3/BPFv4 and image `4523b5a21be1`. All 778 original compiled units
are replayed through the preceding seven-rule composition. `before-units/`,
changed `units/`, `rows/` and command logs retain compressed inputs/results.
The 16 changed members affect 161 linked roots. `before/` and `after/` keep
preparation receipts, objects and three KVM archives each. Both retain the
same 15 `__sched_setscheduler` interface failures; each gets 146 fresh loads.
All 827 before statuses reproduce the previous census. Canonical IR/BTF/images
are read in place; this is no whole-image batch.

The new shape uses a layout, not a pointer assumption. Follow an existing
argument's BTF description through constant field addresses and original
pointer loads. Find an exact scalar word in the containing record, excluding
overlaps, padding and larger arrays. Immediately before the original access,
test `logical_word_index != 0`. The valid edge clones the original address
with a constant-zero index and performs the original operation. Failure uses
the preceding integer-error or terminal policy; caller failure handling and
Linux completion remain separate obligations. No saved state or resume entry.

For `sugov_should_update_freq`, load the original policy pointer from its
`sugov_policy` argument, retain the existing NULL checks, and check the word
index derived from the CPU number. Read the same volatile 64-bit word at
policy offset zero, alignment one, then resume with the original bit mask and
remainder of the function. The typed record remains `cpufreq_policy`, not a
private map or a substituted scalar object. The ordinary global-function
check admits it and its complete linked caller program. ELF slots remain
77→77: the check/terminal edge also removes variable word-address work.
The valid-path instruction change replaces three address instructions
(scale, copy and add) with one branch; two terminal slots are on the cold edge.
The original alignment-one read still emits eight byte loads and combines
them. This is an instruction comparison, not a latency measurement. The
[exact BPF bytes](sugov-instructions.csv) retain the existing KOperation
encodings even where ordinary llvm-objdump prints `<unknown>`.

The 19 sites are five loads, one atomic update and thirteen lowered memory
instructions, in `task_struct` (4), `root_domain` (11), `cpudl` (3), and
`cpufreq_policy` (1). Four changed bodies have different first diagnostics:
one admits; `__resched_curr`, `enqueue_pushable_task` and
`enqueue_pushable_dl_task` pass their former variable-offset failure and
reject at a non-writable destination. Other stops include loaded heap-array
origins, alignment, container addresses and physical/native call interfaces.
[Exact changes](changed-bodies.csv), [all field offsets](sites.csv).

Both forms use identical source write tables, including the same ten prior
per-CPU rows derived by the frozen compiler. An additional 32 host writer
compiler calls compare the 16 changed units before/after: zero newly derivable
write rows, zero installed rows. `writers/` and `writers.json.gz` retain that
diagnostic. It does not establish a write right. U gets these actual
destinations and source operations; V gets the unchanged pointer obligations.
[Writer summary](writer-summary.csv), [shared declarations](authority.csv).

Complete-program loads increase 0→1 among the affected programs. Independent
named checks produce the census; earlier evidence is invalidated whenever its
program changes. The 186 final instruction-stat records retain limit
1,000,000, maximum 261 processed, zero truncated logs; emitted objects have
at most 58 functions. The unchanged diagnostic image has the two previously
approved generic type rules and historical 2,048-function cap. No new rule,
JIT or limit change, and no use of the larger function cap.

No timing or scheduler source execution is added. Prior same-image fixtures
measure NULL 0.3125ns, ordinary-word 0.625ns, array 0.625–1.875ns and per-CPU
selection 0.234375–1.171875ns in paired window averages. The old loop-budget
fixture uses another image. The separate current checked PELT whole body has
2.44–8.51ns/call against native 1.85–2.77, with a guest user-process native
oracle and retained timer/loop cost. These are not prices for the new record
check, additive costs for all 286 bodies or individual-call tails.
[Cost scopes](prior-check-costs.csv). P should retain this distinction.

Nineteen host controls cover unknown/invalid layouts, pointer fields, larger
arrays, complete-word exclusions, mixed/NULL alternatives, check placement
after escapes, repeated uses, volatile/atomic ordering, partial/narrow/fixed
indices, unused addresses and repeat stability. Two preparation errors are
retained under `attempts/`: the LLVM argument string-attribute API and a
runner lookup of unchanged unit4110 in the changed-only directory. Both were
corrected before loading; no verifier attempt was excluded or retried.
WK can apply this generic field-word rule after the retained composition,
with normal checking and without claiming that it resolves pointer rights.


After analysis and CSV push `c8363ba09`, the completed raw tree was retired
(6,742 files; 1,027,883,008 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
