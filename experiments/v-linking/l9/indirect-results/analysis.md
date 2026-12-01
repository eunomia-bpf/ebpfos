# Caller holders after readonly-table devirtualization

## Question

Can the existing component reader recover a Native caller's result dependency when its original call operand is loaded from a readonly function-pointer table?

## Setup

The fixture calls a public noinline identity function through a static const table and adds 30. Native Clang devirtualizes the table load, substitutes the incoming argument and removes the call. The actual kernel-built caller contains the addition and no getter call; the public getter still has its ordinary tracing entry. The previous direct-call reader therefore lacks the caller dependency even though entry replacement is available.

The shared `copiedNativeResult` analysis now retains call targets from both the original body and the temporary body already simplified by upstream LLVM. Constant-table loads can become direct calls in that temporary body. Raw edges remain even if simplification removes a call. Void-return callers are analyzed for their indirect edges too. Self references in a temporary clone map back to the original function before that clone is erased. The existing reader consumes these targets through its configured-unit caller graph; no separate table evaluator or binding pipeline is introduced.

The existing host test adds readonly-table behavior inside its scalar cases, preserving its registered cases. It exercises direct and intervening void-return callers, shared-header unit separation, and the previous scalar/callback/argument cases. TEST reproduced the new table-case failure with the retained reader for the earlier direct-return commit. That was a source/reader mismatch, not a failure of the committed direct-return behavior. The current reader passes the focused test under the shared Makefile lock.

KVM uses the same owner-free operations fixture and retained Linux 7.1.8 #62 guest. Original dependency analysis receives the matching configured C input before Native optimization. The positive selected Source input uses the ordinary configured Clang optimization, which devirtualizes its table load before component extraction. This preserves the changed getter call and allows the existing component compiler to package the caller with its private getter. The focused transaction publishes that caller through its existing table and function mappings. It does not publish the whole set of caller ancestors.

The source and module commands, Native disassembly, reader build command and positive Source IR are retained under `results/autobind-l9/indirect-results/`. Prepared inputs are under `/workspaces/link-inputs/indirect-results/`, with the positive image under `optimized/`. Reader preparation freezes the committed entry header; unrelated reservation edits are excluded. Compiler and linker are Ubuntu Clang/LLD 18.1.3; module storage BTF uses the retained repository-patched pahole v1.31. The retained context-entry producer matches this guest.

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Actual Native caller | Table dispatch and getter call disappear; the original addition remains | `native-machine.log` |
| Retained direct-call reader against the pending table case | Missing caller dependency, as TEST reported | `results/test-20261031T195107Z/host-failures/` |
| Current original-input analysis | Focused table, void-caller, header and previous result-copy checks pass | `current-reader-unit.log` |
| Raw unoptimized Source, caller-only KVM attempt | Normal verification rejects the table call; trusted fallback loads but the observed value is wrong | `kvm.log`, `kvm/image/run/controller.stderr.gz` |
| Complete shared-member preparation attempt | Reaches an existing x86 `current_task` assembly lowering failure in ioctl holders | Input `all-holders-image/component-1/component-0.codegen.log` |
| Optimized Source, focused caller-holder KVM | Caller and private getter verify, return 337 while selected and 37 after rollback; the other method stays 49 | `optimized-kvm.log`, positive guest receipt |
| Mapping and identity | Table/code views restore, original table address and Native bytes remain intact, module unload succeeds | `optimized-kvm/image/run/` check extracts |

The current-reader host run completes in 7.97 seconds and the positive KVM run in 9.05 seconds. No full suite or coverage command was run by this workstream.

## Limits

This extends caller discovery for indirect calls resolved by the existing local LLVM simplification. It does not resolve arbitrary mutable tables or derive every interprocedural optimization fact. The raw Source failure remains evidence: binding its named table to Native storage does not by itself provide the private selected getter. No blind copy of named Native constants or change to runtime storage identity was made.

The complete shared-member preparation uses the existing `changed_members` selection and includes every discovered holder. It fails before publication on `movq %gs:current_task, r0` in ioctl holders. Stock llc's ambiguous failure is recorded as a pipeline error; this report does not promote it to a declared native exception. The successful KVM transaction is narrower and does not establish complete shared-member replacement. No verifier assertion is weakened to obtain that result.

The guest is retained, not a clean build of current kernel HEAD. Existing entry adapters and the previously recorded current direct-entry interface mismatch remain; this does not prove the final whole-system call-path condition. No NOP padding, reserved entry, owner hook or runtime dispatcher is added by this change. Reused-work origin inheritance, mutable holders and complete graph release remain open. L5 follows L9.

## Conclusion

Readonly-table devirtualization now contributes to the same original-input caller-holder graph as direct calls. Focused discovery and verified KVM caller publication with rollback pass. Complete shared-member publication retains the separate storage and backend limits above.
