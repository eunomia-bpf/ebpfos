# Genuine JIT relocations, end to end

The frozen image could be placed but not entered: its helper call, arena base and
map immediates are addresses the compiler guest resolved, and nothing recorded
where they were. The kernel now records them where it writes them, the compiler
exports them as artifact version 3, and the placement rebinds them. This is the
run that shows the whole path on real output rather than a fixture.

## Reproduce

```sh
# a kernel carrying the recorder (no codegen change)
make -C kernel O=../.build/kernel-x86_64-jitreloc -j12 bzImage
./scripts/build-upstream-jit-compiler.sh kernel /tmp/ebpfos-jit-compiler

# the kfunc/object ids must come from the vmlinux that will boot
BT=kernel/tools/bpf/bpftool/bpftool
btf=$($BT btf dump file .build/kernel-x86_64-jitreloc/vmlinux format raw)
K=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_rdonly_cast\047"{gsub(/[][]/,"",$1);print $1}')
O=$(printf '%s\n' "$btf" | awk '$2=="STRUCT"&&$3=="\047backing_dev_info\047"{gsub(/[][]/,"",$1);print $1}' | head -1)
python3 tests/upstream-jit-relocations/make_request.py \
    --kfunc-btf-id "$K" --object-btf-id "$O" --output /tmp/jitreloc-req
scripts/run-upstream-jit-compiler-kvm.sh .build/kernel-x86_64-jitreloc \
    /tmp/ebpfos-jit-compiler /tmp/jitreloc-req results/<new-dir>
```

The request is deliberately small. Its point is not coverage of BusyBox but that
the relocation table comes from a real verifier and a real JIT, on four KVM
vCPUs, through the production compiler service.

## Measured

`results/upstream-jit-relocations-kvm-20260919-v6`,
`EBPFOS_UPSTREAM_JIT_COMPILER_KVM_PASS`, artifact 630 bytes, `relocs=2`:

```
arena_base   offset 16  width 8  value 0xffffc90000015000   (prologue movabs r12)
helper_call  offset 42  width 4  value 0xffffffff812ad8b0   (bpf_ktime_get_ns)
```

Both are exactly what the JIT emitted for this program: the arena base it
materialised and the helper it called. The map immediate and the `bpf_rdonly_cast`
call produce no record because the verifier resolves them before the JIT emits
any operand for them, which is the correct outcome and not an omission.

Placing that artifact:

* with no bindings, the placed bytes are **byte-identical** to the JIT's output
  and the placement is not enterable;
* with both values bound, the arena immediate is rewritten to the supplied
  address and the helper displacement is recomputed for the new site
  (`210` at base `0xffffffff90800028`), and the placement becomes enterable.

## What this does not establish

The full BusyBox request cannot be exported against this kernel: its kfunc BTF
ids are bound to the vmlinux the successor image was built against, and the gate
refuses a mismatch before spending a boot. Exporting it needs the image
regenerated against the kernel that carries the recorder. Nothing here enters the
placed code either: entering it needs a consumer that supplies real addresses for
the values the compiler guest resolved.
