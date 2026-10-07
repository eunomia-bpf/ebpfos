# User-memory compiler attempt, 2026-10-07

**This is not a completed closure pilot.** `_copy_from_user` and
`check_zeroed_user` pass original LLVM dependency selection but fail compiler
lowering before stock admission or KVM execution. Zero new functions are
admitted and zero paired cases run. This follows the
[RCU read-side attempt](TYPE-CLOSURE-RCU-READ-SIDE.md); the earlier
[adjusted-view offset repair](TYPE-CLOSURE-DYNPTR-ACCESS.md) is completed.

## Original bodies and retained failure

The source group has two LLVM bodies, no source global storage dependency
and twelve assembly sites. The compiler now reports all twelve unsupported
sites, with the original function, operands, constraints and fault edges.
Seven occur in `check_zeroed_user`: runtime user-address-limit materialization,
STAC, LFENCE, two faulting `movq` loads with `callbr` fixup successors, and
two CLAC paths. Five occur in `_copy_from_user`: the same runtime address-limit
record, pointer clipping, STAC, the REP/alternative copy statement with its
exception table, and CLAC.

Native original-IR emission confirms actual `runtime_ptr_USER_PTR_MAX`,
`.altinstructions`, `.altinstr_replacement` and `__ex_table` sections, plus a
live alternative-section relocation to `rep_movs_alternative`. That callee
is not in the LLVM C-call graph. Its pinned assembly source retains byte,
word and string-copy paths with their distinct fault fixups. The committed
[P-ASM census](../p-asm-files/CENSUS.md) independently identifies its 113-byte
image body; decoding is not compilation or admission.

Native emission also introduces a `memset` libcall from the original LLVM
zero-fill intrinsic. This is distinct from the assembly callee. The existing
C++ `ebpfos-memory-loops` pass, including U's dynamic memset support in
`f3043d3f`, lowers the uncopied-tail zeroing to a visible byte loop.
Native code generation after that generic intrinsic lowering has only
`rep_movs_alternative` unresolved. All twelve assembly texts and constraint
pairs remain identical. This clears the intrinsic libcall issue; it does
not clear the user-access or machine-callee obligations. No product memory
loop code is changed by this step.

## Why no execution result is claimed

Compiler lowering still needs the actual runtime address-limit record,
alternative selection, access-state instructions, user-pointer faulting
access contracts, exception/fixup branches and the assembly callee body.
A plain pointer cast, ordinary load or whole-buffer native copy wrapper
would not preserve those properties. The faulting accesses require the
single-instruction KOperation/proof representation and compiled fault handling
described in the [user-copy design](../../docs/idioms/user-copies.md).

Linux's uncopied count, retained copied prefix and tail zeroing remain source
semantics. A stock helper that returns `-EFAULT` and zeros the entire buffer
after a partial fault is not an equivalent general replacement. Valid-only
inputs would not discharge the retained fault paths. No error path, SMAP
operation, section record, alternative or callee is dropped here.

There is no admitted eBPF driver or owner-export input construction, no
native kernel-mode oracle execution and no valid/cross-page/fault comparison.
Native objects are diagnostics only. This is a compiler failure, not a stock
verifier rejection; class (a)/(b)/(c) counts are not remeasured. V remains
**23 admitted/running source functions, eight traced and 42,048 paired cases**.
RCU and user-memory closure coverage both remain zero.

## Reproduction and raw evidence

```sh
python3 experiments/v-verifier/run-type-contract-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --out results/v-user-memory-loops-closure-20261007 \
  --build .build/v-contract-closures --fixture user-memory
```

Linux source: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`; LLVM 18.1.3;
source IR SHA
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
frozen BTF SHA
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.

| Raw archive | SHA-256 | Checked payloads |
| --- | --- | ---: |
| `results/v-user-memory-closure-20261007.tar.gz` | `5358e703d7d197e40238aed4eb5b4c47fe8857bad59b555eee9a9fb9f05ded06` | 26 |
| `results/v-user-memory-loops-closure-20261007.tar.gz` | `f14be2e98e51d06108d113299aa485b002123fb3c73d8fd2bf42408debd300c2` | 37 |

Every compressed payload was read back and compared. Commands and return
codes, source IR, all compiler failures, native disassembly/symbols/sections,
original assembly source, intrinsic-loop IR, retention accounting and tool
sources are preserved under these untracked archives. There is no new
verifier/kernel change or claim of all-eBPF boot.

## Unsigned pointer-clamp lowering retry

The C++ LLVM pass
[`user_pointer_clamp.cpp`](../../tools/componentizer/idioms/user_pointer_clamp.cpp)
lifts a two-instruction x86 `cmp`/`cmova` sequence by its LLVM constraints and
MC opcodes. It compares the original 64-bit address and limit as unsigned
words and retains the original pointer on equality or below the limit;
otherwise it returns the limit's bits. It supports pointer and integer
operands without selecting a Linux function by name. Result width, address
space, register ties, condition code and clobbers must match the lifted form.

This is scalar arithmetic lowering. The emitted pointer-bit conversions and
select reproduce the source assembly result; they supply no `MEM_USER`,
kernel-object authority, fault suppression or memory-access permission.
Memory-clobber/side-effect forms, other address spaces, signed comparisons,
other conditions, reversed operands and extra instructions remain untouched.

The complete original `_copy_from_user`/`check_zeroed_user` source selection
is rerun through the production section interpreter, then the clamp pass
and MC. Exactly the `_copy_from_user` clamp lowers. **Eleven unsupported
assembly sites remain**, and compilation still stops before BPF output.
Original MC dependency collection now records the alternative's
`_copy_from_user -> rep_movs_alternative` edge; native emission agrees.
Intrinsic-loop code generation still leaves that callee unresolved.

Host checks compare original assembly, lowered IR and the unsigned scalar
formula on **263,588 pointer/word cases with zero differences**, including
equality, high-bit addresses and limit boundaries. Four operand/result type
combinations generate BPF; nine unsupported controls remain assembly and the
pass is idempotent. No returned address is dereferenced in these diagnostics.
They prove neither user transfers nor fault recovery and add no admission
or KVM cases. RCU and user-memory pilots remain incomplete.

Raw evidence is in `results/v-user-memory-clamp-closure-20261007/` and
`results/v-user-pointer-clamp-tests-20261007/` (or their matching archives),
including source/section/clamped IR, commands, compiler failures, original
assembly dependencies, native diagnostics, BPF diagnostic object and host
comparison output. Reproduction uses the same closure runner with
`--fixture user-memory`; the host test is
`tools/componentizer/idioms/test_user_pointer_clamp.py`.
