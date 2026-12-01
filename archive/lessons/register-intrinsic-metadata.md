# A register intrinsic's metadata spelling crashed the backend

A fixture that looks like valid textual LLVM IR can still supply the wrong operand structure to target instruction selection. A register-name string needs the intrinsic's metadata-node form; merely naming the right register is insufficient.

## What happened

On 2026-10-03 [973a1d47](https://github.com/eunomia-bpf/ebpfos/commit/973a1d47) added a native differential for the exact Linux `ALTERNATIVE` hweight64 expansion. Its initial `llvm.read_register.i64(metadata !"rsp")` spelling crashed LLVM 18's `Select_READ_REGISTER`, with `MDString::getString` called on a null node. The corrected operand was `metadata !{!"rsp"}` for both read and write intrinsics. The commit records compiling the original software-fallback assembly and lowered `ctpop`, then comparing 200,000 random inputs on the host. The retained fixture is [the test at that commit](https://github.com/eunomia-bpf/ebpfos/blob/973a1d47/tools/componentizer/imports/test_machine_lower.py); no separate raw results path is identified there, and this is neither KVM execution nor stock BPF admission.

## Root cause

The commit identifies the missing metadata node around the string. Inference: an IR-level check alone did not exercise the target backend's operand-shape assumption.

## Options and trade-offs

Using the proper intrinsic structure costs little and preserves the native comparison's register semantics. Replacing the original arm with another handwritten popcount avoids the crash but weakens evidence that the exact source assembly was translated faithfully. Running both arms through actual instruction selection costs build time and catches this observed defect. A stock BPF load remains a separate obligation; neither LLVM verification nor a native comparison establishes it. Performance of the eventual BPF lowering also needs separate measurement.

## Decision and rule location

The historical fixture adopted the node form. Today's [compiler architecture and Verification](../../docs/design.md) require LLVM passes and faithful source behavior; [CONTRIBUTING.md](../../CONTRIBUTING.md) distinguishes host diagnostics from execution evidence. The retired import recognizer is not a current product route.

## Notice it early

Compile a new intrinsic fixture through the backend that will execute its reference arm. Compare its operand structure with real compiler-emitted IR, and retain backend crashes separately from semantic mismatches.
