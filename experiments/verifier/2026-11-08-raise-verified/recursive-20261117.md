# 217 `recursive call` rows: a real source recursion, so lowering must inline

Census 917, full-log classification. **217 rows, all `-22` (EINVAL)**, refused
by `check_cfg`'s call-graph coloring (verifier.c:6140): a subprogram that
reaches itself is a back-edge, and BPF programs may not have one.

| Caller -> callee | Rows |
|---|---:|
| `__nla_validate_parse()` -> itself | 58 |
| `btf_field_ranges()` -> itself | 14 |
| `native_pointer_word()` -> itself | 9 |
| `replace()` -> itself | 8 |

## The source really recurs

`lib/nlattr.c:512` calls `__nla_validate_parse(nla_data(nla), ...)` from
inside `validate_nla`, which `__nla_validate_parse` calls at `:109`; the
recursion is bounded by `depth >= MAX_POLICY_RECURSION_DEPTH` at `:611`. A
compiled function that keeps the source's own call shape is therefore a
back-edge, and no verifier relaxation can accept it: the eBPF ISA's call
instruction has no return-address stack for the JIT to unwind more than
`MAX_CALL_FRAMES` deep, and `check_cfg` enforces acyclicity before that even
matters.

## Two ways out, both in lowering

1. **Inline** the recursive call to its bound. The source's own depth guard
   fixes the count, so the expansion is finite; `MAX_POLICY_RECURSION_DEPTH`
   decisions on the compiled side.
2. **A loop.** Lower the recursion to the source's own bounded forward jump,
   which the verifier tracks as states rather than a call edge.

Neither is a verifier change, and either needs a Native image. This family is
therefore grouped with the lowering gaps: 390 `bpf_unspec#0`, 215
`invalid func unknown#N`, and these 217 = 822 rows that one call-lowering
change would have to address together.
