# An implicit userspace mapping blocked private map ownership

`results/v-l5-conversion/guest` refuses the first conversion callback with
EBUSY and “map is exclusively owned by another BPF program”. No other program
owns its workspace. libbpf's internal-map initialization creates a writable
userspace mapping; the verifier's provider-map rule also excludes that mapping.

The component library exposes program fds and map inspection, without skeleton
data pointers. It now clears `BPF_F_MMAPABLE` on internal maps before creation.
libbpf still copies their initial contents, then releases its temporary mapping.
The kernel ownership rule is unchanged, and ordinary calls gain no work.
`results/v-l5-conversion/guest03` then loads and executes the conversion. The
[workstream CSV](../experiments/v-linking/l5/results.csv) retains the failed load
and later tests. Plain integer cells retain their existing sharing rule; this
repair does not authorize sharing pointer-bearing provider records.

The A3 census exporter hit the same ownership refusal through the image
loader. Apply the same internal-map flag setting there; changing verifier
ownership would erase the real private-storage property. Raw failed loads
are under `results/aotall-a3/native-abi-export/`; the corrected full export
is under `results/aotall-a3/bound-native-results-export/`.
