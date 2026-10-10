# Call-target write evidence

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain unknown reasons, NULL possibility and unassociated write sites in field publication reports | 0; reporting only | Three existing host compiler controls; KVM not run |

WK `035509` reports 19,377 unassociated writes, but its publication report
retains only counts. APIC and clock remain open. The C++ pass now retains the
existing source rows so the next normal WK preparation identifies their
writers. Target-set and dispatch decisions are unchanged.

LLVM 18.1.3 controls retain exactly discovery's write rows (0/2/1), reproduce
reason counts and emit byte-identical IR with reporting enabled or disabled.
No new fixture or image batch. [Controls](field-write-sites-20261010.csv);
[observed WK counts](field-write-sites-WK-20261010.csv).
Raw: `results/sc-field-write-sites-20261010.tar.gz` (74 frozen source files,
build commands/log, `check.py`, checked IR/BTF/reports, `checks.json`,
`observed-WK.json`; initial assertion failure retained).
