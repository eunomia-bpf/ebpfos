# An incremental image can retain an earlier test-context layout

The typed-memory source gained three context fields just after its object was
built; the image still had a 32-byte context and rejected offset 40. Rebuilding
the same output directory produced the intended 56-byte context and exposed the
next write-check failure. Raw: `results/proto-typed-memory-gap-20261010/` old BTF
dump/build and `results/proto-typed-memory-gap-sysfs-20261010/` corrected KVM logs.
The compiled BTF layout, not current source text, explains a context-access verdict.
