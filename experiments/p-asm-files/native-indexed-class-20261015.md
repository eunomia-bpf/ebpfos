# Indexed native checked-call class

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Build/replace the indexed L1 guard through the generic native relinker; retain all84 generated exports | 0 scheduler bodies; diagnostic loads2→2, lost0 | 256/256 native/BPF comparisons;7/7 guard controls;272/272 full prototype graphs unchanged |
| Matching native ABI | 0 | Loaded JIT retains E8 directly to original `int_sqrt`;38.75–40ns/call including body |

SC’s [index](../sc-static-calls/CHECKED-INDEX-20261015.md) now runs against P’s actual native callable catalog:21,559 indexed starts,15,610 callable members,345,536 allocated bytes. `--checked-dispatch` uses the configured kernel compiler and source-local three-file guard/header set; it replaces an existing guard archive member and links exactly one guard. No verifier, limit, type-comparison or failure-policy change.

The existing class PoC uses a separate native-only oracle boot and two BPF copies. At8 calls, the adjusted median is **126.25ns/call** in both checked copies, versus the [older linear reference](native-checked-class-20261015-cost.csv)’s727–768µs. Eleven retained trials follow four warmups; empty-loop and zero-count baselines are subtracted. Costs include the native body and call-site work; boundary-only overhead is not isolated. Loaded caller machine code matches the earlier copies except relocated CALL displacements.

Image `.build/p-native-binding-bulk-20261014/indexed-dispatch/ready`, SHA`da7d73a02ca5538c0e2dd308736b5a3c1ab1430a9a6846b9b7826495b9f5e66d`; [matching definition](native-indexed-class-20261015.def). Four-vCPU/1GiB KVM, historical Linux7.1.8#6 base, LLVM18, kernel guard5b36c7cb7. This272-ID class image retains the prior61 dispatch/23 reference exports and9 refusals. It is not WK’s5,807-entry image. Common-image provider composition, scheduler admission, safe component abort and in-place scheduler execution remain pending; no module/full-image batch ran.

[Counts](native-indexed-class-20261015-counts.csv), [comparisons](native-indexed-class-20261015-differential.csv), [cost](native-indexed-class-20261015-cost.csv), [samples](native-indexed-class-20261015-samples.csv), [guards](native-indexed-class-20261015-guards.csv), [JIT](native-indexed-class-20261015-jit.csv), [loaded-code comparison](native-indexed-class-20261015-loaded-code.csv), [controls](native-indexed-class-20261015-controls.csv). Raw: `results/p-native-indexed-class-20261015/`. It retains missing-relative-header and refused O0 prototype attempts; the complete tool snapshot and recorded default `llc` command produce the final image. Canonical IR/BTF/images remain borrowed in place; modified provider IR is reused from the preceding compressed class evidence.
