# Shared native preparation failed before the scheduler cut

Compiler5024e1c03 on image4523b5a21be1 stops in NativeSet with28 invalid internal declarations and one alias pointing to a declaration. The opt process was observed consuming19m07s elapsed/19m06s CPU before its eventual failure. No827-root compilation or KVM admission was attempted. [Counts](preparation-failure.csv). The previous completed562/209/75 compilation/own-body/closure result remains the last scheduler measurement; no zero-admission cut is invented.

The expanded complete native catalog exposes deleted source bodies whose renamed native target leaves the old internal declaration behind, plus native_sched_clock's sched_clock_noinstr alias. Preserve definition-owning aliases during global preparation and erase obsolete source spellings after replacement. Strict per-unit imports retain every prototype, attribute, calling-convention and argument-contract check. [Checked repair and host controls](native-call-sites.md).

Raw `results/wk-sched-compiler-refresh-20261016T051102Z/sched/native-set.gz` and compressed controller logs retain the actual failure. No verifier, budget, canonical input or new native binding changes. The idle serial follower awaits a completed result and cannot advance this failed attempt; the next cut is explicitly relaunched after this analysis/extract and repair push.
