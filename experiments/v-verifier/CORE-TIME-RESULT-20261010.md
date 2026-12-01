# Core integer-return execution

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing integer aggregate result ABI; reusable C++ test driver now observes every returned integer workstream | WK `132432`: the previously recorded 25 time/tnum candidates admit and close; no additional admission attributed to this test change | Actual `ns_to_timespec64`: **4,224** native/eBPF KVM pairs, **zero differences**, both 64-bit result words compared |

The 4,096 wide samples include 2,048 negative inputs, 2,047 positive inputs
and zero. Another 128 cases cross `INT64_MAX`/`INT64_MIN`. The native body is
cloned from canonical Linux IR without instruction changes; the eBPF body
uses the already pushed compiler rule. Its named global independently verifies
within the successful 129-instruction load. Linux 7.1.8 #10 runs the native
oracle separately; test-run-enabled #108 executes BPF, LLVM 18.1.3/BPF v3,
four vCPUs, unchanged verifier limits.

The driver initializes observation padding and extracts integer workstreams without
storing unspecified aggregate padding. It preserves the scalar and SRet paths;
840 host diagnostic pairs match, and pointer, floating and oversized results
remain refused. These checks add no memory contract or compiler admission.
Pointer-provenance remains held; WK alone supplies whole-image deltas.

An initial load succeeded but the harness requested the source name instead
of its encoded BTF name: 4,096 native cases, zero BPF executions. It is retained,
not counted as a verifier rejection or paired comparison. A separate host
diagnostic records why canonical inventory IDs cannot replace WK prepared IDs.

[Key CSV](CORE-TIME-RESULT-20261010.csv). Raw
`results/v-core-time-result-20261010.tar.gz`: `wide/` retains the initial
attempt; `final/`, `signed-boundary/`, `host-complete/` and `source/` retain
the completed evidence and exact derived bodies. Canonical inputs and images
are referenced in place; archive hash and file audit are in the CSV.
