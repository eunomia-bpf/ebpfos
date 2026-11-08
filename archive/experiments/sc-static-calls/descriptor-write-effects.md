# Descriptor stores and call-binding effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Attribute decoded SIDT/SGDT writes to their complete source span | Pending WK; four unclassified callback writers removed, zero immediate admissions predicted | Existing MC/source-span controls and product verification pass; KVM not executed |

The C++ MC analysis retains the 10-byte destination write. That width follows
[Intel's SGDT/SIDT description](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf).
Existing BTF storage analysis excludes callback effects only for a complete
data-only span. Short objects, overruns and callback overlays keep their writes;
changed/indexed destinations, literal bodies and invalid LOCK forms stay unresolved.
Source instructions, ordering and attributes remain unchanged.

Paired canonical queries change four summaries in `cpu_init_exception_handling`,
`page_fault_oops` and `insn_get_seg_base`. **67 other assembly summaries match;
all 71 calls retain their memory attributes.** The six-function scope includes
`ktime_get_with_offset` and `setup_arch`, whose summaries remain unchanged.
Seven added MC controls and four source-span cases pass in the existing suites;
the existing dispatch control verifies ten lowered calls, zero unresolved.

This is a write-attribution prerequisite for the leading APIC/clock bindings,
still open on other source effects. Their saved WK ranks remain 8,922/8,917
compiled closures; no full discovery or image batch was run. A containing WK
run and separate native/eBPF KVM differential remain pending.

[Key CSV](descriptor-write-effects-20261010.csv). Raw:
`results/sc-descriptor-write-effects-20261010/`, compressed to the same-name
`.tar.gz`: paired `flow-*.jsonl`, frozen sources, selected WK rows, commands,
build/control logs, `check.py` and `checks.json`. LLVM 18.1.3 reads canonical
IR/BTF in place. Initial snapshot/control build errors are retained separately
from the corrected passing builds; no execution result follows from these checks.
