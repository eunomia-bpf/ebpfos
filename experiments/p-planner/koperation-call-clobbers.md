# BPF KOperation call clobbers (2026-10-03)

`emitKoperation` embeds a BPF call in LLVM inline assembly. A no-argument
KOperation previously declared only its `r0` result and memory side effect.
BPF calls overwrite `r1` through `r5`; LLVM could therefore keep a live
argument in `r1` across the call. The stock verifier rejected `pid_vnr` with
`R1 !read_ok`. The compiler now declares those five register clobbers.
LLVM saves the live value before emitting the call; the bytecode is not
rewritten after codegen.

| Matching-image set | Selected | BPF objects | Stock verifier admissions |
| --- | ---: | ---: | ---: |
| Prior complete set | 1,021 | 163 | 41 |
| With no-argument call clobbers | 1,021 | 163 | 42 |

`pid_vnr` changes from verifier rejection to admission. No function loses
BPF compilation or verifier admission. The `count` function remains admitted;
its generic `__get_user` import must be present in the matching machine pass.
An initial comparison accidentally pinned an older machine pass, causing a
spurious `count` codegen failure; the final rerun uses the prior set's exact
machine pass and machine-table source. Its generated machine table has the
same SHA-256 as the prior set:
`1b3fa20dc09f463e6184c8e9244e0db109f18415e5a2c4bb9ed505ed4cf5c3d8`.

Both sets use Clang/LLVM 18.1.3, the same LTO IR, and Linux 7.1.8 image
SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
The result is from real four-vCPU KVM guests running that image with the
stock verifier. Raw coverage and console output:
`results/p-kop-clobber-20261003/full-corrected/`. Prior coverage:
`results/m2-busybox-byte-write-20261003/full/coverage.tsv`.
These are standalone load probes, not composed BusyBox execution. The
pipe-write slice still has preflight blockers; its one admitted root is
`rw_verify_area`.
