# AUDIT disposition and remaining handoffs

The [initial PoC report](analysis.md) records the initial source inspection. [disposition.csv](disposition.csv) records subsequent approvals, repairs, owner deliveries and remaining work. The live candidate queue remains `/workspaces/.agent-state/ebpfos-lanes/AUDIT/review/candidates.csv`.

AUDIT's content-keyed helper repair, build-directory/configuration reuse repair and current-lane attribution repair each have their own config, result extract and PoC report. Their focused unit and real KVM controls pass. The build-script KVM control runs the actual shell scripts with GNU make and Linux's merge script against synthetic Kbuild targets; it is not a new kernel build.

COMPILER and IMAGE delivered AUDIT-001 and AUDIT-002 through the existing LLVM/backend path. Their linked owner reports contain the execution evidence. AUDIT did not rerun or count those mechanisms. The coordinator has also corrected MEASURE's current prompt for AUDIT-006.

SECTION owns AUDIT-008: the optional retained-initcall path still interprets symbol spellings and rewrites section selectors in Python. This is reserved section-placement work; no AUDIT implementation was added.

LINK owns AUDIT-010: PTVIEW defaults off and the standard fragment does not enable it, although the design names mappings as the default. Its current Kconfig excludes five-level paging and its preparation rejects active PCID. The repair needs the default supported mapping configuration and its existing safety conditions together; simply setting a flag or removing those conditions is not an established fix. No mapping or kernel change is claimed here.

AUDIT-011 is now fixed. The coordinator clarified that its own commits leave this checkout untouched. Recorded lane command history then identified MEASURE's ref/index-only merge at 2026-10-31T04:24:53.178Z, including its explicit `working_files_changed: False` receipt. The existing publication path now performs a worktree-aware tree update and the repository Git workflow names that shared procedure. [PoC and limits](../audit-011/analysis.md). Focused host and actual Git controls in real KVM pass; no existing dirty file is restored by guessing its owner.

The newly assigned REVIEW-006, REVIEW-007 and REVIEW-010 are fixed, with focused unit and KVM evidence in their linked disposition rows. REVIEW-008 is withdrawn; no inventory change was made.

UNITS retains AUDIT-004 and AUDIT-009 under the explicit review disposition. No additional confirmed design mismatch was established by the follow-up inspection. Current coverage remains exclusively MEASURE's responsibility.


The later approved duplicate-implementation batch is recorded in disposition.csv.
Shared compiler-input selection, schedule completion intake, host/source assembly
predicates, source context/value predicates, loader section/view decisions,
extracted native declarations and pool labels are pushed with focused unit and
real KVM evidence in their linked PoC reports. Existing host tests were extended;
no new host test item or coverage command was added.

The remaining approved work is handed over in
[review-handoff/handoff.csv](../review-handoff/handoff.csv), with named owners,
concrete paths and focused validation. COMPILER owns the register map/description
changes and the final pseudo-clobber caller inside its LLVM patch. LINK owns the
source identity consolidation alongside its uncommitted source/static-root files.
VERIFIER owns cold export identity and the repeated operations publication
check, plus REVIEW-031/032 as explicitly assigned. REVIEW-015 is only partly
fixed until that LLVM caller is migrated; the handover does not claim it fixed.
These handovers leave no unassigned approved AUDIT item.
