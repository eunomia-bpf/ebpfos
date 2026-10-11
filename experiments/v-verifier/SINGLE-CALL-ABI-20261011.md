# Single-call memory ABI

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Inline a bound wide-memory helper with exactly one use even when it exceeds the compiler's 128-instruction size cutoff. Preserve the full body and interface; shared/address-taken helpers retain the cutoff. | Pending WK's next containing run. Scoped `check_kfunc_call` now compiles; no Linux load claimed. | 8,192 separate native/eBPF KVM pairs, zero differences across six outputs; three globals independently verified, 977 instructions processed. |

WK `052645Z` still rejects the core caller's six-pointer `check_special_kfunc` call. Its complete 367-instruction body has one direct use and no assembly. Baseline code generation fails; the candidate emits a 1,054,016-byte object. Eighteen host controls preserve original interfaces, source effects/declarations, binding exclusions, recursion checks and complete volatile accesses. No pointer/write contract, per-CPU rule or verifier budget changes.

The existing generic memory control repeats its five-cell effects eight times: 267 helper instructions, one call, 48 inlined volatile stores, including aliased-cell cases. Native Linux executes the original helper separately. Canonical inputs stay in place; LLVM 18.1.3, stock BPF Linux #108, four vCPUs, unchanged limits. This representative comparison does not execute the Linux checker.

New WK readback: 16,029 compiled / 2,948 admitted / 2,729 closure-complete, with zero losses against `020934Z`; combined compiler/loader/image changes have no isolated rule credit. All four earlier V regression repairs remain admitted. The new rule and previous sysctl rule are absent from that compiler snapshot; their admission deltas remain pending. Pointer-provenance work stays held.

[Key CSV](SINGLE-CALL-ABI-20261011.csv), [8,192 paired observations](SINGLE-CALL-ABI-20261011.cases.csv). Raw `results/v-single-call-abi-20261011/`, compressed as `results/v-single-call-abi-20261011.tar.gz`: frozen compiler/plugins, scoped input/stage logs, host controls, executed artifacts and complete guest/verifier logs. WK is the sole whole-image batch.
