# A component call was modeled as an exact forwarding wrapper

A caller's entry arguments and final result need not match the arguments and result of a callee inside it. Treating every component call as an exact tail wrapper rejects valid source computations or risks losing the caller's work before and after the call.

## What happened

The October 29 A2 publication check found the same distinction missing from
byte-memory argument metadata. The producer emitted `arg:nonnull` without
marking that requirement as compiler-generated. A later read-only pass then
used it as an original source precondition, so three repeated-pass controls
failed to converge. The producer now records the existing inferred-contract
attribute; the source/compiler distinction survives instruction-reader and
byte-writer preparation. The repair changes no executable instruction or
LLVM nonnull assumption. The controls and original failures remain under
`results/aotlink-a2/contract-origin-*.log` and `make-test-repaired.log`.

On 2026-09-19 [0645f35a](https://github.com/eunomia-bpf/ebpfos/commit/0645f35a66b2a10d31c1a39538d032fd7f22002e) expanded the old source-component generator beyond tail-only imports. It linked the original scalar caller IR with a typed call shim so the caller could add seven to the provider's result instead of returning that result directly. This was a limited stateless, one-import path, still requiring exact forwarded arguments and equal caller/provider return types.

[06f54039](https://github.com/eunomia-bpf/ebpfos/commit/06f5403909289978b856e16816bd894a2a7b12b6), the same day, made the wrong-target negative use that generated caller too and required no output after ENOENT. The retained [whole guest log](https://github.com/eunomia-bpf/ebpfos/blob/06f5403909289978b856e16816bd894a2a7b12b6/results/component-nontail-call-kvm-20260919/stdout.log) reports input/provider/caller values 35/42/49 and 100/108/115, state 10 and invalid-target ENOENT. The [runner](https://github.com/eunomia-bpf/ebpfos/blob/06f5403909289978b856e16816bd894a2a7b12b6/tests/component-call-execution/run-kvm.sh) selects four-vCPU KVM; the guest identifies dirty Linux `7.1.8-gf0b1527827ee` #12 with the old component nucleus and native runtime calls. Its `verifier=ADMITTED jit=EXECUTED` marker is bounded evidence for that fixture, not unchanged-stock or full compiled Linux closure credit. This workstream read the retained output and reran nothing.

On 2026-09-24 [8d13be4b](https://github.com/eunomia-bpf/ebpfos/commit/8d13be4b31f955219802b5d0aefb66161c41ac58) removed the exact argument-forwarding restriction for the non-tail path. Its caller computes `arg + 2`, passes that and i32 constant 7, and adds one after the call. The shim now distinguishes the caller's eight-byte input from the provider's sixteen-byte input. It still rejects a wrong provider argument type. [edd4c6ef](https://github.com/eunomia-bpf/ebpfos/commit/edd4c6ef552579ca8f62d2128462f907230e7987) then removed the requirement that the enclosing caller and provider have equal return types: the provider returns i32, and the original caller zero-extends it to i64 before adding one. The added host mock and BPF code-generation fixtures are not a reported KVM rerun of either new case.

## Root cause

The initial special case confused a forwarding wrapper's shape with a general source call contract. Matching the call instruction to the provider's actual ABI is necessary; demanding that the enclosing function use the same inputs and final return type is not. The source patches establish these overly narrow checks and the separate input sizes. [Argument repair](https://github.com/eunomia-bpf/ebpfos/commit/8d13be4b31f955219802b5d0aefb66161c41ac58), [result repair](https://github.com/eunomia-bpf/ebpfos/commit/edd4c6ef552579ca8f62d2128462f907230e7987).

## Options and trade-offs

Restricting support to proved tail forwarders is simple and honest if reported as a limitation, but excludes ordinary Linux computations. Replacing a general caller with such a wrapper loses source work. Keeping its real IR and checking the actual callee ABI costs compiler/linker effort while preserving computed arguments, narrowing/extension and post-call control flow; a genuinely mismatched call must still refuse. The historical shim adds copying and runtime-call work, with no measured timing gain. A host mock isolates value transport but cannot prove the stock verifier accepts the actual closure or that error cleanup preserves source effects. [Scoped generator repairs](https://github.com/eunomia-bpf/ebpfos/commit/0645f35a66b2a10d31c1a39538d032fd7f22002e), [argument and result controls](https://github.com/eunomia-bpf/ebpfos/commit/edd4c6ef552579ca8f62d2128462f907230e7987).

Today's [Compilation/P2/P4 and typed calls](../../docs/design.md) retains source caller/callee data flow in generic C++ passes and real compiled callees. Ordinary direct or publication-bound calls can preserve it without the retired Python generator, copied frame or native executor portal. Full effects, resource lifetimes and contexts still require their own analysis and stock admission; these scalar fixtures do not establish them.

## Decision and rule location

The old generator retained the scalar caller continuation and separated its ABI from the provider's; that route is retired. [Design Loading and linking and P4](../../docs/design.md) owns actual compatible callees and source behavior, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns faithful compiler work and honest scope. **Open:** complete compiled calls with their real effects and contexts; the September scalar fixture is not that closure.

## Notice it early

Use a caller that computes an operand, passes a constant of another declared width, branches after a call and extends a narrower result. Inspect the actual call operands and callee type independently of the enclosing signature. Compare final values and failed-call effects; use the same generated caller for the negative control, as the [September repair](https://github.com/eunomia-bpf/ebpfos/commit/06f5403909289978b856e16816bd894a2a7b12b6) did.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [retaining producer effects](dropped-out-parameter-effects.md), [call contract lost in later passes](component-call-contract-loss.md), [live resources across continuations](continuation-live-resource-transport.md).


The October15 [optional nominal input comparison/CSVs](../../experiments/v-verifier/OPTIONAL-NOMINAL-INPUTS-20261015.md) distinguishes mandatory source dereferences from caller non-NULL facts. The former can demand memory but cannot seed proof. Preserve checked source annotations and both existing ebpfos.inferred.nonnull and ebpfos.closed.image.nonnull facts; otherwise the ordinary nullable interface requires a checked failure path. A host control caught overlooking the first attribute. Guarded/proven inputs add0 checks; the unknown input adds1. Its terminal needs the actual matching-image KOperation bindings before checked-use lowering; no new operation is introduced. Raw results/v-optional-object-inputs-20261015/ retains failed/final controls.


The October15 [forwarded-input comparison/CSVs](../../experiments/v-verifier/FORWARDED-OPTIONAL-INPUTS-20261015.md) applies the same distinction to concrete nominal forwarders: a consumer's required object does not prove the original input non-NULL. Share source fact handling with ordinary object writers and expose the same interface to the common diagnostic caller. Existing checked memory preconditions remain intact; a host expectation that one should become optional was wrong.78 ordinary/early controls pass. The34-original scoped comparison advances1, admits0, loses0;44 additional checks cost152 static BPF slots, while runtime cycles remain unmeasured. Raw results/v-forwarded-optional-object-inputs-20261015/ retains failed/final controls and KVM evidence.

## Native object demand across an intervening call, October15

The [scheduler ownership class/CSVs](../../experiments/v-verifier/NATIVE-OBJECT-DEMAND-20261015.md) admits `__cond_resched_lock` after a mandatory object access on every normally returning path is allowed to follow an earlier call. That demand supplies no non-NULL fact. Only a compiler-marked inferred read interface may be refined to a matching native-object precondition; explicit source annotations and writable-buffer roles remain intact. All actual callers still prove type and lifetime.83 host controls per pipeline include the retained-marker and explicit-annotation counterexample.

## Checked formal tags retain source layout, October15

The [typed container read comparison/CSVs](../../experiments/v-verifier/TYPED-CONTAINER-READS-20261015.md) recovers one VMA regression in45 paired functions. Treating every formal annotation as a missing source layout hid a closed scalar-read slice. Recognize only the checked trusted/untrusted/nullable/nonnull vocabulary on the exact matching physical formal and signature; it describes layout, never loaded-value trust, allocation extent or lifetime. Ordinary in-record reads remain direct;13 controls retain stores, pointer loads, branches, escaped values and atomic reads.
