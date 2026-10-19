# Adjusted-view closure replay, October 19

The requested offset-bound repair is already implemented in
`tools/componentizer/idioms/private_scalar_ranges.cpp` and documented in
[the original result](TYPE-CLOSURE-DYNPTR-ACCESS.md). This replay rebuilds it
from the current checkout. No new compiler rule or verifier change is needed.

All four original exports (`bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust`, `bpf_dynptr_data`) remain separate compiled functions.
The constructor builds every descriptor over its original 64-byte backing.
Private closure analysis recovers the offset maximum of 64 across descriptor
stores and reloads; independent maxima lose the relation between the base
and remaining size. The compiler carries that proved bound into the emitted
load without a new bounds branch or pointer capability.

| Check | Result |
| --- | --- |
| Same IR without scalar-range recovery | Stock rejects the adjusted dereference: `R0 unbounded memory access`, 2,919 instructions processed |
| Recovered bound, original canonical stock image | Accepts, 5,542 processed / 1,000,000 limit; six subprograms, 2,750 JIT bytes |
| Separate native and eBPF KVM execution | 2,048 paired cases, 448 adjusted byte reads, all forty state words agree; zero differences |
| Host range controls | 8,192 matching inputs; coupled maximum 64, independent maximum 79; unsafe contexts excluded |

The native guest runs the original x86 Linux IR separately. The eBPF guest
runs the compiled closure and input driver without native function imports.
This repeats the four-function pilot, adding no new Linux function coverage
and proving no concurrent RCU or user-copy behavior.

Source is frozen Linux `2d3e88d9fb7725029ffa85e56a6374b204d77a57` from
`/workspaces/canonical/20261006-2d3e88d9f/`, compiled with LLVM 18.1.3.
Canonical admission uses that directory's `image.bzImage` (Linux 7.1.8 #10).
Its syscall test-run returns errno 524 after successful admission, so it
supplies no compiled execution result. Execution instead uses the frozen
`/workspaces/canonical/rt-single-record-20261018-03/bzImage` in both separate
four-vCPU guests (Linux 7.1.8 #6). That image includes the existing project
substrate; it is not relabeled as unmodified stock. No image, verifier rule
or budget changed for this replay. Both images process 5,542 instructions.
The rebuilt object SHA-256 is
`7c6a6a6cea6203c7298ee66f0e65254c7ab20e9c27133b2e0ab94d900e99bdb4`.

Raw evidence is `results/v-type-closure-refresh-20261019/`: `dynptr/` holds
build commands, sources, source/final graphs, original/lowered IR and ELF;
`dynptr-control/` holds the stock refusal; `dynptr-kvm/` holds canonical
admission and execution refusal; `dynptr-kvm-current/` holds both complete
guest logs, states and verifier log; `host/` holds range checks.
`refresh-identities.json` records input hashes. The adjacent
[CSV](TYPE-CLOSURE-REFRESH-20261019.csv) extracts counts and verdicts.

The initial historical reproduction named the retired
`.build/kernel-x86_64/arch/x86/boot/bzImage`. Its host build completed but
stopped before KVM at the missing image; `initial-build.log` preserves that
failure. The runner now reports missing image/BTF inputs before compiling.
The retry reuses the completed object and records the actual image separately.

The requested read-side and user-memory closures remain next. Neither is
completed by this adjusted-view result.
