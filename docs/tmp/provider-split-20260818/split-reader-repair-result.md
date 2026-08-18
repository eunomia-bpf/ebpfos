# Split reader repair result

Date: 2026-08-18

## Scope and claim

This slice closes the first deliberate failure in the independently dispatched
split provider.  A private test-only control operation arms a one-shot failure
after the writer has committed an append but before the reader can replay it.
The append is reported exactly once, the writer frontier advances, the reader
frontier does not, and the route remains closed with the exact pending delta.

The authoritative repair path exports the writer's full state image and imports
it into the reader.  It validates the complete imported image before reopening
the route and advancing the reader frontier to the writer frontier.  A separate
corrupt-import attempt changes a real reader byte, returns `EREMOTEIO`, and
proves that route state, pending record, frontiers, and call counters remain
closed and unchanged.  A subsequent canonical import replaces that damaged
reader image and restores byte equality without invoking the writer again.

For a writer-ahead route with route sequence `s`, reader frontier `fr`, writer
frontier `fw`, and pending delta `p`, the recovery boundary is:

```text
publish_frontier <= fr < fw <= s
p.sequence = fw
route = closed
```

Successful repair establishes the open-route invariant again:

```text
publish_frontier <= fr = fw <= s
alpha(reader, fr) = alpha(writer, fw)
pending = none
```

The control ABI remains kernel-private and the replay fault remains available
only to the signed fault-test graph.  This result does not claim reboot/crash
recovery, concurrent multi-route repair, policy rotation during repair, or
retirement of the retained E4 lineage provider.

## Revisions

- eBPFOS: `36ce510cd0f27df666b1177b1182c8088bd897f2`
- ebpfos-linux: `99e60ab335382aa9f2b314222189cae6fcf57a3d`
- Branches: `whole-os-composition` and `ebpfos/v7.1.8`
- Both Will worktrees matched their origin revisions and were clean for the
  committed run.

## Validation

Before commit, the focused component generator completed 47 tests, the offline
admission-loader mutant gate passed, the admission shell gate passed, and
strict `checkpatch.pl` reported zero errors, warnings, or checks across 410
changed kernel lines.  Dirty-tree preflight
`split-reader-repair-preflight-20260818b` completed with exit code `0`; an
earlier preflight was rejected before compilation because disposable in-tree
generated headers violated the source guard and is not used as evidence.

After both code commits were pushed and Will was aligned to the exact clean
revisions, the canonical gate was run as:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-reader-repair-committed-20260818a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-repair-committed-20260818a \
  kvm-test
```

The first committed invocation was rejected before compilation because its
requested kernel output directory belonged to the dirty preflight.  The fresh
committed directory then exposed stale generated bpftool dependency files that
still named the old container root `/workspaces/ebpfos`; cleaning only
bpftool's reproducible build products removed that host-migration residue.  No
VM ran in either rejected attempt.  The retained rerun completed from the clean
commits.

Raw evidence is retained on Will at:

```text
/home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a
```

The result recorded `completed`, exit code `0`, parent and kernel
`dirty: false`, and Linux release `7.1.8-g99e60ab33538`.  Artifact digests:

- kernel image: `5c10a5dbdb2d0c8e257c26935fc83b64242c7a0f0ab892531d1727e84c872c74`
- initramfs: `a78faca197f3825b33b9c7614ebb25b89363491e74c7c868e64c8275caa7895c`

The decisive markers were:

```text
EBPFOS_SPLIT_DISPATCH_PASS publish_frontier=16386 synchronized_frontier=16389 bytes=18350272 lineage_prog=3 lineage_map=3 reader_prog=4 reader_map=4 writer_prog=5 writer_map=5 e4_unchanged=1
EBPFOS_SPLIT_REPAIR_PASS pre_fault_frontier=16389 writer_ahead_frontier=16391 repaired_frontier=16391 bytes=18350368 pending_sequence=16391 pending_size=96 pending_digest=700f484047698be5 lineage_prog=3 lineage_map=3 reader_prog=4 reader_map=4 writer_prog=5 writer_map=5 validation=EREMOTEIO exactly_once=1 e4_unchanged=1
EBPFOS_TEST_PASS
```

All earlier signed admission, recovery, provider-verifier, split-pair
publication, exact state-import, and independent-dispatch markers also remained
green.  GitHub exposed no check runs, commit-status contexts, or branch PRs for
either code revision at inspection time.  The claim therefore rests on the
retained Will KVM evidence, not on nonexistent hosted CI.

## Next gate

Retire the retained E4 lineage only after the split reader and writer are
synchronized and repair-capable.  Prove that direct acquire, invocation, and
state access through the retired predecessor fail, that the signed split graph
continues to serve and repair calls, and that retirement cannot be replayed or
used to amplify either role's authority.
