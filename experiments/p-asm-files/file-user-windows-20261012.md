# File STAC/CLAC, 2026-10-12

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Typed STAC/CLAC token through normal and exception CFG cleanup; shared exact unprefixed opcode check | Original admission pending WK. `__get_user_1` and `__put_user_4` now lift; the latter reaches BPF codegen. | One family: 1,024 separate-native/L1 KVM pairs, zero AC/scalar/data differences; 512 cases per cleanup exit. |

LLVM 18.1.3 produced the tested object through ordinary O2, inlining the file
body: 95 processed instructions, 466 JIT bytes, one subprogram. Native Linux
7.1.8 #13 and fixture-free L1 #12 used matching configurations. Final producer
replay emitted the identical executed ELF. All 21 file and 13 inline host
controls pass, including prefix and fault-cleanup refusals; they are diagnostics.

`__get_user_1` codegen still rejects its aggregate return. WK reports
`_copy_from_user` compiled but not checked: its unsized destination fails the
global BTF prototype. Checked user-address consumption remains open. This
family accesses no user memory and grants no address authority; arithmetic
flags follow the helper's C ABI.

Evidence: raw `results/p-file-user-windows-20261012/`, retained as
`results/p-file-user-windows-20261012.tar.gz`, and adjacent
[CSV](file-user-windows-20261012.csv). Initial prefix admission and test-harness
failures remain raw; corrected expected-digest checks reuse the same guest pair.
