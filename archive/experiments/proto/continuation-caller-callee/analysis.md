# Separate child steps preserve the caller's source state

Raw attempts are `results/proto-continuation-caller-callee-20261012-01/`,
`results/proto-continuation-caller-callee-20261012-02/` and
`results/proto-continuation-caller-callee-20261012-03/`. Frozen C++ compiler,
controller and diagnostic sources, shared cut, selected IR, objects, complete
read/call streams, commands and guest/verifier logs remain compressed. Scratch
is archived and read back before removal, after push. The first controller was
launched before its `native_call` observer was connected: linking fails and
no guest runs. The next two attempts build and run both guests successfully.
The inherited unused-main warning and nonfatal libbpf token diagnostic remain raw.

This follows the [changing-ceiling question](../archive/loops/continuation-changing-ceiling/README.md).
The earlier [option matcher](../archive/loops/option-match-verified-steps/README.md) inlined
both real helpers. The active-helper replacement tests did not lower suspended
Linux calls into separate steps. Historical selection remains
`parse_option_str`, WK rank 19 with 12,263 recorded compiled callers in
`wk-20261011T175901Z`. Canonical IR is read in place; only this root and its
two real callees are extracted. No whole-image run or product admission gain.

Actual identities: Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ with the
libbpf C API and canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM with
four CPUs and 1 GiB. Both executed attempts report Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0, October 3. Image SHA-256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock-verifier diagnostic image predates the newer typed-store
and global-argument extension image. No kernel, verifier or budget change.

The compiler captures pointer/integer arguments and integer return bits in
step records, preserving the original `strlen`/`strncmp` bodies. Each call
site initializes its child record once, stores arguments and branches to a
polling block. Pending child status takes a backedge; completion reconstructs
the original return type and continues the caller. Unexpected child status
returns a protocol error rather than a source result. The existing generic
backedge cut spills caller SSA values across both source and polling loops.
Compiler-generated failure returns are restored as status returns after that
cut's source-result translation. That failure branch is verifier-checked but
not exercised here; it is the next concrete question.

Each child's address is derived afresh from the caller's bounded argument in
initialization, polling and completion blocks. It is not spilled as an integer
and later used as memory authority. Layout is resolved after caller spills:
240 caller bytes, then 80 `strlen` bytes at offset 240 and 192 `strncmp` bytes
at offset 320, total 512. The inlined control uses 360 bytes. All four original
source loops are cut: the caller retains two source loops plus two polling
loops; each separate child has one source loop. These are compiled control-flow
steps, not a verifier/JIT/interpreter fork or bytecode rewriting.

Attempt two exposed a recurring visibility trap. Cloning inherited ELF
`GLOBAL HIDDEN` for both child steps, while emitted BTF said global. Libbpf's
restricted-visibility handling marks such functions static for verification.
Loads and 4,413 source comparisons pass, but the logs have no named independent
child successes. The report assertion stops before claiming that boundary.
The C++ repair sets the generated clones to external/default visibility.
Attempt three's logs independently validate caller, both children, observers
and the sixteen-call group. Nullable memory bounds are 512/80/192 bytes for
caller/length/comparison, with no allowance increase. Original native helper
interfaces are unchanged. Actual BTF interfaces and ELF visibility are extracted.

| Form | Work, hidden children | Work, public children | Loaded slots | JIT bytes | Record bytes |
|---|---:|---:|---:|---:|---:|
| Inlined, one | 497 | 497 | 324 | 1,823 | 360 |
| Separate, one | 653 | 633 | 463 | 2,595 | 512 |
| Separate, sixteen | 724 | 704 | 526 | 2,880 | 512 |

Limits stay 1,000,000. Final total/peak states are 36/36, 41/41 and 49/49.
Sizes come from `bpf_prog_info`, work/states from full logs. Visibility repair
changes no executable section or case/read/call stream. Shared caller, child
and observer bodies are also byte-identical between separate one/sixteen;
the group adds its own 504-byte body. Source/diagnostic storage is 21,576 bytes
in every form; the fixed 1,024-byte frame area makes this no measured allocation
saving. Every source/group step has zero local stack; the byte reader has eight.
No cycle or load-time benefit is measured.

Each executed attempt compares fresh original/observed native Linux on 1,471
inputs with three compiled forms. Final 4,413 comparisons preserve results,
both arrays, 1,104,111 ordered reads and 60,516 source-call argument tuples.
The caller-context run has identical 4,413 rows and complete streams; together
8,826 comparisons preserve 2,208,222 reads and 121,032 call tuples. These are
measured fixture comparisons, not independent verification in the earlier run.

Each final separate form initializes 20,172 children: 1,451 `strlen` and
18,721 `strncmp` calls. Length performs 84,872 steps with 83,421 pending;
comparison performs 79,060 with 60,339 pending. Every `strncmp` argument count
matches the single native `strlen` result, and every advancing list offset
matches the native call sequence. Case 153, list `abc,abc,ab` / option `abc,ab`,
compares at offsets 0 then 8 with saved length 6 and returns false. This checks
caller values across real child suspension, not just final Boolean equality.

Inlined and separate single forms each yield 271,233 times; the sixteen-call
form yields 16,623. Case 262 preserves 32,767 reads through 24,572 single
pending returns, including 8,191 length and 8,190 comparison yields. Pending
parent results remain `0xdeadbeef`; completed/invalid parent re-entry controls
pass. NULL option is tested only with two source-valid empty lists. Byte reads
and call arguments use diagnostic stock helpers/maps; typed direct string
memory, lifetime, faults, CPU/context retention and a fully compiled runtime
remain open. Native code still invokes resumes. Finite matching inputs do not
prove arbitrary callers, recursion or corrupted child records.
