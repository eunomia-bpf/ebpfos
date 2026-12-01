# p-terminal-20261006.tar.gz

Recorded 2026-10-10 from `results/p-terminal-20261006.tar.gz`. Run date 2026-10-06 (name); workstream P; stored allocation 61,440 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/p-planner/STATUS.md](../../archive/experiments/p-planner/STATUS.md):

> - Workstream: C++ LLVM MC opcode lifting and resumable loop splitting.
> - New: locally balanced IRQ regions with multiple restore guards and work
>   conditional on saved IF. Preserve CFG/effects; consume stock IRQ token once.
> - MC PUSHF64/POP64r,CLI,STI; bound flags read where IF is observable.
>   No flags-slot read, assumed IF, synthetic return or verifier/kernel change.
> - IRQ regression:800,000 host IF-model comparisons;12 unsupported cases.
> - Matching1,020/e8e/5d control825/24/23 ->826/24/22 compiled/admitted/running:
>   +1/0/-1 observed. All24 admitted object bytes identical to control.
> - call_rcu newly built, fails load:KOperation33211(PUSHF64) not registered.
>   sched_balance_rq additional region lifted; dynamic-stack failure persists.
> - Two roots rebuilt/control failures reproduced;1,018 unchanged outcomes
>   reused. All826 stock-loaded;24 reloaded/published/bound together.
> - Both locked four-vCPU/2GiB KVMs exit0/F_GUEST_END,recovery[];
>   7,550 compiled calls,zero fallback,BusyBox equal,divergence-1.
> - IRQ-CFG.md:unexercised kernfs_active/tracefs_d_revalidate;no code gain.
> - Raw results/p-irq-cfg-20261006.tar.gz includes exact826 ELFs.
> - Printed residue:CLI28sites/24roots,STI25/17,STAC1/1,LFENCE1/1,FNINIT1/1;
>   diagnostics overlap/are incomplete. Q owns caller-held IRQ scopes.
>   Tree steps need retained writable pointer authority through L1 re-entry;
>   readonly saved-pointer casts cannot authorize writes. This remains blocked.
> - Prior861dd7c3:copy MC symbols before context teardown;ASan28 cases,
>   400,000 native user-read comparisons. PARSER-LIFETIME.md;
>   results/p-loop-frontie [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-terminal-20261006/10443.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EACCES
- `p-terminal-20261006/10443.log`: libbpf: prog 'ebpfos_program': failed to load: -EACCES
- `p-terminal-20261006/10443.log`: libbpf: failed to load object '/objects/10443__unit__closure.o'
- `p-terminal-20261006/source992-endpoints.tsv`: outcomes[110].first_failure_stage=load
- `p-terminal-20261006/source992-endpoints.tsv`: outcomes[110].first_failure=store_at_verifier_log_end
- `p-terminal-20261006/summary.json`: explicit_exit_errors=0

The extract contains 3,066 observation/field/table rows from 6 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 120 regular files and read 119 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-terminal-20261006.tar.gz.001.csv](p-terminal-20261006.tar.gz.001.csv).
