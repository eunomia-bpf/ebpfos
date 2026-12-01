# An eliminated formal left a hole beside split-record arguments

A source record can occupy several physical arguments while an ordinary neighboring formal is optimized away. Requiring every physical slot to retain a live debug binding then prevents recovery of the complete prototype; guessing the missing slot would risk changing pointer or linking contracts. The [split-record control](../../experiments/v-verifier/FRAGMENT-ABI-20261010.md) shows why executable uses, exact types and surviving source-order bindings must establish that correspondence together.

## What happened

On 2026-10-10, [f8027272](https://github.com/eunomia-bpf/ebpfos/commit/f8027272b62348aaa915b8e76cdf780de4e21d36) recovered unused ordinary formals from undef/poison debug bindings only when they have no executable uses, exact source/physical types and a complete source-ordered mapping anchored by surviving bindings. Extraction also preserved logical source signatures and projected physical declaration types. The [report](../../experiments/v-verifier/FRAGMENT-ABI-20261010.md) and [CSV](../../experiments/v-verifier/FRAGMENT-ABI-20261010.csv) retain raw `results/v-fragment-abi-20261010/`, archived as `results/v-fragment-abi-20261010.tar.gz`; [27d508e5](https://github.com/eunomia-bpf/ebpfos/commit/27d508e56e4373327e60ac6cceb7e09dc0b45b3d) records its verified archive identity.

Only `ioperm_get` was selected from WK's `035509` prepared image. Its scoped physical prototype became four inputs instead of an unsupported whole-record STRUCT description; no Linux load or admission delta was measured. Host controls compared 1,024 pairs, retained executable sections for the ABI pass alone, checked repeat stability, unused first/middle/last/multiple slots and an unused pointer's original type. Six missing/constant/live/reordered/partial/annotated controls remained unresolved. Compatible extracted units linked with one state definition; equal physical types did not allow an incompatible logical record to link. These are the [report's diagnostic results](../../experiments/v-verifier/FRAGMENT-ABI-20261010.md), not independent Linux execution.

The successful LLVM 18.1.3/BPF v3 control starts from the native frontend's actual split ABI: 4,096 separate native/BPF KVM pairs matched six words, with 4,094 distinct returns; three exports verified independently with 61 processed instructions. Native canonical Linux and test-run-enabled Linux 7.1.8 #108 booted separately. The earlier direct-BPF frontend retained an aggregate array, so it never exercised the intended split-record rule and rejected STRUCT. Raw also retains failed serialization expectations, a dropped declaration signature and a missing libbpf build include; final bitcode/object exactly reproduced the executed inputs. [Report and identities](../../experiments/v-verifier/FRAGMENT-ABI-20261010.md).

## Root cause

Optimization removed the ordinary formal's executable use without removing its physical slot. The former completeness check rejected a gap even when the retained undef binding and neighboring record fragments supplied an exact correspondence. The [type recovery and extraction patch](https://github.com/eunomia-bpf/ebpfos/commit/f8027272b62348aaa915b8e76cdf780de4e21d36) exposes both defects: recovery needed the whole argument mapping, and extracted declarations needed both logical and physical descriptions. The failed direct-BPF control further shows that a similar source fixture need not produce the Linux frontend's ABI.

## Options and trade-offs

- **Reject every missing live binding:** conservative and cheap, but leaves valid unchanged Linux prototypes unsupported; no stock-check weakening is needed to improve the metadata correspondence.
- **Infer types from slot position or physical width alone:** easy and possibly smaller metadata, but equal scalar widths cannot establish logical records, annotations or pointer contracts. The incompatible-record and six unresolved controls reject that shortcut.
- **Recover only a complete, anchored mapping:** the implemented choice keeps source bits and pointer types unchanged, preserves logical linking types, and repairs physical descriptions before stock global checking. It costs metadata analysis and extraction maintenance; unchanged executable sections establish no runtime speedup. It fits [design P2–P4 and per-function units](../../docs/design.md#compilation).
- **Rewrite the fixture for the direct BPF frontend:** can avoid the aggregate error while changing the ABI under study. The successful control instead used the native frontend's actual ABI; this extra orchestration effort gave relevant bounded evidence without claiming `ioperm_get` admission.

## Decision and rule location

The recovery is in [value_debug.h](https://github.com/eunomia-bpf/ebpfos/blob/f8027272/tools/componentizer/component_link/value_debug.h), declaration preservation in [batch_units.cpp](https://github.com/eunomia-bpf/ebpfos/blob/f8027272/tools/componentizer/whole_kernel/batch_units.cpp), and the contract in [unions-bitfields.md](../history/idioms/unions-bitfields.md). [Design.md](../../docs/design.md#verification) and [CONTRIBUTING.md](../../CONTRIBUTING.md) retain static checking and faithful source compilation. WK gain remains pending; pointer-provenance work remains held in the cited report.

## Notice it early

Compare the actual frontend's physical arguments with source parameters before running a differential. Include unused ordinary formals around a genuinely split record and inspect extracted declarations as well as definitions. Keep missing, live, reordered and annotated cases unresolved until their mapping is proven. This proposed early check follows the [host and KVM controls](../../experiments/v-verifier/FRAGMENT-ABI-20261010.md).

## Related lessons

[Scalarized integer records](scalarized-integer-record-arguments.md), [annotation exclusions](record-shortcut-lost-annotation-exclusions.md), [whole-variable fragments](debug-fragment-whole-variable.md), [recovered parameter consistency](recovered-parameter-node-consistency.md), and [unchanged parameter descriptions](return-abi-versus-parameter-type-facts.md).

W4 exposed the opposite case in a complete prepared source transaction: IPO
removed a constant scalar slot entirely, while the private helper retained its
source prototype in BTF. The native-frame check correctly refused the different
incoming stack area before any entry was published. The source extractor now
uses direct frontend argument bindings for the private physical prototype and
retains the original source signature separately. Address escapes, ambiguous
bindings and removed explicitly annotated contracts remain unsupported; unused
unannotated pointer formals can be removed with their scalar neighbors. Native entry
prototypes are unchanged. The original regression compared instruction bodies
and refused extraction with the private layout at a native entry. EXTRACT
now leaves that ABI decision to the compiler and native linker: extraction
uses the census's shared physical-parameter descriptions, retains the logical
source prototype and preserves the actual argument slots and instructions.
Its entry control compares those bodies instead of treating a source cut as
native invocation permission. Raw W4 failure:
`results/wk-w4-paths-02/linked/owner.stderr.gz`.
