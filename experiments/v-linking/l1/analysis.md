# L1: entry-replacement bpf_link

## Question

Can one entry-replacement `bpf_link` publish Native, verified and trusted
programs over the existing journal, with multi-target create, update, detach
and pin, while removing the ioctl interface?

## Setup

The recorded x86-64 KVM runs used kernel
`76d86bdc9dd778db004f5b45515bfdbeb5e7f248`, parent implementation
`b0a337a6fa6516a1ed0f495ba55ffe8194bc1f5b`, Clang/LLVM/LLD 18.1.3 and pahole
1.31. Source, image, SDK and modules were retained under
`/workspaces/v-inputs/l1`; raw output was recorded under `results/v-l1`.
Each final guest case used two entry targets, one link and five staged Native
programs. The [configuration](config.json) does not record RAM or vCPU counts;
they are not reconstructed here. This report uses the existing [CSV](results.csv)
and evidence; it adds no execution or census.

## Results

| Existing CSV run | KVM assertions | Targets / links | Result |
|---|---:|---:|---|
| `final/reserved` | 200 | 2 / 1 | Pass |
| `final/ftrace` | 287 | 2 / 1 | Pass |
| `final/mixed` | 287 | 2 / 1 | Pass |
| `final/trusted` | 300 | 2 / 1 | Pass |
| `make-test-pointer` | 1,554 host; 346 compiler | — | Pass; 5 host skips, 48 guest deselections, 201 unsupported compiler cases |

Reserved entries and leased ftrace entry NOPs use the same journal batch,
including mixed sets. Create, expected-version update, detach and pin operate
through program and link fds. Cold preparation refuses conflicting tracing,
filters and probes; detach restores the original text. Stack checks govern
retirement. Native ABI checks and trusted pointer results use the same link
interface. The ioctl journal interface is removed.

## Limits

These are source-built fixtures, not whole-image execution. Native bodies
remain staged exceptions; trusted loading supplies no verifier safety proof.
WK W2 owns whole-image publication and its function counts. General layout
migration is outside L1.

The CSV retains two kernel compile failures, the initial trusted pointer ABI
rejection and SDK/module preparation failures. The SDK header-install stderr
was overwritten by a later build, as the CSV explicitly records; this report
cannot supply that lost log. Final success does not erase those failures.

## Conclusion

The recorded KVM transactions establish L1's journal-backed entry-link
operations for the tested reserved, ftrace and mixed entries. The implementation
is merged and its recorded `make test` passed; no whole-kernel verification
claim follows from these fixtures.
