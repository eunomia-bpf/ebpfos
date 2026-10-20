# Target selection and separate-native state comparison

Step 1 passes: 4,096 calls in each of two four-vCPU KVM guests produce equal
returns and equal complete 216-byte owned-state snapshots. There are 2,731
successful initializations and 1,365 invalid requests per guest. Requests
alternate the two source exports and an invalid selector, with changing
buffer contents. The source initializers preserve all untouched bytes;
reinitializing one context preserves the other context's state.

Raw evidence is `results/rt-sha-init-20261020-03/`: compressed source IR,
actual commands, compiler identities, emitted object/IR/disassembly, separate
guest serial logs and output archives, verifier log and complete histories.
The [result extract](results.csv) contains counts and program sizes.
The image is read in place from
`/workspaces/canonical/wk-live-20261017/runtime358/image/`; its SHA256 is
`aa8331b8475b57d0676b27329adc333513a81245f5b35337f5c82a2bd6f7ad83`.
Both guests report Linux 7.1.8 #6, Clang/LLD 18.1.3. L1's verifier admits
123 translated instructions, four functions and 596 JIT bytes; its limits
and semantics are unchanged. No native import or fallback executes in the
compiled source graph.

WK's complete 20261019T033119Z emitted-closure table establishes the selected
originals, IDs 15470 and 15478. Its rows are preserved in
[selection.csv](selection.csv); no new WK admission is claimed. The current
growing prefix has not reached these IDs. Older min/max and dentry examples
cannot substitute for this selection: the latest complete table does not
establish their current emitted closures.

The existing per-function extraction tool retains immutable initialization
data from canonical IR. The C++ source import checker validates the fixture's
declarations against those definitions before composition. The compiler uses
the normal project recipe for code without native bindings and the retained
WK compiler binaries, whose actual hashes and pass order are in
`context.json.gz`. These are private long-lived objects passed to original
Linux code, not live filesystem objects or execution of Linux's constructors.
The KVM oracle executes native source separately; no native component runs
beside the compiled component.

Two earlier host failures remain in [attempts.csv](attempts.csv). Attempt 01
has a source/caller target-triple mismatch. Attempt 02 reaches emitted BPF,
then its C++ controller conflicts with a tools-header `u64` typedef. Matching
the canonical triple and spelling the fixture field's underlying integer
type fix these preparation errors. Neither failed attempt enters KVM or
establishes a verifier verdict. Libbpf reports ignored native unwind sections
on the successful object; their removal belongs in normal ELF preparation
before the loading step.

This finite test establishes the selected source bodies and state behavior.
It does not establish cross-object executable linking, after-handoff loading,
complete execution-holder discovery, source effect discovery, all-layout-user
migration, retirement or a kernel booted entirely as eBPF.
