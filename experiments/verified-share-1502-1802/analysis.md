# Verified-share change: census1502 to census1802

The published drop is **22,061/31,750 (69.4835%) to20,980/31,692
(66.1997%)**, or **-1,081 verified definitions / -3.2838 percentage points**.
It combines changed verification answers, incomplete loads, budgets, and corpus
membership. It is not1,081 newly rejected definitions.

## Inputs and reproducible analysis

Read only the phobos-vt retained records:

-1502: `/workspaces/store/trees/edit-loop-native/raw/verified-census-20261118T211847Z`,
  kernel `7538567c23`, image1495 context;18 completed batches,31,750 rows.
  Its Native guest receipt records5,018,624B, mtime_ns1795025893400175342.
-1802: `/workspaces/store/trees/edit-loop-native/raw/verified-census-04-isolation-20261120T215758Z`,
  kernel `c6426300d8`;19 completed batches,31,692 rows.
  Its Native guest receipt records5,006,336B, mtime_ns1795211259818360614.
  The later relink1804 is not the census guest.
- Per-definition input: `batch-*/objects/verifications.json`, including full
  diagnostics. Source names:1502's committed compilation-stage pages and1802's
  pages frozen from `3defefb2c8` in the previous case5 analysis.
- Sweep inventory: `experiments/unapproved-checks/kernel.csv`. The actual kernel
  diffs, rather than the inventory's descriptive sentence alone, supply the
  source interpretation. Parent/tool versions and lowerings also changed.

Run `python3 experiments/verified-share-1502-1802/compare.py` on phobos.
Committed reader `9b77488976`, queue **1878**, trial1795275306775911232,
returncode0. The reader reuses `census_compare.load`, the common full-diagnostic
`verifier_failure` extractor, and the common paginated CSV writer. Two censuses
are read concurrently; source-history queries run with eight workers. No guest,
build, verifier change or new check runs. Queue request/receipt are retained here.

The primary join is unique **exact function name**, not object ordinal:
267 entries reuse an object name for a different function between the censuses.
Blindly joining the older comparator's object keys would mix definitions.
Source/suffix rename candidates are separately labelled and do not change the
primary join. Every output CSV is below1MB.

## Exact reconciliation of the verified numerator

| Component | Gain | Loss | Net |
|---|---:|---:|---:|
| Common names: rejected / verified transitions |55|770|-715|
| Common names: incomplete / verified transitions |150|410|-260|
| Common names: budget / verified transitions |0|73|-73|
| Membership: new-only / old-only verified names |224|257|-33|
| Total |429|1510|**-1081**|

There are31,425 common exact names;20,551 remain verified. On those common
names,1,253 leave verified and205 enter it, net-1,048. Membership supplies the
remaining-33. `status-transitions.csv` includes every pair, including unchanged
statuses and all592 old-only/new-only names. Incomplete and budget rows are not
verifier refusals.410 lost verified rows have worker signal9;131 previously
signal9 rows become verified and another19 previously nondiagnostic incomplete
rows become verified. CPU budget is the recorded60s, not a changed setting.

## Refusal classes

The saved shared `first_error_class` is retained. The class table below includes
all definitions, while the two transition columns use only common exact names.
The full table is `refusal-classes.csv`.

| Class/status |1502|1802|Count delta|Verified to class|Class to verified|
|---|---:|---:|---:|---:|---:|
| pointer_provenance |3040|3684|+644|528|13|
| offset_bounds |1070|1367|+297|160|1|
| memory_bounds |1329|1358|+29|61|12|
| other rejection |954|907|-47|21|8|
| pointer_member_access |60|23|-37|0|19|
| stack |95|87|-8|0|2|
| incomplete |2101|2193|+92|410|150|
| budget_exceeded |302|354|+52|73|0|

Total rejected grows7,285 to8,165 (+880), which differs from the715 net
verified/rejected transitions: other nonverified statuses also change class.
Load infrastructure goes1 to0. This pair has no stale-.str load-infrastructure
population comparable to will's older1095/1097 corpus; those3,400-ish rows
cannot explain this phobos drop.

## Sweep mapping: evidence and unassigned remainder

| New refusal among formerly verified common names | Rows | Sweep relationship |
|---|---:|---|
| `R# invalid mem access 'rcu_ptr_or_null_'` |373| Direct RCU-type signature: `fe61c4b5ac` |
| `R# invalid mem access 'rcu_untrusted_ptr_or_null_'` |57| Same direct signature |
| Unbounded math on `percpu_ptr_or_null_` |54| Candidate consequence of that RCU change; nonunique diagnostic |
| Unbounded math on `ptr_or_null_` |14| Candidate only; nonunique diagnostic |
| Unbounded math on `percpu_ptr_` |24| Unassigned; a type label alone does not select a sweep commit |
| Remaining rejected losses |248| Unassigned across multiple kernel/corpus changes |

`kernel.csv` records `fe61c4b5a` at `kernel/bpf/verifier.c:7644` and the
native RCU obligation sites. The actual `fe61c4b5ac` diff changes `in_rcu_cs`:
it removes the component-specific `return false` for the bare native entry and
returns `active_rcu_locks || active_locks || !in_sleepable(env)`. It also deletes
`native_rcu_requirements.h`. This is a direct source link for the430 RCU-typed
losses, not an isolated-run effect size.68 nullable arithmetic losses are a
separate candidate row, never folded into a proven430+68 causal claim.

The previous will same-corpus1095 / repaired1097 comparison supports the mechanism:
VERIFIED's retained report records541 rejected-to-verified and27 reverse
transitions after restoration `a8b5e8dcc` (net514). That is supporting evidence
from a different corpus and is not substituted for this pair's counts.

After430 directly mapped losses and68 candidate losses,272 rejected losses
remain unassigned;55 rejected-to-verified gains also lack a unique commit.
Thus the complete numerical attribution is:

- direct RCU signature: -430;
- nullable-arithmetic candidate: -68;
- other rejection transitions:55-272 = -217;
- incomplete/budget transitions:150-410-73 = -333;
- exact-name membership:224-257 = -33.

These sum to-1,081. `sweep-attribution.csv` retains direct/candidate/unassigned
levels. It includes membership in its unassigned row; use the status matrix
to separate membership from common-name rejection transitions. No numerical
benefit is assigned to storage normalization `9de9c2943`, annotation removal
`a98d6182b1`, probe removal `5b6c74a6e`, or any other sweep solely because a
broad class changed. Their causal shares are not established by these two runs.
`diagnostic-families.csv` retains the complete extracted refusal sentence,
normalizing only register numbers. `changed-definitions.csv` gives each status
or class transition, both objects, sources, original causes and mapping level.

## What the 58-definition denominator change contains

There is no evidence for exactly58 individual deleted names:
**325 old-only names minus267 new-only names =58 net fewer definitions**.
Old-only statuses are257 verified,48 rejected,17 incomplete,3 budget; new-only
are224 verified,37 rejected,3 incomplete,3 budget. Every name is listed in
`denominator-changes.csv`, including its source/status and any unique rename
candidate. `rename-candidates.csv` contains161 unique source-plus-normalized-name
pairs; repeated header clones remain ambiguous and are not arbitrarily paired.

Grouping by normalized C-source path and base name, retaining multiplicity,
resolves the denominator into **61 fewer emitted slots and3 new slots**, net58.
Only trailing numeric private-name suffixes and generated initstub ordinals are
normalized. This auxiliary grouping does not alter the primary exact-name
comparison or assert identical IR. `denominator-source-groups.csv` lists every
changed group with all original names, counts and `git -S 'name('` history in
`7538567c23..c6426300d8`. Missing history means no source-name-count change was
found, not that no commit affected emission/inlining.

Examples: removed resource checker `check_native_call_resources` maps to
`4b8adca550`; the two `__bpf_prog_*_recur_rcu` entries map to `2c77a83f13`;
`btf_func_null_args` / `btf_prepare_func_arg_info` map to `049112935f`;
`btf_native_record_entry_contract` maps to `5d8800e0bb`. The new slots are
`btf_pointer_store_field` (`65e0ecf342`), `native_result_buffer_word`
(`d4b63248f1`), and `bpf_entry_code_retain` (`13fb13ae90`). Consult the CSV's
actual history when several commits mention a symbol. For example, source
helpers can remain present but lose an emitted out-of-line copy. A corpus
slot disappearing is not automatically a source deletion or verification gain.

Conclusion: the drop has a visible RCU regression signature, substantial
execution uncertainty, and a small verified-numerator membership component.
The two end-to-end runs do not isolate all individual sweep effects. Next is
will's post1100 re-lower census, with its actual kernel/image identity kept
separate from phobos1802 and any corpus change reported explicitly.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
