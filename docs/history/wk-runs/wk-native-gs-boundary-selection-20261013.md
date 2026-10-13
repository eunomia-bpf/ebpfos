# Select the original private GS writer

Raw host observer: `results/wk-20261013T025513Z/native-gs-boundary-selection.json.gz`
and `native-gs-boundary-selection.py.gz`. [CSV](wk-native-gs-boundary-selection-20261013.csv).
The observer reads the completed compilation-only table and actual emitted/source
dependency graph, preserving its marked native edges. It starts no compiler or
guest and claims no new admission.

`__wrgsbase_inactive` is uncompiled at `assembly: opcode=SWAPGS; effect instruction
requires its lowering: SWAPGS`. Its source reach blocks **13,376 compiled functions**:
12,961 originals and 415 auxiliaries. The original-only count independently
matches the completed compiler checkpoint. Actual direct ordinary source callers
are uncompiled `__switch_to` and compiled `x86_gsbase_write_cpu_inactive`.
The current 32-import wave has no native edge satisfying that private helper.

The [P GS family handoff](../../../experiments/p-asm-files/native-gsbase-20261013.md)
explicitly retains private GS calls in `__switch_to` as a source-context obligation.
Linux's existing [out-of-line writer](../../../kernel/arch/x86/kernel/process_64.c)
asserts interrupts disabled, retains both SWAPGS instructions around WRGSBASE,
and keeps the FRED/XenPV alternative MSR path. Select the complete original
helper; CPU ownership, interrupt state and its scalar argument contract remain
P/SC registration obligations. No new KOperation or native body rewrite is added.

This adds one entry to the declared set, **183 total**, staying within the
200-function target. The first six hubs and existing wording remain. Declaration
does not supply an eBPF form, registered kfunc, satisfied dependency or verifier
admission. The active 32-import image and queued 116-import image are unchanged.

The trace contains 1,012 unique functions, of which **846 currently compile**.
843 source paths reach this helper, including 699 compiled path functions.
Those overlapping source sets are not predicted closure gains: other compiler,
binding and verifier blockers remain. Whole-image own-body/closure and BusyBox
admission await the fixed run's real KVM records and audit. Completed BusyBox
coverage remains 55/1,012; the 80% target is 810.
