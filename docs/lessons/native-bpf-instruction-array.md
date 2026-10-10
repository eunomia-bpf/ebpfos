# A native loader must use the eBPF instruction member

The bootstrap BTF prototype initially addressed `prog->insns` while binding
ELF call relocations. Clang 18 rejected initializing `struct bpf_insn *`
from that member's `struct sock_filter *` with
`-Werror=incompatible-pointer-types`. No guest ran in that attempt.

`struct bpf_prog` exposes both instruction formats: `insns` for classic
socket-filter instructions and `insnsi` for eBPF. Both instruction formats
occupy eight bytes, so copying raw bytes through the former member had worked
in an earlier constant-return probe. That does not make its typed fields
appropriate for binding eBPF calls. The corrected native carrier copies into
`insnsi` and uses its `src_reg` and `imm` fields for the normal kfunc relocation.

This is a native prototype loader mistake, not a compiler or verifier failure.
Use the format's actual union member rather than casting away the diagnostic.
The failed build is retained at
`results/px3-bootstrap-btf-kfunc-20261010-01/build.log.gz`; the source is
[the boot probe](../../experiments/proto/bootstrap-btf-kfunc/probe.c).
