# Batch admission: bind effects to the boot kernel

The generic batch admission runner now reads named effect imports from each
unchanged BPF object and resolves their numeric kfunc IDs from the BTF of the
kernel image it boots. It no longer trusts IDs stored in an older package.
The runner also drops a link input removed by repository cleanup.

Six previously generated packages were loaded together in a real KVM guest
using `.build/kernel-x86_64` (`f368cbacc`, stock verifier). With package IDs,
3/6 loaded; char, dummy and veth failed verification. With current BTF IDs,
6/6 loaded and the guest exited successfully. All 7 char, 8 dummy and 14 veth
effect IDs differed from their saved values. The copied char BPF object had
the same SHA-256 as its input. This test establishes admission only; it does
not rerun live takeover. The existing generated-only live count is 5/19.

Raw logs and manifests: `results/m3-batch-rebind-20261002/baseline-fixed-link/`
and `results/m3-batch-rebind-20261002/rebound/`. Incremental cost: zero L1
effects, arch headers or driver-specific lines.
