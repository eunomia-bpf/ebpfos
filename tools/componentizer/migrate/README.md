# BTF migration compiler

`version_pass.cpp` reads old/new BTF through libbpf and applies an LLVM module
pass to emit a native `gm_migrate_generated` function as bitcode. LLVM's native
backend produces executable code. Generated headers contain layout constants
and a function declaration, with no generated C implementation.

```sh
sh tools/componentizer/migrate/build-version-pass.sh .build/m3-cpp-port/version-pass
.build/m3-cpp-port/version-pass --old-btf OLD.btf --new-btf NEW.btf \
  --old-type TYPE --new-type TYPE --elf MATCHING-IMAGE \
  --out .build/layout.h --llvm-out .build/migration.bc
llc -filetype=obj .build/migration.bc -o .build/migration.o
python3 tools/componentizer/migrate/test_version_pass.py .build/m3-cpp-port/version-pass
```

This policy handles added byte-aligned fields: unchanged named fields are copied
and additions are zeroed. Removed/changed types, overlapping members, bitfields,
unknown extents and duplicate names require a migration policy and are rejected.
Runtime null, length and overlap checks leave the destination unchanged on
failure. Source and destination allocations must be valid in the calling G
transaction; this function does not establish lifetime or graph ownership.
`--component-manifest` binds the old layout hash to one discovered object type.
`--observe-field` and `--owner-type` emit optional layout data for diagnostics.
The current command targets the host's native pointer ABI for the quiesce
fixture; cross-architecture native lowering needs the matching target ABI.

`add_btf_field.c` changes a BTF schema through libbpf. `version_provider.bpf.c`
is a static diagnostic accessor compiled against emitted layout constants,
using G's shared arena fixture definitions. It is not a translated kernel
method. Arena compat provides isolation, not verification of the exported graph.
`run-pipe-version-kvm.sh` uses the existing G quiesce, relayout, publication and
rollback path in a four-vCPU KVM guest. See `experiments/m3-components/CPP-PORT.md`
for versions, compiler identities, measured results and limits. Python report
renderers consume result JSON and logs; they do not produce executable code.
