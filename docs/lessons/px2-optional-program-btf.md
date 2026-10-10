# Optional BTF fallback changes what a load measures

Typed-memory wrappers printed BTF `EINVAL`, then loaded without program BTF.
Trusted/untrusted-labelled reads consequently used caller-context checks;
the writer lacked usable function ownership and rejected. Evidence:
`results/proto-typed-memory-gap-sysfs-20261010/` all six ELF cases.
Trade-off: libbpf's optional-BTF fallback can preserve ordinary execution, but
such a success does not test BTF-global argument contracts or field ownership.
The prototype report records that scope instead of counting new root admissions.
