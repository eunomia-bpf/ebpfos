# Adopt the existing orphan ownership-loop repair

The ordinary retry failed in Native before Source. Its captured native status is
exit1 after508.602seconds, and Clang reports `expected statement` in
`kernel/ebpfos/function_entries.c:195`. The full Native/run logs and failed status
are archived under `results/repro-rung1/native-entry-loops`. A separate SSH reset
closed the wait transport; the Native log/status still establish the normal
compiler failure. This is not inferred from the transport exit or a resource pause.

By inspection time, current clean source already contains LINK kernel commit
`3ed558e8ec7111f78560099c6a0def8c252660da`, which removes the orphan ownership loops
left by refusal deletion in `function_entries.c`, and a corresponding orphan loop
in `code_quiescence.c`. No duplicate source fix or refusal restoration was made.
The real `kernel/ebpfos/function_entries.o` Kbuild target exits0 using the retained
Native KCFLAGS and own maintained encoder; it accepts the current valid incremental
object. This is not claimed as a fresh compilation if Kbuild did not need one.
No failed-unit preprocessed `.i` was present, so no exact preprocessed-input archive
or immutable source snapshot is claimed for this failure.

The parent already records exactly3ed558e8e in its kernel gitlink. The same ordinary
rung command was retried once, incrementally, with approved `--jobs8` and without
`--resume`, after observing22GiB available. No full rung was duplicated and no
healthy process was interrupted. Whole Native/Source completion and actual A/B
remain pending; the real workload result, rather than this object target, is the
acceptance boundary. These records describe a genuine failed invocation and the
existing repair being consumed, not a resource-wait or cleanup event.
