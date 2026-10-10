# Inaccessible effects were counted as callback-storage writes

SC used `mayWriteToMemory()` to classify unavailable and indirect calls. LLVM
includes inaccessible memory in that answer. The active WK report consequently
listed 18 `llvm.prefetch` calls as unknown writers of source callback storage.

The scoped C++ comparison found another distinction: `getMemoryEffects()` reports
prefetch argument memory as readwrite, while the pointer parameter is readonly.
Ignoring that parameter contract retains the false writes. LLVM documents both
[memory domains](https://releases.llvm.org/18.1.7/docs/LangRef.html#memory) and
[readonly parameters](https://releases.llvm.org/18.1.7/docs/LangRef.html#parameter-attributes).

The compiler now considers argument and other memory separately, narrowing
argument writes only when every scalar pointer parameter is readonly. Other
writes remain possible: readonly protects accesses through that parameter,
not its contents from an aliased writable argument or a global. Composite
carriers and operand bundles retain conservative effects. Calls and their
LLVM attributes remain intact; no pointer or allocation authority follows.

[Analysis and CSV](../../experiments/sc-static-calls/addressable-effects.md);
raw `results/sc-addressable-effects-20261010.tar.gz` retains paired canonical
reports, source checks and compiler controls. Eighteen false writers removed;
3,496 other summaries unchanged. No KVM or admission gain established.
The rule lives in `IndirectAnalysis::callEffects` and is shared by direct and
indirect call-effect discovery. APIC/clock producer closure remains open.
