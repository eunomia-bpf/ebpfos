# One object-level buffer retained only the last program's verifier log

## What happened

The [NMI interrupted-lock prototype](../../experiments/proto/archive/native-abi/nmi-interrupted-lock/README.md)
loads two ordinary BPF programs from one ELF object. Both programs admit and
execute: a separate native KVM guest and the compiled guest each complete
768 outer calls and 1,536 NMIs, with matching case tables and zero measured
errors. The controller supplied one `bpf_object_open_opts.kernel_log_buf` and
saved it after object load. That buffer contained only the named `nmi_entry`
trace. The host parser incorrectly expected two verifier summaries and failed.
Raw: `results/proto-nmi-interrupted-lock-20261011-01/`, including original
`extract-failed.py.gz`, `extract-failure.log.gz` and the actual guest log.

The controller now calls `bpf_program__set_log_buf` and `set_log_level` for each
program before loading. A second native/compiled KVM pair passes the same
cases with a byte-identical BPF object and preserves both traces: task 414
processed instructions, NMI 1,545, each at the unchanged 1,000,000 work limit.
Raw: `results/proto-nmi-interrupted-lock-20261011-02/`. The corrected extractor
also audits run 01 and leaves its missing task work/state values blank.
[Analysis and adjacent CSVs](../../experiments/proto/archive/native-abi/nmi-interrupted-lock/analysis.md)
separate the reporting failure from successful guest execution.

## Root cause

An object load performs separate program loads. Reusing one caller-owned buffer
does not append an object's complete set of verifier logs; a later program
overwrites an earlier trace. This was not log saturation or a verifier rejection.
The libbpf header documents per-program buffers for preserving each log.

## Options and trade-offs

Separate buffers cost diagnostic memory and retain each program's actual
trace. Saving only the last trace is sufficient for a narrowly stated report
but cannot supply earlier programs' processed/state counts. Copying a count
from a repeat would obscure that missing evidence. This prototype used two
2 MiB program buffers; it measured no logging-cost comparison and changed
neither program semantics nor verifier budgets.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) requires
honest measured scope. The fix stays in this prototype controller and parser;
no product gate, verifier rule or extra provenance requirement is added.

## Notice it early

Check which named entry a saved verifier trace actually describes. Keep object
load success, each program's diagnostic trace, attachment and execution as
separate observations. A host extraction assertion does not turn a passing
guest into failed execution.

## Related lessons

[Verifier log capacity](px2-verifier-log-capacity.md),
[loaded helper text sharing](px2-entry-helper-text-sharing.md),
[complete measurements](measurement-identity-drift.md).


The October18 [kernel-call driver pilots](../../experiments/eval/kernel-call-costs/analysis.md) expose an earlier refusal:socket-filter program type returnsEINVAL before a program trace on the retained CONFIG_NET-disabled image. Separate per-program logging still contains only BTF diagnostics. The standard SYSCALL PID-driver positive control loads andexecutes;its test-run options mustomit packet/repeat fields. This isprogram-type availability,not missing verifier logs or a new admission rule. Allfailed inputs remain compressed in the cited raw.
