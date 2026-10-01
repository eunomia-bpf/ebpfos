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
sh experiments/arena-cross-program/run-kvm.sh .build/kernel-x86_64 results/<new-run>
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
