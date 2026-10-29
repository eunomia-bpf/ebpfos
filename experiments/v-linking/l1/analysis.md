L1 is merged and passes make test and real KVM transactions. Inactive ftrace entry NOPs and compiler-reserved entries use the same journal batch, including mixed sets. Cold ownership refuses conflicting tracing, filter changes and probes; detach restores the original text and releases that ownership. Native, verified and trusted program objects share create/update/detach/pin, with native ABI checks and stack-checked retirement. Trusted pointer results carry no verifier proof. The lane CSV records the successful final runs, the earlier trusted-pointer load failure and its fix, two kernel compile failures and the preparation failures. The final standard suite passes 1,554 host tests and 346 lit tests, with five skips, 48 guest deselections and 201 unsupported lit cases explicit. These are source-built fixtures, not whole-image execution or new Linux verification claims. WK W2 owns whole-image publication. Raw output remains under results/v-l1 until this milestone extract is pushed; reusable source, images, SDK and modules are under /workspaces/v-inputs/l1.

The question was whether one entry-replacement bpf_link could publish Native,
verified and trusted versions through the existing journal, including reserved
and ftrace sites, while supporting update, detach and pin without retaining the
ioctl interface.

The setup used the source-built x86-64 KVM image and modules in
`/workspaces/v-inputs/l1`, kernel `76d86bdc9dd778db004f5b45515bfdbeb5e7f248`,
Clang/LLVM/LLD 18.1.3 and pahole 1.31. The fixtures use two entry targets and five
staged Native programs per final run. The saved [configuration](config.json)
and [CSV](results.csv) describe these historical runs; no new guest or census
was executed for this report. The configuration does not record guest RAM or
vCPU counts, so this report assigns neither retrospectively.

| Final KVM case | Targets | Staged Native programs | Assertions | Result |
|---|---:|---:|---:|---|
| Reserved entries | 2 | 5 | 200 | Pass |
| Ftrace entries | 2 | 5 | 287 | Pass |
| Mixed entries | 2 | 5 | 287 | Pass |
| Trusted arm | 2 | 5 | 300 | Pass |
| Final make test | — | — | 1,554 host; 346 compiler | Pass; 5 host skips, 48 guest deselections, 201 unsupported compiler cases |

The limits are fixture scope, Native source trust and trusted-program load
without a verifier safety proof. The initial trusted pointer ABI rejection,
SDK/module preparation errors and failed builds remain in the CSV; the final
success does not erase them. Whole-image publication and Linux-function tier
counts belong to WK W2. The conclusion is that L1's entry-link interface is
implemented and exercised in KVM; it establishes no whole-kernel verification
or general layout-migration result.
