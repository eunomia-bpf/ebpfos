# Cross-image KOperation admission is not semantic compatibility

The unchanged d93 real-entry object for `flush_tlb_one_user` (ID 2521) was
loaded, without binding or execution, in stock four-vCPU KVM on 5ed and 6566.
5ed rejected `kfunc btf_id 29797 is not registered as a KOperation`.
6566 accepted it: `Func#2 ('flush_tlb_one_user') is safe for any args that
match its prototype`, eight verifier instructions, `LOAD_RESULT 0`.

The actual C/libbpf descriptor inventories show why:

| Image | INVLPG descriptor | compiler_barrier descriptor |
| --- | ---: | ---: |
| Producer d93 | 29797 | 29794 |
| New 6566 | 29800 | 29797 |
| New a306 | 29801 | 29798 |

The object still carries the producer's numeric ID 29797. On 6566 that ID
names a registered **different operation**; raw stock admission therefore
establishes neither the intended INVLPG effect nor semantic compatibility.
No provider was executed in this compatibility load. The observed +1 raw
admission is not a source-typing, compiler or composed-function gain.
hrtimer_active and mnt_get_write_access instead become KOperation-ID rejects.

Q/R/I: compile with the actual executed image's descriptor inventory; retain
source cohort identity separately from runtime BTF/symbols/IDs, as the unified
native-round orchestration already does. These old bytes are not suitable for
composition on 6566. M2 has not rewritten ELF, descriptor operands or kernel
code, added an admission gate, or changed verifier semantics.

Raw evidence: `results/m2-repin-6566-20261005/current/` contains both images'
per-case logs, report/changes.tsv and the full gzip-framed guest console.
Persistent inventories: `/workspaces/canonical/20261005-d93da09c4/koperation-ids.tsv`
and `/workspaces/canonical/20261005-6566d5b6e/koperation-ids.tsv`.

On a306 the old INVLPG ID 29797 instead names cmp_mask. The same object
rejects EINVAL before instruction verification (zero processed instructions);
12 of the 147 controls now admit, versus 13 on 6566. No semantic admission
loss is inferred from this metadata drift. Raw case and unchanged-object
comparison: results/m2-repin-a306-20261005/current/flush_tlb_one_user.log
and current/report/changes.tsv. The actual a306 descriptor table is retained
at /workspaces/canonical/20261005-a306306fe/koperation-ids.tsv.

## 12cafe native-global BTF refresh

I's native-variable encoder changes descriptor numbering again: the matching
12cafe image reports INVLPG 32940, compiler_barrier 32937, current_task 32939.
The unchanged 5ed batch has eighteen first KOperation permission rejections.
Raw results/m2-repin-12cafe-20261005/ retains every diagnostic and actual
PVC koperation-ids.tsv. The stock control admits fourteen (+2 I/O service
permission changes), but executes/binds no provider. Before composition,
compile with that runtime's BTF/addresses/operation IDs; no ELF patch or new
identity gate is added, and load alone establishes no semantics.

## 260 export-tag refresh

Same730 object load:14 admissions remain unchanged. Actual IDs move to
INVLPG32941/compiler_barrier32938/current_task32940. First failures swap
for __default_send_IPI_dest_field (other->permission) and flush_tlb_one_user
(permission->other). Both remain rejected, and no body executes. Raw
results/m2-repin-260-20261005.tar.gz retains original failures and changes;
use the executed image's IDs when compiling fresh, without ELF rewriting.

## 983 refresh: unchanged a306 objects

The 758-object `0a66e466` control uses numeric operation IDs from R's actual
instrumented a306 runtime (INVLPG 33675, compiler_barrier 33672, current_task
33674). The new minimal 983 image has 32946 / 32943 / 32945 respectively.
Its stock control reports 26 operation-permission first failures versus two
on the original runtime. No provider is bound or executed in this control.
The two new admissions are io_serial_in/out, previously rejected for L1
port-read/write8 permissions; no new operation-effect proof is claimed.

Raw exact bytes, every old/new first failure and actual ID inventories:
`results/m2-repin-983-20261005.tar.gz`. Rebuild with the final instrumented
image's actual descriptor identities before the composed oracle. Admission
alone does not demonstrate the intended native instruction or source behavior.

## c775 / scoped-static BTF refresh

The same 758 a306/0a66e466 objects have 19 admissions on both 983 and c775.
All 26 former operation-permission first failures now report a nonfunction BTF
ID. Examples: __default_send_IPI_dest_field (`kernel btf_id 33676 is not a
function`) and flush_tlb_one_user (`kernel btf_id 33675 is not a function`).
The actual c775 IDs are INVLPG 33032 / compiler_barrier 33029 / current_task 33031;
objects still encode 33675 / 33672 / 33674. More native variables changed BTF
numbering. These failures remain in the broad other/interleaved class; their
exact diagnostics and membership are retained in descriptor-movement.json.
No operation permission/proof improvement or execution is inferred from
this class change. Raw results/m2-repin-c775-20261005.tar.gz. Recompile the
source cohort with the actual final-image descriptor inventory for composition.

The later completed R260/17f92ccf batch contains143 objects and encodes its
instrumented-image INVLPG33743/compiler_barrier33740/current_task33742.
All143 reload on c775:22 admissions, three resolution and118 verifier failures;
no admission gains/losses. Twelve first failures are operation permission.
The original source pair runs18 functions, but no c775 substitution is claimed.
Raw results/m2-current-260-20261005.tar.gz retains both scopes and all changes.
