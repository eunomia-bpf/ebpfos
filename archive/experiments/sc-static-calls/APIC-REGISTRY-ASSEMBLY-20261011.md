# Preserve assembly writes in registry closure

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Keep registered-pointer storage open for module assembly or unresolved inline assembly writes | 0 claimed; compiler safety repair, APIC dispatch still incomplete | Failed baseline and repaired compiler boundaries; no KVM |

A module-assembly store references a slot by symbol, without an LLVM global
use. The initial registry check incorrectly certifies that slot immutable.
The new control fails the initial header; the repair retains the producer
while refusing storage closure. An inline symbolic writer also stays open;
ordinary table/guard controls still pass. Earlier partial APIC storage facts
were already open, so this guard does not invalidate their four recovered
producers. Precise assembly effects remain necessary before full closure.

[Key CSV](apic-registry-assembly-20261011.csv). Failed source/header/log,
corrected source and controls: `results/sc-apic-registry-assembly-20261011.tar.gz`.
