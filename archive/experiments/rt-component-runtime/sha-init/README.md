# SHA context initialization component

The first target for the October 20 runtime work is Linux's exported
`sha256_init` and `sha224_init`. They own writes to the hash words and byte
count of their contexts. They have real callers in `lib/crypto/sha256.c` and
`fs/verity/hash_algs.c`. Both have closed emitted graphs in WK's last complete
table: [selection](selection.csv). Neither needs a native callee.

The pair keeps the initial experiment small: two related exports, two live
104-byte objects, no allocation, pointer fields, sleeping or source
registrations. This permits runtime work independently of the remaining
compiler failures. Layout migration must still cover every affected user;
the pair's admission does not establish that larger set.

Run the focused differential, without starting a whole-image batch:

```sh
python3 archive/experiments/rt-component-runtime/sha-init/run.py --out results/NEW-RUN
```

The C test entry calls unchanged functions selected from canonical Linux IR.
The project's C++ import checker, component preparation and LLVM passes build
one BPF object; its members are subprograms. Python only builds and reports.
The C++ controller runs native source in one KVM boot and verified eBPF in
another. It is test transport, not a native component runtime.

[Step 1 analysis](analysis.md), [results](results.csv),
[attempts](attempts.csv). Loading, linking independently compiled components,
in-flight switching, effect inverses and joint layout publication follow in
that order. This step supplies no live Linux entry replacement or OS boot claim.

Step 2 uses the compiled loader and linker to publish a separately loaded BPF
implementation onto a direct BPF call target, then reverse that binding:

```sh
python3 archive/experiments/rt-component-runtime/sha-init/run_bound.py --out results/NEW-RUN
```

[Loading/linking analysis](bound-analysis.md), [counts](bound-results.csv),
[attempts](bound-attempts.csv). The caller stays in its own compilation unit
through optimization so it consumes the published implementation's actual
results. Publication currently happens between joined requests.

Step 3 adds real in-flight callers, entry closure, complete test-domain drain,
direct-call publication and inverse, plus ordinary-call batches:

```sh
python3 archive/experiments/rt-component-runtime/sha-init/run_bound.py --switch --out results/NEW-RUN
```

[Switch analysis](switch-analysis.md), [counts](switch-results.csv),
[latency](switch-timings.csv), [ordinary batches](switch-benchmarks.csv),
[code changes](switch-code.csv). The stock function-replacement path retains
a measured 0.459 ns median difference here; zero overhead is not claimed.

Step 4 connects the existing export ledger to the actual direct-code link,
including rollback, inverse refusal/recovery and stale publication epochs:

```sh
python3 archive/experiments/rt-component-runtime/sha-init/run_bound.py --effects --out results/NEW-RUN
```

[Effect analysis](effects-analysis.md), [counts](effects-results.csv),
[ledger](effects-ledger.csv). The selected source functions register no
timers, work or callbacks; those source effect families remain unestablished.

Step 5 changes the owned SHA-224 context from 104 to 112 bytes. Both BTF
layouts generate the current-state migration and its checked inverse. The
compiled runtime publishes the changed code, exports and layout users under
one closed epoch, reversing partial publication before reopening the old graph:

```sh
python3 archive/experiments/rt-component-runtime/sha-init/run_bound.py --layout \
  --kernel-build .build/rt-sha-detach-image-20261020/image-c \
  --libbpf /workspaces/canonical/wk-live-20261017/runtime358/image/tools/bpf/resolve_btfids/libbpf/libbpf.a \
  --out results/NEW-RUN
```

[Layout and detachment analysis](layout-analysis.md), [layout counts](layout-results.csv),
[object histories](layout-states.csv), [attempts](layout-attempts.csv),
[detachment counterexample and repair](detach-results.csv). The runner defaults to this tested image and bootstrap archive; explicit
arguments select other built inputs. These defaults also apply to
`--detach-window`, `--effects` and `--switch`.
The explicit L1 detach operation publishes removal synchronously; descriptor
close alone can defer it until after the compiled runtime has returned.
All users of this private allocation are supplied by the experiment; general
layout-user discovery, source registration closure and runtime self-switching
remain separate obligations in the frozen switching list.
