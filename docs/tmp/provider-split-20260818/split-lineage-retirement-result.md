# Split lineage retirement result

Date: 2026-08-18

## Scope and claim

This slice removes the retained E4 predecessor from a live split file-provider
graph.  Retirement fences admission, drains every call that acquired E4,
validates the complete writer and reader images at one synchronized frontier,
then atomically detaches the E4 binding, program, state map, and map lease.
The graph epoch, role bindings, route identity, schema, file bytes, and role
frontiers remain unchanged.

Before retirement, each split call pins E4 and one role.  After retirement, a
call pins only its selected reader or writer role.  The frozen lineage-use
counter does not change again.  The runtime oracle closes the remaining
userspace E4 descriptors and requires both old BPF IDs to become unreachable,
then proves normal split dispatch and writer-ahead reader repair without E4.

The kernel-private control ABI remains experimental.  This result does not
claim revocation while another process deliberately retains an E4 descriptor,
crash persistence of the retired graph, policy rotation, multi-route atomic
retirement, or bounded liveness when an acquired call never returns.

## Revisions

- eBPFOS: `51a6506fb998d3c160967a9efde11609f74eae92`
- ebpfos-linux: `158f71e2b25abdc795b6ea66cef698392249984a`
- Branches: `whole-os-composition` and `ebpfos/v7.1.8`
- Local, origin, and Will revisions matched exactly before the committed run.
  Both Will worktrees were clean.

## Validation

The focused component generator completed 47 tests, the offline admission
loader mutant gate passed, the admission shell gate passed, and the canonical
TLC gate generated 1,530 states and 960 distinct states while catching all ten
mutants, including retirement before drain.  Strict `checkpatch.pl` reported
zero errors, warnings, or checks across 450 changed kernel lines.

Dirty-tree preflight `split-lineage-retire-preflight-20260818e` completed with
exit code `0` and all prior markers.  Earlier attempts are not evidence: the
source guard rejected generated in-tree files before compilation; one VM run
exposed that program teardown releases its used maps asynchronously through
RCU/workqueue and led to a bounded eventual-`ENOENT` oracle; one run hit the
existing nondeterministic E3-to-E4 recovery assertion; and one run caught an
invalid two-digit writer identifier in new test data.  No failed attempt was
committed or pushed.

After both code commits were pushed, GitHub revisions were checked, and Will
was aligned by exact-content comparison, the canonical committed-tree gate was
run as:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-lineage-retire-committed-20260818a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-retire-committed-20260818a \
  kvm-test
```

Raw evidence is retained on Will at:

```text
/home/will/workspace/ebpfos/results/split-lineage-retire-committed-20260818a
```

The result recorded `completed`, exit code `0`, parent and kernel
`dirty: false`, and Linux release `7.1.8-g158f71e2b25a`.  Artifact digests:

- kernel image: `a8e6c8a73796c227eea99f6cc28fb6826ffd1bcf7fbdeeee4af740a3566cbe02`
- initramfs: `19ae3409934f7c456a2a35e0b08b1edd82349b60d3b44bdf5b8771ec44526e69`

The decisive markers were:

```text
EBPFOS_SPLIT_REPAIR_PASS pre_fault_frontier=16389 writer_ahead_frontier=16391 repaired_frontier=16391 bytes=18350368 pending_sequence=16391 pending_size=96 pending_digest=700f484047698be5 lineage_prog=3 lineage_map=3 reader_prog=4 reader_map=4 writer_prog=5 writer_map=5 validation=EREMOTEIO exactly_once=1 e4_unchanged=1
EBPFOS_SPLIT_LINEAGE_RETIRE_PASS retire_frontier=16391 lineage_acquires=6 frozen=6 lineage_prog=3 lineage_map=3 destroyed=ENOENT post_retire_frontier=16393 repaired_frontier=16395 bytes=18350560 exactly_once=1 post_retire_lineage_delta=0
EBPFOS_TEST_PASS
```

All earlier signed admission, recovery, provider-verifier, split publication,
state import, independent dispatch, and reader-repair markers remained green.
GitHub exposed no check runs, commit-status contexts, or branch PRs for either
code revision at inspection time.  The acceptance claim therefore rests on
the retained clean Will KVM evidence, not on nonexistent hosted CI.

## Next gate

Make the retired split graph restartable without resurrecting E4.  Define a
versioned, integrity-bound checkpoint containing immutable graph identity,
reader/writer component identities, synchronized frontier, role-state
commitments, and the monotone retirement witness.  A cold restore must rebuild
only the two role authorities, reject rollback or mixed checkpoints, and pass
normal dispatch plus writer-ahead repair before the route is reopened.
