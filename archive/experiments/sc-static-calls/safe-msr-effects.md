# SC: safe MSR callback-storage effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Decode safe MSR exception records before excluding register-only callback-storage effects | Pending WK; two source write effects removed in the scoped check | Existing host MC controls and product build pass; KVM not run |

C++/LLVM 18.1.3 compared **27 assembly sites in seven canonical functions**, reading
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc` in place. Safe read/write
sites in `__rdmsr_safe_on_cpu` and `__wrmsr_safe_on_cpu` become register-only;
**25 sites and all 27 source calls are unchanged**, including unchecked MSR,
PMU and clock-reader sites. The rule retains reads and rejects actual writes,
logging/MCE handlers, wrong opcodes, malformed records and invalid destinations.
APIC and clock target sets remain open; no closure gain is predicted from this
scoped check. WK 001808 remains **2,813 own-body / 2,605 closure-complete**.

Raw: `results/sc-safe-msr-effects-20261010/`, retained as
`results/sc-safe-msr-effects-20261010.tar.gz` (paired effects, existing MC
control logs, product build log, frozen sources, C++ probe and `check.py`).
[Key data](safe-msr-effects-20261010.csv); execution and WK acceptance pending.
