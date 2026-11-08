# Generated native registration on the pinned cut

The pinned 9acfc86b3 BusyBox cohort has 981 executed functions. The frozen
Clang/LLVM 18.1.3 cut compiled 756 BPF objects. The kernel experiment starts
with that pinned source and changes only `kernel/ebpfos/imports-generated.c`;
the branch gitlink may also contain unrelated later L1 work. Both guests had
four vCPUs, 2 GiB, KVM, and the stock verifier. The rebuilt image SHA-256 is
`e7659344d26ec33a5dafb086a40dde378ede2658934ab44245fec015f5b0186e`.

| Same emitted BPF objects | Original image | COMMON registration image |
| --- | ---: | ---: |
| Compiled | 756 | 756 |
| Stock admitted | 21 | 21 |
| Clean composed and exercised | 19 | 20 |
| First native-kfunc permission failure | 250 | 221 |
| First typed-container-offset failure | 115 | 115 |
| Distinct-kfunc-call limit | 16 | 16 |
| KOperation permission failure | 3 | 3 |

The exact image contains 168 generated tracing-import IDs: 164 selected native
functions and four BTF-typed raw-spinlock context wrappers. A host libbpf BTF
check found every ID to be a FUNC with a FUNC_PROTO and nonempty name. Source
registrations that map to the tracing hook already supply 89 entries, including
the atomic service and atomic-byte sets registered for both RAW_TRACEPOINT and
TRACING. Their hooks coincide upstream. Adding 168 would make 257, beyond the
unchanged 256-entry bound. The COMMON hook has 77 entries and none shares an
ID with this generated set, giving 245 after registration. Its existing filter
restricts the generated imports to non-sleepable EBPFOS tracing components.

The 29 changed rows consist of 26 generated lock-wrapper calls and three
eligible native calls. All now reach later stock-verifier diagnostics: trusted
or referenced pointer requirements in 28 and a scalar pointer argument in
one. The admitted function names are identical between guests. The composed
count varied from 19 to 20; a prior run on the original image also exercised
20, so this is not evidence of a composition gain from registration. The
remaining first permission rows are dominated by 134 mutable-pointer effect
contracts and 65 pointer-return lifetime contracts. Registering those as
plain calls would hide effects from the verifier. Arena compat provides
isolation, not verification.

Raw guest loads, verifier logs, composition transcript and per-root report are
in `results/u-tagged-fixed-20261006.tar.gz` and
`results/u-common-registration-20261006.tar.gz`; the boot trace and ID
diagnosis are in `results/u-kfunc-initcall-20261006.tar.gz`. No verifier limit
was changed.
