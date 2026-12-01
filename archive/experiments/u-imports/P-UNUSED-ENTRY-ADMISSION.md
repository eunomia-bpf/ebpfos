# Unused-pointer callback admission (2026-10-02)

P's third codegen object, `fs/bad_inode.c_bad_file_ops`, defines
`bad_file_open(struct inode *, struct file *)` from unchanged kernel C. Its
same-build P IR returns `-EIO` and uses neither pointer input. The generic
`unused_pointer_entry.py` checks that every input is a pointer with no SSA use
before generating a diagnostic `SEC("syscall")` entry that calls the original
function with null pointers. This preserves this callback's result for every
input; it does not create a native file-route `open` frame.

The wrapper was compiled with Clang 18.1.3 (`-target bpf -fshort-wchar -O0`),
linked to P's `pre-abi.ll.gz`, and lowered with LLVM 18.1.3 `llc -mcpu=v3`.
The BPF object has a call relocation to the separate `bad_file_open`
subprogram, no unresolved symbols, and the subprogram's `.text` bytes match
P's earlier codegen object exactly. Raw source, object, and comparison bytes:
`results/u-imports-unused-entry-20261002/`.

A real four-vCPU, 2-GiB KVM guest ran Linux
`7.1.8-00213-gf22125085ecf`, built with GCC 13.3.0. The existing Workstream F
libbpf loader submitted `ops_provider` to the stock verifier; its log reports
`processed 7 insns` and `LOAD_RESULT 0`. The object BTF failed optional load
with `-22`; libbpf then loaded the program without that BTF. Raw console:
`results/u-imports-unused-entry-20261002/guest.log`. This makes three of
P's 37 codegen objects with a diagnostic verifier-admitted entry. No program
was executed or attached to a native route; no takeover or runtime `D_L`
reduction is claimed. Arena compat is isolation, not verification.
