# Measured helper publication across a live caller

The final run is `results/proto-active-helper-rebind-20261011-04/`. Native
Linux and compiled BPF ran in separate KVM boots, with four CPUs and 1 GiB
each. CPU 0 runs one caller, CPU 1 changes the helper. IRQs remain enabled so
stock text patching can complete its CPU rendezvous; the caller holds RCU and
cannot migrate. A test-only kfunc supplies a bounded pause, with a ten-second
timeout. No image, verifier, JIT or budget was modified for this experiment.

The image reports Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0 and
GNU ld 2.42. BPF compilation is Clang 18.1.3, `-O2 -g -target bpf -mcpu=v3`;
QEMU 8.2.2 uses `-enable-kvm -cpu host`. The loaded base processes 339
instructions with 15 states, the extension eight with zero states, both under
the unchanged 1,000,000 work limit. Actual loaded code is 226 BPF instructions /
1,105 JIT bytes / three functions and ten instructions / 63 JIT bytes / one
function respectively. Guest verifier logs, translated bytes, JIT bytes and
function lengths are compressed under `compiled/`. Build commands, source
snapshots, disassembly, image configuration and boot output accompany them.
These are ordinary stock program rules on the existing project test image,
not an unmodified upstream image or canonical core-function admission.

| Publication point | Native mixed calls | Compiled mixed calls | Following calls using new helper twice |
|---|---:|---:|---:|
| Between helper calls | 16 / 16 | 16 / 16 | 16 / 16 per guest |
| After enclosing return | 0 / 16 | 0 / 16 | 16 / 16 per guest |

Each policy executes 16 paused enclosing calls plus 16 immediate following
calls. Their seeds differ between trials; within a call the helper receives
`seed` and `seed + 1`. The controller checks complete 64-bit answers, call
counts and all 16 volatile local words, rather than only generation labels.
The CSV retains those labels and check counts. Both guests report zero result,
local and timeout failures. Both admitted BPF programs report zero recursion
misses. `extract.py` validates the full final matrix, including both change
directions, and compares native/compiled rows after removing the mode label.
No caller bypasses the measured compiled body through native computation.

The stock replacement changes the helper's machine entry. It does not select
one version for the caller's lifetime: a second helper invocation follows
the new entry. Holding RCU around that caller does not freeze the helper's
binding. Waiting for this one caller to return avoids that schedule. Keeping
version-specific callees reachable from an old component is another possible
design approach; this run does not test it. General task/interrupt drains,
sleeping continuations, multiple writers, callback descendants, migration,
rollback, code unloading and switching the runtime itself remain unmeasured.
There is no timing or ordinary-call overhead conclusion.

## Earlier attempts

- `results/proto-active-helper-rebind-20261011-01/`: native completes 32 cases.
  The original global BPF helper returning a nonzero 64-bit scalar admits;
  its extension fails `-22`, after six instructions, because R0 must be in
  `[0, 0]`. No compiled case executes. This image applies the enclosing
  raw-tracepoint return restriction to the replacement. The final fixture
  uses a zero-return helper and a shared result field, preserving its test
  computation. This does not solve arbitrary Linux return-value lowering.
- `results/proto-active-helper-rebind-20261011-02/`: native completes 32 cases;
  both zero-return BPF programs admit. The first attach and detach produce
  two passing mixed-version cases. Reattaching through libbpf's no-target
  compatibility path fails `-EINVAL`; controller exits 14. Retained cases
  are partial execution, not a completed matrix. Explicit target FD and
  `version_step` on each attachment select `BPF_LINK_CREATE` and allow all
  final changes. This run's BPF code sizes match the final run.
- `results/proto-active-helper-rebind-20261011-03/`: preparation stops before
  compilation or KVM because another workstream's header archive is absent. The
  headers already extracted by this prototype's second attempt are compressed
  here as `headers-and-build-source.tar.gz`, then reused by the final run.
  This is small build source, not canonical IR, BTF or an image copy.

[attempts.csv](attempts.csv) includes preparation and controller status;
[admission.csv](admission.csv) retains the refusal;
[cases.csv](cases.csv) includes earlier native and partial compiled cases;
[publication.csv](publication.csv) records all final publication operations.
Raw source/objects for each attempt prevent treating the changed return ABI
as one unchanged experiment. Primary evidence remains compressed. Temporary
build and guest trees may be removed only after this analysis and extracts
are pushed; the retained header archive supports rebuilding without them.
