# Original refcount provider exposes the credential writer obligation

Raw: `results/rt-credential-provider-20261019-01/`. The common
`tools/rt.py source` interface selects only original set_groups,
set_current_groups and refcount_warn_saturate. The retained native build's
original source tree contains lib/refcount.c, which the smaller runtime SDK
omitted. No source is invented and no verifier, compiler, kernel or budget is
changed. This is a source-input completion attempt, not a causal compiler-rule
comparison: using the original source tree also changes the selected headers.

Three real KVM source-check boots compile two of three roots and admit the
original refcount provider. The ordinary checked source join then removes
set_groups' missing-provider stop. Its complete graph rejects at instruction19:
the loaded `new->group_info` is an untrusted typed pointer, and its atomic
reference decrement fails `pointer store: destination is not writable`.
The source write set does not establish that loaded object's trust, lifetime
or ownership. No annotation or verifier relaxation supplies those facts.
[All outcomes](../../archive/experiments/rt-live/credential-provider-20261019-01-data/outcomes.csv),
[actual boots](../../archive/experiments/rt-live/credential-provider-20261019-01-data/boots.csv).

set_current_groups separately fails kernel-storage binding for current_task
with these original headers. The refcount provider passes load verification
but entry preparation refuses `no_entry_trace_site`. It cannot be counted at
its own entry; its only selected compiled caller also rejects, so coverage
through a linked caller is not established either. All three refusals remain
in the named catalogue. No entry emits, so there is no workload execution,
native differential or per-call timing claim. **New linked names0; independent
mutable-writer PoC6 remains unaccepted.** This bounds the constructor attempt;
the positive SQLite policy catalogue is a separate experiment.
[Counts and limits](../../archive/experiments/rt-live/credential-provider-20261019-01-data/summary.csv).

The command receipt retains the original Kbuild build/source locations, frozen
source-aware compiler and image72 inputs. Source checks use Linux7.1.8#6,
LLVM18.1.3, four CPUs and4GiB. The inherited verifier settings, including the
previously disclosed2,048-subprogram cap versus upstream256, remain unchanged.
Raw compiler failures and complete verifier logs remain under the cited run.
Extract the small CSVs with:

```sh
python3 experiments/rt-live/groups-writers/provider_analyze.py \
  --raw results/rt-credential-provider-20261019-01 \
  --out archive/experiments/rt-live/credential-provider-20261019-01-data
```

After evidence reached origin/main, retired 258 regular files and7 own symlinks (6,181,985 logical bytes). CRC/SHA-checked `inputs.zip` and `outputs.zip` retain the exact scoped replay material; `archives.json.gz` records every member. All3 prior CSVs reproduce byte-for-byte from archived outputs after expanded-original removal, with0 new compiler/KVM calls. [Retirement/readback](../../archive/experiments/rt-live/credential-provider-20261019-01-data/retirement.csv). Two RT build roots remain, each below3GB.
