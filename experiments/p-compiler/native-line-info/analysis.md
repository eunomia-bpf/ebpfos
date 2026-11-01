# BTF line records require an emitted instruction boundary

## Question

Can the upstream BPF emitter retain native-assembly address liveness without
creating duplicate BTF line offsets for its zero-byte compiler instructions?

## Setup

The published v5 frame/transfer producer passed its focused host and native/JIT
execution controls. IMAGE's sole full continuation then completed retained-input
binding and reached production export. The first actual batch rejected
`__free_event` before instruction verification: both verified and trusted loads
returned -22 for `line_info[17].insn_off:18`, equal to the preceding offset.
The guest launched normally and returned its export failure. The controller's
`transport failed` label does not establish transport loss. The original
failure is retained under `results/rung1-minimal/native49-frame-memory/`.

TEST's controlled comparison used the exact same retained `load.bc`, target,
CPU, object, stack-size and pool-namespace options. The earlier producer emits
increasing line offsets; v5 emits adjacent records at byte 144/instruction 18.
The first has zero line/column; the next carries the actual source location.
This attributes the metadata regression to the v5 producer transition, rather
than to source replay, image identity or a new verifier restriction.

V5's zero-byte `NATIVESEQ_LIVE` marker must survive register allocation so hidden
native result reloads cannot overwrite their address. It is intentionally not a
removable meta-instruction. BTF's existing `beginInstruction` skipped meta and
frame-setup instructions, but still treated this compiler-only marker as an
emitted instruction and could record its label at the next instruction's offset.

The existing upstream BTF emitter now also skips non-inline-assembly machine
instructions whose descriptor has zero size. Such instructions have no emitted
BPF boundary. Inline assembly retains its existing handling because its bytes
need not follow its descriptor size. The marker's allocation semantics and
zero-byte assembler behavior remain intact. No metadata byte rewriting,
post-emission deduplication, verifier relaxation, function exception or native
fallback is added.

The existing stack-contract unit is extended with a small C branch using
inlined memory assembly and a strictly increasing BTF-line-offset assertion.
It reuses the existing BTF extension reader and retains alignments 2/8/32.
No unit item or parallel metadata parser is added. The small C fixture fails on
v5. An automatic reduction of the actual input also retained the failure; the
unit uses the simpler C reproducer. Both diagnostic inputs stay in the lane's
sole build directory.

The actual original body is re-emitted with v6 using the same options as TEST's
comparison. Its executable sections are byte-identical to v5 and its BTF line
offsets are strictly increasing. The existing production exporter loads and
exports that repaired object in the unchanged Native49 KVM image, host CPU and
2048 MiB. Available memory met the repository requirement. The body is not
invoked. [config.json](config.json) records the producers, input, commands,
guest and raw output. No whole Source compilation or preparation is replayed.

## Results

| Check | Result | Raw evidence |
|---|---|---|
| V5 actual full-export body | Verified and trusted loads reject -22 for duplicate line offset 18 | `results/rung1-minimal/native49-frame-memory/first-export-load-failure.json` |
| TEST same-input prior/v5 comparison | Prior metadata is increasing; v5 duplicates byte 144 | `results/test-20261101T041304Z/` |
| Minimal C regression on v5 | Existing unit fails its line-offset assertion | `results/asm/native-line-info-v5-unit.log` |
| V6 exact actual input | Increasing line offsets; executable bytes unchanged | `results/asm/native-line-info-v6/actual-metadata.json` |
| V6 related host modules | Pass, including frame/address and line-info controls | `results/asm/native-line-info-v6-unit.log` |
| V6 actual body, real Native49 KVM | Trusted load/export succeeds after ordinary verifier -13; load/JIT/export errors are zero | `results/asm/native-line-info-v6-kvm/` |

The focused load/export command completes in 4.9017 seconds overall. This is not
a boot timing or a comparison against v5 runtime. [results.csv](results.csv)
retains the verdicts and timings. The earlier full-run -22 remains raw and is
not relabelled as an ordinary trusted fallback.

## Limits

This proves successful metadata acceptance and JIT export for the retained
failing body, not execution of that kernel function. The related host controls
retain the packaged high-byte address separation and local-frame contracts;
this follow-up does not rerun or extend the earlier high-byte KVM execution
claim. No repaired whole-rung A/B result or startup-GDT execution is inferred.
IMAGE owns cancellation/resume, complete export aggregation, linking and B.

## Conclusion

BTF records now follow emitted instruction boundaries while compiler-only
liveness remains effective. The focused regression and exact failing-body KVM
load/export pass. The new immutable v6 producer is handed to IMAGE for the
existing retained-input continuation; full-rung boot remains pending.
