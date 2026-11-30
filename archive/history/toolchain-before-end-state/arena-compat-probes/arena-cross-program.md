# One arena page across independently loaded BPF methods

This KVM feasibility probe distinguishes stock arena sharing from the L1
component map lease. It uses one arena map, two separately loaded syscall
programs, and no userspace `mmap`. The writer allocates a page at a fixed
arena address and stores 11. The reader reads that page and stores 13. A
second run creates a fresh arena and gives the programs component flags. A
third run loads one component program that dispatches both methods by input
method number over one arena.

Run without rebuilding the shared kernel:

```sh
sh archive/experiments/arena-cross-program/run-kvm.sh .build/kernel-x86_64 results/<new-run>
```

The final four-vCPU KVM run is
`results/arena-cross-program-mux-20261001/`. The guest reports Linux
`7.1.8-00168-g8d3607b8e544-dirty`; `identity.txt` records the exact
`bzImage`, vmlinux, BPF object and runner hashes. Clang was Ubuntu 18.1.3.
The ordinary pair loaded independently and both returned zero, so the reader
observed the writer's arena page. In component mode the writer loaded and ran,
but the second program's load failed with `EBUSY` (16). The single-program
dispatcher loaded as a component; both method invocations returned zero and
shared the arena state. `console.log` has raw guest output; `summary.txt` has
the result lines.

This confirms that the current multi-program blocker is the L1 exclusive map
lease rather than arena sharing in ordinary BPF. A one-program dispatcher is
feasible for this tiny state machine; this says nothing about verifier limits
or semantic completeness for a real Linux object. The inline address-space cast
is the same diagnostic idiom used by the repository's existing arena probes;
the experiment is not source-derived Linux componentization. Arena compat
provides isolation, not verification of values or object lifetimes. No
admission, package publication, or live Linux object takeover was attempted.

The same probe was rerun against the newer four-vCPU KVM image
`7.1.8-00173-gc96ad6a5acc2` in
`results/arena-cross-program-current-20261001/`. The ordinary pair again
loaded and ran; the second component program again failed to load with
`EBUSY` (16); the one-program dispatcher again ran both methods. The raw
console and hashes are in that result. Thus the shared-map lease limitation
still applies to this later image. A package of independently loaded methods
cannot share one component arena under the tested L1 lease, even though the
same map works with ordinary BPF programs. The experiment does not decide
whether a future L1 lease redesign can admit that package safely.

## Sequential handoff

The runner now also loads a component writer, writes 11, closes the writer FD
while keeping the arena map FD open, and attempts to load a component reader
on that map. On the four-vCPU KVM image used in
`results/arena-cross-program-handoff-extracted-20261001/`, the immediate
reader load failed with `EBUSY` (16); a retry one second later loaded and ran,
read 11, and wrote 13. The record reports
`immediate_errno=16 delayed_errno=0 reader=0`. This demonstrates an eventual
sequential handoff with preserved arena state in this run, while also showing
that closing the program FD does not make its lease immediately reusable. It
does not provide a concurrently loaded multi-method package, an atomic live
cutover, or a bound on lease release latency.

The runner extracts vmlinux and its BTF directly from the copied boot image
before resolving the kfunc ID. This keeps the BTF ID paired with the actual
guest kernel while other agents may rebuild the shared output directory.
`identity.txt`, `console.log`, `summary.txt`, and `extract-vmlinux.log` are
kept under the untracked result directory.

## Userspace mapping exclusion

The four-vCPU KVM run in `results/arena-cross-program-mmap-20261001/`
tested both directions of the map lease. A writable userspace arena mapping
was established first; while it existed, loading the component writer failed
with `EBUSY` (16). After `munmap`, the component writer loaded and ran. A
read-only userspace `mmap` attempt while that component held the map also
failed with `EBUSY` (16). The raw line is
`before=ok load_with_mapping_errno=16 writer_after_unmap=0
mmap_with_component_errno=16`.

This establishes mapping exclusion for the tested arena map and kernel image.
It does not verify the in-arena pointer types or Linux object semantics:
arena compat safety is isolation, not verification.
