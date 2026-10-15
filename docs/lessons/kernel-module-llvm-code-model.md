# Native LLVM entries need the kernel module code model

SC's [status-dispatch diagnostic CSV](../../experiments/sc-static-calls/SCHEDULER-CHECKED-STATUS-20261015-diagnostics.csv)
and raw `results/sc-checked-status-20261015/` retain two real KVM module-load
failures: default LLVM output uses relocation 42 (`GOTPCRELX`), then a static
small-model retry overflows `R_X86_64_32`. Marking native symbols `dso_local`
and selecting static relocation with the kernel code model fixes those loads.
The final emitter also preserves IBT, external return-thunk and retpoline
settings; earlier objtool warnings are retained as diagnostics, not successful
mitigation validation. `kvm-error/module-build.log.gz` and the emitted object
retain the completed build. The final three-entry KVM differential succeeds.

These are native L1 build requirements, not changes to BPF verification or
permission to change kernel text. Borrow the actual kernel configuration and
headers, inspect relocations/objtool output, and keep failed loads distinct
from verifier rejection. The product transformation stays in C++/LLVM; the
Python runner only builds and records the existing class PoC.
