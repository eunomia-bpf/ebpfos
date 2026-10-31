# AUDIT disposition and remaining handoffs

The [initial PoC report](analysis.md) records the initial source inspection. [disposition.csv](disposition.csv) records subsequent approvals, repairs, owner deliveries and remaining work. The live candidate queue remains `/workspaces/.agent-state/ebpfos-lanes/AUDIT/review/candidates.csv`.

AUDIT's content-keyed helper repair, build-directory/configuration reuse repair and current-lane attribution repair each have their own config, result extract and PoC report. Their focused unit and real KVM controls pass. The build-script KVM control runs the actual shell scripts with GNU make and Linux's merge script against synthetic Kbuild targets; it is not a new kernel build.

COMPILER and IMAGE delivered AUDIT-001 and AUDIT-002 through the existing LLVM/backend path. Their linked owner reports contain the execution evidence. AUDIT did not rerun or count those mechanisms. The coordinator has also corrected MEASURE's current prompt for AUDIT-006.

SECTION owns AUDIT-008: the optional retained-initcall path still interprets symbol spellings and rewrites section selectors in Python. This is reserved section-placement work; no AUDIT implementation was added.

LINK owns AUDIT-010: PTVIEW defaults off and the standard fragment does not enable it, although the design names mappings as the default. Its current Kconfig excludes five-level paging and its preparation rejects active PCID. The repair needs the default supported mapping configuration and its existing safety conditions together; simply setting a flag or removing those conditions is not an established fix. No mapping or kernel change is claimed here.

AUDIT-011 remains blocked. `results/audit-closeout/integration-evidence.log` records the inspected active scripts and tracked publication helper, recent HEAD advances with blank reflog action messages, and the current clean status of protected design/rule files. The reflog does not identify the invoking program. The tracked publisher already attempts pull/rebase and permits a dirty-checkout push only when the fetched remote is an ancestor; it contains no ref-only remote integration step. The active lane launch/resume loops inspected do not identify that step either. Its source location was requested from the coordinator asynchronously. No actor is blamed, no repair is claimed, and no stash, reset, speculative wrapper or new Git refusal was introduced.

UNITS retains AUDIT-004 and AUDIT-009 under the explicit review disposition. No additional confirmed design mismatch was established by the follow-up inspection. Current coverage remains exclusively MEASURE's responsibility.
