# Component PUSHF64 registration

Kernel commit `010ea1942` adds the existing PUSHF64 descriptor and its scalar
native proof service to the shared component kfunc hook. Both use the existing
component filter: marked nonsleepable raw tracepoints or fentry entries only.
The proof, native instruction emission, IRQ services, verifier and budgets are
unchanged. The koperation source was identical between the frozen e8e kernel
and the current kernel before this nine-line change.

## Registration regression

Two four-vCPU/2GiB locked KVM guests use otherwise matching native images,
frozen Linux e8e943776 and compiler/native-entry recipe5d58047e. The control
rejects the three component cases; the candidate admits them:

| Program | Control | Candidate |
| --- | --- | --- |
| Marked raw tracepoint, descriptor | Reject | Admit |
| Marked fentry, descriptor | Reject | Admit |
| Marked raw tracepoint, native proof service | Reject | Admit |
| Unmarked raw tracepoint, descriptor | Reject | Reject |
| Unmarked fentry, descriptor | Reject | Reject |
| Unmarked raw tracepoint, proof service | Reject | Reject |
| Sleepable raw component | Reject | Reject |
| Existing sleepable syscall descriptor | Admit | Admit |

All admitted descriptor JITs contain one PUSHF64/POP RAX emission. The fixture
claims admission and emission, not execution. This pin has CONFIG_NET=n, so
upstream's raw-tracepoint and syscall test-run implementations are unavailable.
The opcode's existing native/proof implementation is unchanged by registration.

Raw harness failures are retained: git apply skipped the patch inside an
ignored source snapshot; direct patch and source-byte comparison corrected it.
A first fixture reused an exclusively owned map; it was replaced with a mapless
fixture. Attempts to use the unavailable test-run API are also retained.
No kernel rule was changed to accommodate those fixture errors. The build was
restarted before BTF emission to use the control's frozen encoder.

## Cohort measurement

BusyBox count movement is **unmeasured**. The historical 1,020-function paired
rerun refreshed the control image's identities, then waited over40 minutes
behind the shared build/extraction lock without reaching codegen. Its duplicate
jobs were stopped so they do not compete with R/M2's current canonical round.
The lock snapshot and stopped owned PIDs are retained in the raw evidence.
No partial build is counted as a compiler rejection and no cohort gain is
inferred from the three newly admitted registration fixtures.

The matching BusyBox follow-up is R/M2's unified round with this kernel change
included in its native image. Source preparation can be replayed from the
retained frozen compiler recipe and the two native images; no BPF object was
rewritten or run against mismatched numeric type IDs.

Latest completed unified result, separate recipe5bc8fbae:839 compiled,
26 stock admitted,23 exercised/running on the 1,020/e8e cohort;
`results/m2-unified-e8e-5bc8-20261006.tar.gz`. The new current canonical pin is
1,012/2d3e88d9f; its execution round is still in progress.

Native images/ELF/map/config are retained outside results under
`/workspaces/canonical/20261006-e8e943776/p-pushf-{control,candidate}/`.
Raw evidence:`results/p-pushf-component-20261006.tar.gz`, including both
completed guest transcripts, all failed harness attempts, build commands,
registration patch and measurement-block/lock reports. No large IR or image
is stored in that archive. Arena compat isolates; it is not verification.
