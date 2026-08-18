# Independent split dispatch result

Date: 2026-08-18

## Scope and claim

This slice moves foreground file calls off the retained E4 implementation and
onto the independently signed role providers.  A read executes the reader
program, while an append executes the writer program and synchronously replays
the exact committed delta through the reader before reopening the route.  Two
append/read rounds, including a second append after a read-only route-sequence
gap, leave the two private provider maps byte-identical while the E4 lineage
map remains unchanged.

The runtime invariant is deliberately weaker than equating provider state with
the total call sequence.  If `s` is the route sequence and `fr` and `fw` are
the reader and writer state frontiers, an open split route requires:

```text
publish_frontier <= fr = fw <= s
alpha(reader, fr) = alpha(writer, fw)
```

The writer's canonical commit is the append linearization point because the
provider map cannot roll back.  If shadow replay fails after that point, the
kernel records the exact pending delta, retains the writer-ahead frontier,
closes the route, and reports the already committed append exactly once rather
than inviting an unsafe writer retry.

This result proves the normal synchronized path only.  It does not yet inject
a deterministic shadow-replay failure, rebuild the reader, or prove that a
failed repair remains closed.  The retained failure record is therefore a
fail-closed implementation boundary, not a reader-fault-tolerance claim.

## Revisions

- eBPFOS: `c6e13569993eda391c83ed182a6d318f7fee586e`
- ebpfos-linux: `588433d89428a4d3f0d5411354cfc6add60f0848`
- Branches: `whole-os-composition` and `ebpfos/v7.1.8`
- Both Will worktrees matched their origin revisions and were clean for the
  committed run.

## Validation

Before commit, the focused component generator completed 47 tests, the
offline admission-loader mutant gate passed, the admission shell gate passed,
the fault-test kernel compiled, and strict `checkpatch.pl` reported zero
errors, warnings, or checks across 189 changed kernel lines.  The upgraded
dirty preflight `split-dispatch-preflight-20260818d` completed with exit code
`0` after its two-round oracle exercised a read-only sequence gap.

After the kernel and parent code commits were pushed and Will was aligned to
the exact clean revisions, the canonical gate was rerun as:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-dispatch-committed-20260818a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-seal-20260818a kvm-test
```

Raw evidence is retained on Will at:

```text
/home/will/workspace/ebpfos/results/split-dispatch-committed-20260818a
```

The result recorded `completed`, exit code `0`, parent and kernel
`dirty: false`, and Linux release `7.1.8-g588433d89428`.  Artifact digests:

- kernel image: `ef2fbc38d76b507f553c51b9c36ccd86030f035805ded55f55db517caa3c06fa`
- initramfs: `edf2b4602c89533754b9db08c815690149a53aa9621a9670dee078dacec0d193`

The decisive markers were:

```text
EBPFOS_SPLIT_PAIR_PUBLISH_PASS implementation=5 reader=7 writer=8 grants=4,5 epoch=3 frontier=16386 lineage_prog=3 lineage_map=3 bytes=18350272 swapped=EPROTOTYPE reuse=EALREADY
EBPFOS_SPLIT_STATE_IMPORT_PASS frontier=16386 bytes=18350080 reader_prog=4 reader_map=4 writer_prog=5 writer_map=5 exact=1
EBPFOS_SPLIT_DISPATCH_PASS publish_frontier=16386 synchronized_frontier=16389 bytes=18350272 lineage_prog=3 lineage_map=3 reader_prog=4 reader_map=4 writer_prog=5 writer_map=5 e4_unchanged=1
EBPFOS_TEST_PASS
```

The reader and writer program IDs and map IDs remained distinct.  Direct map
inspection matched both provider states at frontier 16,389 and proved that the
retained E4 map did not advance.  All earlier signed admission, recovery,
provider-verifier, split-pair publication, and exact state-import markers also
remained green.

GitHub exposed no check runs, commit-status contexts, or branch PRs for either
code revision at inspection time.  The claim therefore rests on the retained
Will KVM evidence, not on nonexistent hosted CI.

## Next gate

Inject one deterministic reader shadow-replay failure after the writer commit,
prove that the route closes with an exact writer-ahead record, rebuild and
validate the reader from the authoritative writer image without rerunning the
writer, and reopen only after the two state frontiers match.  A separate fault
must prove that an invalid repair remains closed.
