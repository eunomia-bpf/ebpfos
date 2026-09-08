# Frozen initializer rebasing

The request generator previously copied symbols from the v32 frozen runtime
into a new image layout without rebasing their compiler-declared initializer
fields. Actual current_task retained init_task offset7140992 after the target
moved to7143616; init_task+1360 retained init_cred6648144 instead of6648080.

The repair authenticates successor-state.bin and existing relocation records,
checks the old field against its applied relocation certificate, and evaluates
the new compiler relocation using pristine bytes and explicit/implicit addend
semantics. It does not interpret arbitrary scalars as pointers. Conflicting
copy overlaps, out-of-section copies, missing/ambiguous certificates and invalid
relocation bounds reject. Changed runtime-initialized fields remain byte-exact
and are explicitly recorded instead of overwritten by initializers.

Actual v32->v71 execution copied6533 symbols, rebound857 unchanged compiler
initializer fields and preserved2 runtime-initialized memblock fields. Both
current_task and init_task's credential link now reference the new object
offsets. Full records and output are retained. Source paths:
.build/selfhost-successor-layout-runtime-compiler-kvm-v32 and
.build/selfhost-successor-load-image-compiler-kvm-v71; implementation entrypoint
is migrate_frozen_runtime_state in target_upstream_jit_request.py.

81 focused tests pass, including11 relocation regressions. Independent review
found explicit-addend, target-bound and nonpointer-copy-overlap defects; all
three were fixed and covered before the recorded final real-artifact run.

This repairs frozen compiler initializer packaging, not general live migration,
per-CPU clones, generated scheduler/runtime pointer lineage or pointer lifetime.
No new KVM/BusyBox success is claimed. execution_ready remains0.
