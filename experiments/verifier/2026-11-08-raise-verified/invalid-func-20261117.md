# 222 rows: a call immediate that is not a helper id

Census 917, full-log classification. **222 loads, all `-22` (EINVAL)**:

```
36: (bf) r0 = r9            ; R0=trusted_ptr_request(id=5)
37: (85) call unknown#1072
invalid func unknown#1072
```

## What the number is

`check_helper_call` (`verifier.c:15542`) asks
`bpf_get_helper_proto(env, insn->imm, &fn)`; that returns `-ERANGE` when
`func_id < 0 || func_id >= __BPF_FUNC_MAX_ID` (`:14714`). The ids here are
**976, 1072, 2048, 2832** etc. - far above `__BPF_FUNC_MAX_ID` (about 230) -
so they are not helper ids at all. 39 distinct ids over 222 rows.

`func_id_name()` prints `unknown` for such a value, which is why the message
reads `invalid func unknown#1072` rather than naming anything.

## What it is

A `call` instruction whose immediate is a **pseudo-call displacement the
lowering failed to resolve**. The 448-row `call unknown#0` /
`bpf_unspec#0` family (`unspec-call-20261117.md`) is the same failure with
immediate 0: `asm_inline(ALTERNATIVE("call __sw_hweight64", "popcntq ..."))`
lowers to a `call` with no BTF callee. Here the immediate is a leftover
offset instead of 0.

Both are one lowering gap: **a `call` emitted without a resolved target**.
390 + 215 = 605 rows, plus the 217 recursion rows that need the same
call-lowering work.

## Not a verifier change

The verifier is right to refuse an id outside its table. The fix is in
`tools/componentizer/whole_kernel/bpf_codegen.cpp`: resolve the `asm goto`
block's callee, or emit `popcnt` as an instruction. Needs a native-set
rebuild, so it follows the image, not precedes it.
