# Original filesystem parameter tables

This internal KVM diagnostic uses `runtime.link.api.Session` or the single
`python3 tools/rt.py session` command. Run
`python3 -B -m runtime.process.mount_parameters_check --help` for its build and
input arguments. It accepts two normal native-build generations, each built
from complete unchanged ramfs and shmem C units against the actual SDK image.
The versions import the original parameter arrays before optimization.

The workload pins itself to each of four CPUs and repeats ten mount cases eight
times: ramfs modes, ignored ramfs options, invalid modes, tmpfs ownership and
size/inode limits, invalid tmpfs options and sizes, and the noswap flag. Every
successful mount also checks a file write/read and hard-link inode identity.
Stock kprobes count entries in the four selected replacement bodies. The driver
checks the original phase, both generations, both restorations and calls after
provider removal against a separate native boot. It records the original
exported array addresses in every phase. The trace module is removed before
unloading the version provider, and both source leases must retire.

The parser methods use global journals through original filesystem-context
operations tables. This diagnostic does not introduce private filesystem-context
tables. The accompanying combined regression checks private inode/socket tables
alongside the original shared scheduler classes. All versions are native staged
exceptions; no new Linux-source eBPF admission or performance result is claimed.
[Analysis and CSVs](../../experiments/rt-linking/mount-parameters-20261027/analysis.md)
retain setup failures, the initial host report correction and all real KVM data.
