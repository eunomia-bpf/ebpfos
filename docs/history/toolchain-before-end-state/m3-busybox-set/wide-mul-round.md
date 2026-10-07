# Signed wide multiplication comparison: matching-image BusyBox round

The unchanged `vruntime_eligible` IR has an `i128` multiply of two
sign-extended `i64` values, used only by a signed comparison with a
sign-extended `i64` limit. LLVM 18's BPF backend stopped on `__multi3` and
reported `only small returns supported`. The generic IR rule computes the
exact signed product's high and low words using 64-bit partial products,
then compares those words. It changes neither kernel source nor verifier
policy. The rule handles `<`, `<=`, `>` and `>=` for this type pattern.

`test-wide-mul.sh` compiled the transformed functions on x86 and compared
all four predicates with native `__int128` arithmetic on 343 edge triples
and 100,000 seeded triples. Every result matched. The unchanged extracted
kernel function passed LLVM IR verification and BPF assembly/object emission.

Both census arms used the 1,021 exact-name BusyBox execution set, the same
Clang/LLVM 18.1.3 linked IR and guest image, same import pairs and generated
KOperation table, and committed pass revision `595d8769`. Image SHA-256:
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
The only difference was `--lower-wide-mul-compare`. Each arm completed two
real four-vCPU KVM loader batches (`F_GUEST_END` and QEMU exit 0 in all four).

| Arm | BPF objects / 1,021 | Stock-verifier admissions / 1,021 |
| --- | ---: | ---: |
| Control | 101 | 12 |
| Wide multiply comparison lowering | 102 | 12 |

The sole changed row is `vruntime_eligible`: codegen failure → BPF ELF →
`verifier_invalid_access`. The synthetic entry passes null as `cfs_rq`, and
the stock verifier rejects its first `*(u64 *)(r1 + 40)` dereference with
`R1 invalid mem access 'scalar'`. Thus the compiler blocker is fixed but no
new function is admitted. The 12 previously admitted rows did not regress.
Synthetic entry admission is not live component execution; arena compat
isolation is not verification.

Raw host test, both coverage tables, compiler logs, objects, and guest logs
are in `results/m3-busybox-wide-20261002.tar.gz` (176,748,651 bytes,
3,589 entries). The archive was read back and checked for the two coverage
tables, the host result, and both lowered guest logs before the uncompressed
directory was removed. Incremental cost: 87 generic LLVM pass lines and
12 compiler-driver lines; zero effects, arch headers, kernel changes, or
target-specific lowering rules.
