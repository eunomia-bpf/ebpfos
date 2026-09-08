# Frozen function initializer relocation

The v32 frozen image retained old function addresses when migrated to the v79
code layout. Replay now uses the old applied ELF certificate and the new
compiler relocation to update unchanged fields to exact canonical function
entries. Data pointers retain their existing rules; code pointers cannot target
an interior or one-past instruction. Runtime-modified fields remain unchanged.
Generated cache constructors and other generated pointers require their own
lineage and are outside this repair.

`actual-fields.json` records all1,099 stale certified function fields, their
independently computed current compiler targets, and the bytes read from the
replayed image. `actual-replay.json` binds the inputs and checks replay against
the complete request's records. `request.log` records full request generation;
`tests.txt` retains the request regression suite.

These are canonical function addresses in a frozen layout, not upstream JIT
addresses or evidence of executed callbacks. The canonical BPF program is
unchanged; the previous KVM scalar-cache rejection therefore is not rerun.
BusyBox remains incomplete. No authoritative workload success is claimed.
