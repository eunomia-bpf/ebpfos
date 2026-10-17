# One function replaced under kernel load

**Question.** Can publication followed by RCU quiescence retain whole-call
versions, and what are publication, retirement and ordinary-call costs?

**Setup.** Native GPL module on four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` (GCC 13.3.0), four kernel threads,
32 alternating replacements. Each call snapshots one binding under RCU and
calls a direct version-specific helper; both return generation markers.
Count old calls after the grace period and during a further 2 ms window.
Five one-million-call timings compare direct, binding-only and RCU calls.

**Result.** 30,472,261 old and 30,178,484 new calls; zero mixed markers and
zero additional retired-version calls after grace periods. Publication:
30–250 ns. Grace period: 35.89–207.75 ms, median 109.01 ms.
Median ordinary-call time: direct 85.57 ns,
binding-only 73.40 ns, RCU 86.53 ns.
Direct samples span 42.81–178.30 ns and RCU samples 43.22–208.65 ns:
shared-host scheduling/startup noise prevents a precise overhead estimate.

**What it teaches.** Entry publication is much quicker than retirement.
A saved binding plus version-local direct callees preserves this tested
whole-call property. Ordinary RCU protection has code on each call; this
probe does not establish the design's zero-overhead direct-call switch.
No code is unloaded, no machine call site is patched, and markers check this
bounded execution rather than proving all future interleavings safe.

**Raw.** `results/px1-rcu-20261010c/` (`console.log.gz`, `build.log.gz`,
`commands.json`, `summary.txt`). Initial compiler failure:
`results/px1-rcu-20261010a/build.log.gz`; earlier console-suppressed run:
`results/px1-rcu-20261010b/`. No eBPF execution/admission claim.

Run from the repository root:

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --out results/px1-rcu-new
```

The runner also runs later PX1 prototypes with `--probe <directory>`;
`--native` selects a C++ guest program and `--btf` links libbpf's C API.
It reads the existing kernel image in place, removes temporary build files,
and keeps compressed logs. It does not run a whole-image compiler batch.
