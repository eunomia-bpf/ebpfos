# Whole-kernel BPF call-ABI audit (2026-10-02)

The original matching-image census labels 399 functions `bpf_call_abi`
(396 vmlinux, three efivarfs). These are compiler failures, so no guest load
was attempted for them. The generic audit read every retained `codegen.log`
and separated the first compiler diagnostic from the presence of an ABI
diagnostic later in the same log.

| First compiler diagnostic | Functions |
| --- | ---: |
| `stack arguments are not supported` | 352 |
| `too many arguments` | 38 |
| unsupported `memset` or `memmove` built-in | 8 |
| unsupported signed division | 1 |

Of the 352 first stack-argument errors, 331 name the selected function and
21 name another function in its direct-call closure. The reported signatures
have 6–11 parameters; 182 have six. Across all 399 logs, 375 contain a
stack-argument error somewhere and 24 contain only a `too many arguments`
error. The latter can arise at a call site even when the function named by
the first error has five or fewer parameters.

The nine built-in/division rows were labeled `bpf_call_abi` because the
original classifier searches all compiler output and gives ABI phrases
priority over earlier diagnostics. The published 399-row count therefore
means “contains an ABI phrase,” not “ABI was always the first compiler
error.” This audit corrects that interpretation without changing the
original compiler or verifier outcomes. The 331 selected-root signature
failures need a generic defined-function ABI lowering before those roots can
reach BPF object emission; its effect on verifier admission is unknown.

Raw per-function diagnostics:
`results/m2-global-call-abi-20261002/call-abi.tsv`. Source logs:
`results/m2-whole-kernel-20261001/{vmlinux,fs__efivarfs__efivarfs}/work/`.
Reproduce with `tools/componentizer/whole_kernel/audit_call_abi.py`.
Arena compat isolation is not verification; this audit did not run new guest
loads or claim live component execution.
