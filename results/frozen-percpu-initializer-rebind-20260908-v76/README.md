Certified per-CPU initializer replay

The v32 frozen copies for CPUs1/2/3 retained old init_task pointers after CPU0 migration. Replaying unchanged ELF-certified fields fixes9 clone fields. Actual replay confirms current_task=0xffffffff906d00c0 for all4 CPUs, instead of old0xffffffff906cf680. Generated overrides are preserved. This handles the listed pointer fields; it does not establish full clone migration or dynamic object lifetime. Internal references use compiler section identity and retain the CPU delta. Relocated internal targets require separate object migration.

123 focused tests pass. Full CPU1 request generation passes1466 components/138175 instructions/7062 compiler calls. Real4-CPU KVM uses CPU1 storage at arena offset0x87fb40 but rejects its scalar load at108463 followed by dereference108464 after412 processed instructions. Raw failed output is retained at results/upstream-jit-busybox-compiler-20260908-v76-cpu1/; no upstream artifact or successor BusyBox execution.
