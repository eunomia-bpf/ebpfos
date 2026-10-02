# Same-IR reference frontier (2026-10-02)

The corrected whole-kernel census has 441 first missing-BTF symbols that are
functions defined in the same Clang 18.1.3 linked IR unit: 437 in vmlinux
and four in two configured modules. The generic IR audit now follows direct
calls from each selected root and distinguishes a callback address embedded
in a global initializer from a function address passed directly by an
instruction. The 441 cases divide as follows:

| Reachable IR use of the first missing function | Functions |
| --- | ---: |
| Address in referenced global only | 321 |
| Direct function-address operand only | 111 |
| Both | 6 |
| No use found in the root's direct-call closure | 3 |
| **Total** | **441** |

The 321 table-only cases include address comparisons and stores; replacing
their native tables with BPF copies would change pointer identity. The 111
direct-only cases include callbacks passed to other functions. They need a
different import/compile-in decision from table identity. The six mixed
cases need both paths. The three unmatched cases all first fail on
`bpf_arena_alloc_pages`; absence from this direct-call audit is not proof
that the copied definition is dead, because indirect calls and other roots
are outside its scope.

In vmlinux, 327 roots reference 228 distinct global symbols whose
initializers contain their first missing callback. All 228 have an ELF
symbol in the exact guest image, but only three have BTF VAR records;
**225 cannot be imported simply as BTF variables**. This is a symbol and
BTF availability result, not a lifetime or type-safety proof. The two
module-local tables were excluded from that vmlinux lookup. The BusyBox
four-case audit is unchanged: three native table address comparisons and
one address store.

`global_ref_audit.cpp` emits a direct-call-closure view with `--transitive`
and records the function containing each use. `native_global_btf.py` accepts
`--column parent_global` to inspect its output against the exact guest
vmlinux. The legacy direct-root audit and BTF inventory reproduce their
previous output byte for byte. Raw tables and the compiled audit tool are
under `results/m2-global-ref-20261002/`. These are host analyses of the
retained matching-image KVM loader failures in
`results/m2-whole-kernel-20261001/`; no new BPF object was submitted or
admitted in this step. Arena compat provides isolation, not verification.
Synthetic-entry admission would not demonstrate live component execution.
