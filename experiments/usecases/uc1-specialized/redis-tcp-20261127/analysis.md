# Corrective receive-path GET cohort2144: keep

The single authorized corrective cohort completes0 with10fresh valid arms.
By the original positive-median rule,keep the fixed read-only GET component:
median of5candidate-minus-stock throughput differences+50327.46req/s;
median paired relative difference+144.9179%. Median paired p99 difference
-2.016ms (median paired relative difference-77.1800%). All5positive throughput
differences are descriptive,not a new retention condition.

|Pair|Stock GET/s|Receive GET/s|GET delta/s|Stock p99ms|Receive p99ms|p99 deltams|
|---|---:|---:|---:|---:|---:|---:|
|0|34728.25|85055.71|+50327.46|2.695|0.615|-2.080|
|1|36644.80|85055.71|+48410.91|2.543|0.599|-1.944|
|2|35980.29|83284.75|+47304.46|2.623|0.607|-2.016|
|3|35341.93|86896.07|+51554.14|2.655|0.599|-2.056|
|4|35667.15|88833.62|+53166.47|2.599|0.583|-2.016|

Controls now34728..36645GET/s,candidates83285..88834;the earlier4k-control
collapse is absent. Every candidate answers its full1million GETs in kernel,
5million total/100%fast-pathshare. All10actual100001-value snapshots mismatch0.
All5candidates are the exact unchanged r3package/source0b5504c8b6,actually
trusted2/verified0,publish/restore2/2,errors0. All10normalshutdowns finish with
no running Redis process and0tracked socket entries. Independent raw CSV
reparse matches all reported values. No WARNING/BUG/Oops/panic/inet-release
warning headers appear. Preflight2130 separately observes2binaryGET hits
and0Rediswakes;the timed cohort has no complete wakeup trace,so do not
extend that count to every timed request.

The runner fix3e35bd24a8 addresses cancelled separately-sessioned descendants;
real queue probes2142/2143 reproduce3survivors then verify0with an unrelated
sibling preserved.2144starts after the maintainer's exact-PID cleanup of
2125/2127 and is the one02:46/02:50authorized rerun for that named defect.
Every timed visible-process snapshot has only its own QEMU,no old cancelled
PIDs;the completed job's own recorded process identities have0running members.
Host load1 maxima3.20..4.51 and all per-vCPU runqueue waits remain in raw/CSV;
no quiet-host condition,tuning,outlier removal or additional rerun occurred.
This is paired evidence after a named runner correction,not a significance
proof or a claim about arbitrary host conditions.2134remains WITHHELD and
is never merged into2144or presented as the application gain.

Same2GiB4vCPU/host0-3,Redis7.2.5/io4,seed42,GETn1000000/c32/r100000/d256;
identical NativeSETwarmup/prefill and Native-oracle100001-key snapshot.
Scope remains fixed36-byte GET/16-byte key/256-byte preloaded DB0values in
this read-only phase. Other requests delegate to stock. This is not general
write-coherent Redis caching,a complete item19safety proof or persistent/
abrupt-kill callback ownership. Ordinary/site2131/2132 reports are unchanged:
acceptordinary-13/site3fail180pending,closeordinaryverified/site2fail19pending;
maintainer authority makes these reports independent of trusted publication.
Image/kernel/Native/compiler/verifier/JIT/settings and paper remain unchanged.

Full10arm raw,exports,commands,inputs,serial,memory,pinning,host observations,
job receipt and ownership journal are in cohort-2144. r28-corrective-arms.csv,
r28-corrective-pairs.csv and r28-corrective-result.json hold the exact results.
The corrective cohort is finished;no second corrective rerun is authorized.

---

## Named runner defect after2134:cancelled detached-session descendants

2134 application gain remains withheld. Its host snapshots show2additional
QEMUs outside the2running queue jobs in all9new timed arms. The retained
control0 instead has only its own QEMU. Recorded cancelled-job ancestry and
pinning artifacts associate these extra VMs with2125/2127;the old2125 runner
itself is visible reparented toPID1. No currently live process was killed from
that historical inference:those PIDs were already gone at inspection.

The queue wrapper launched its command in another session;default queue
SIGKILL bypassed its Python signal handler. The completion callback only
wrote a receipt. Nested QEMU sessions could also evade killpg. Real queue
probe2142 reproduces it:after cancellation,root/nested/leaf allstillrunning.
The repair journals PID/start-time identities and cleans their descendants
through the durable callback even after wrapper death,using pidfd signals.
Probe2143(defaultqueuecancel,same nested sessions) leaves0running descendants;
an unrelated sibling remains alive. Probe processes were explicitly cleaned.
No image,component,benchmark setting or verifier rule changed.

Control collapse precedes Windows sleep:slowcandidate0 runs20:40..20:42UTC;
control1 runs20:53..20:57,well before21:00. Later arms finish21:51 during the
reported sleep. Within timed windows,wall-minus-monotonic step changes stay
below30microseconds;there is no sleep-sized gap. Each control boots a fresh
QEMU/initramfs,hasno shared disk,no candidatepackage/loader and publication
null. Candidate restoration/drain receipts arecomplete. These observations
identify a host runner resource leak rather than demonstrated guest component
carryover. They do not prove all performance change was caused by that leak.

Per coordinator02:46UTC's explicit named-runner-defect exception,run exactly
one corrective full five-pair GET cohort after this cancellation repair.
Same r3 package/Native image/2GiB4CPU/host0-3/seed42/millionGET/client32/random
100000/data256/warmup/prefill,same original median rule. Use a fresh output
path,all10arms new,no retained oldbaseline. Legitimate concurrent jobs remain;
no quiet-host condition,outlier filter or tuning is added. Preserve2134 and
its formula result,do not present it as a gain or silently merge the cohorts.
Full timeline/reproduction/fix evidence:r28-runner-investigation.json and
runner-cancel-audit. No second corrective rerun is authorized by this record.

Coordinator02:46UTC correction:2134 is NOT recorded as an application gain.
The original throughput formula returns keep,but control collapse requires
cause investigation first. Preserve all raw deltas and p99;do not infer that
host load alone is the cause. Check independent guest state/publication,
restore path,host scheduling/cancelled-job descendants,and21:00..02:43UTC
maintainer-machine sleep. Only a named runner defect authorizes one rerun.
The historical formula-based paragraph below is superseded by this status.

# Receive-path GET r3: completed five-pair result

2134 complete0:all ten selected arms valid. Keep by the prewritten positive
median candidate-minus-stock GET throughput rule:median+9634.63 req/s.
Median paired relative difference+212.9078% is descriptive. Median p99
candidate-minus-stock difference+3.168ms;tail latency did not uniformly improve.

| Pair | GET delta(req/s) | p99 delta(ms) | Candidate kernel reply share |
|---|---:|---:|---:|
|0|-25925.77|+57.128|100%|
|1|+9634.63|+3.168|98.0611%|
|2|+14876.30|-13.696|100%|
|3|+13778.15|-14.072|100%|
|4|+4675.73|+21.152|100%|

All five candidates are the exact r3 package from source0b5504c8b6/producer2129,
actually trusted2/verified0,publish/restore2/2,errors0. All ten100001-key/binary
snapshots mismatch0. Candidate normal shutdown drains every tracked callback:
no running Redis process and0socket entries. Raw dmesg has no WARNING/BUG/Oops/
panic or inet release warning headers. Preflight2130 separately observes2
kernel GET hits and0Redis wakeups;the timed cohort does not contain a complete
wakeup trace. Do not extend that finite wakeup count to all timed requests.

Timed candidates answer4980611 of5000000 GETs in kernel,99.61222% aggregate.
Pair1 has19389stock GETs;this is fallback share,not a measured table-miss cause.
Snapshot clients first PING to keep their oracle on Redis's original path.
The measured workload is fixed36-byte GET/16-byte key/256-byte snapshot value,
DB0/read-only;stock SET warmup/prefill is identical before publication. Other
traffic delegates unchanged and permanently restores the original callback.
This is not general write-coherent Redis caching,an item19 safety proof or a
persistent/abrupt-kill callback lifetime result.

All five deltas are retained,including the large negative pair0. Its Native
control was completed in2125 and retained across the named socket-cleanup
repair;the oldr2 candidate is excluded. Control0 load1 max6.02/runqueue wait
24.735ms differs from its r3 candidate14.96/416495.208ms. Remaining controls
load13.77..15.53/wait445659.670..622512.641ms;all candidate host observations
remain in CSV/raw. No quiet-host gate,outlier exclusion or noise rerun was
used. These crowded/resumed observations do not establish an isolated causal
speedup or statistical significance. Current GET-only workload is not directly
comparable to2097's SET+GET mixed cohort or the unqualified oldr2 timing.

Complete selected ten-arm raw,exports,commands,inputs,serial,memory,pinning,
host samples and job receipts are in cohort-2134;per-arm/per-pair CSVs and
r28-cohort-result.json retain all numbers. interrupted-2125 preserves failed
and oldr2 attempts;stopped-2127 remains explicitly incomplete. Ordinary2131
and site2132 reports remain unchanged:accept-13/site3fail180pending,close
ordinaryverified/site2fail19pending. Maintainer authority makes them reports,
not publication gates. Image/kernel/Native/compiler/verifier/JIT/settings and
paper are unchanged. This cohort is complete and is not to be repeated.

---

Receive callback r3 finite preflight2130 complete0:binaryGETtwice Redis GET
counter delta0/livekernelhits2,schedulerRediswakeups0. PING/fragment fallback
adds2nativeGETs.100001-value snapshot mismatches0. Actualtrusted2/verified0,
publish/restore2/2/errors0. Redis shutdown0;drain observes no running server
and0socket entries after0.032594s. This establishes normal bounded guest
closure for this run,not abrupt-kill ownership or a general lifetime proof.
First2121 also passed bytes but retained1blocked socket;2125 stopped for the
named callback-handoff gap. Its oldr2 timing remains visible but not a kept
result. Source0b5504c8b6 restores stock callback on permanent delegation,
including user-owned fallback;producer2129 actual0. Full raw inpreflight-2130.
Ordinary2131 rejectsaccept/acceptoriginalverified/closeverified;standalone2132
accept3fail180pending,close2fail19pending. These remain report-only.
Next resume the already-planned GET-only cohort,retain only originalNative
pair00 control,run all5r3candidates and remaining4controls once. Nevermix an
oldr2candidate into repaired-version median. Rule/hitshare/p99/host unchanged.

R27 GET-only diagnostic2113 complete0:all1000000 GETs answered in kernel,
Redis GET delta0,100001-value integrity mismatches0,trusted2/verified0,
publish/restore2/2/errors0. This extra diagnostic was explicitly requested
by coordinator19:59,not a repeat of2097's paired cohort. GET-only removes
prior SET connection delegation;2097's mixed SET/GET hit share61.9210..65.0056%
is not an intrinsic GET miss rate. No cache/table/producer change was made.
GET benchmark25.883850s;thread observation26.103644s:Redis main user1.12s,
system23.28s,voluntary/nonvoluntary context switches5664/5055,trace5667Redis
wakeups. All6 other Redis threads have0 CPU-tick delta. Trace loss counters0.
976 all-vCPU RIP samples:899kernel(398idle),74application-address matches,
3unmatched. Kernel top includes97sendIPI/65APIC EOI/24slab allocation samples;
10memcpy samples are not identified as Redis copy-to-user. Low application
addresses can overlap both static ELFs and remain ambiguous. Sampling/CPU/
event counts overlap;not an exact causal cost sum or paired-gain estimate.
Retain full trace,CPU raw,QMP samples,source and existing observer metadata
in profile-2113. Next selected version installs a receive callback from a
Redis-owned accept operation so client/softirq context need not select its
private text view;consume complete cached GET and enqueue full reply without
waking Redis. Preserve atomic context,stock delegation and callback lifetime.

R27 trusted cohort2097 complete0: all ten arms valid, five candidate-minus-stock
GET throughput deltas +1210.50/+4102.83/+2901.23/+2799.87/+3317.61 req/s;
median +2901.23 req/s. Five p99 deltas -0.072/+0.024/-0.008/-0.088/-0.136ms;
median -0.072ms. Keep by the prewritten positive-median throughput rule.
All ten 100001-value snapshots have zero mismatches. Each candidate has
verified0/trusted2 and publishes/restores2/2,errors0;Redis shutdown0 throughout.
All raw,receipts,host contention and exact per-arm/pair CSVs retained in
cohort-2097 and cohort-{arms,pairs}.csv. No outlier exclusion or repeat.
This is fixed preloaded read-only GET acceleration,not general mutable Redis
caching,standalone site safety,statistical significance or persistent install.
Old verified preflight2096 is separate from these five actual trusted arms.

# Redis TCP GET component: production and admission results

R22 report2063/review2065 complete0/inner0:recvordinaryverified185967,
sendordinary-13 unboundedmemory60462;originalsverify/siteaccepted. Fixed
verbose traces bothtruncate:kernel reports295942361/46494097bytes needed,
so prefix-tail markers are not exact terminal locations. Recvsite rejects/
pending439,send rejects/pending277;no standalone site admission. Fullraw/
controls/review/resources in sites-2063/r22-result.json. Sourcecopy change
does not establish ordinarysend safety or execution. Next recover complete
diagnostic history with the existing log-size input before another source
rewrite. No publication,program execution,Redis timing or gain.

R22 source6d2e7feecd emits only cache-value data copy with the existing BPF
iterator;caller alreadybounds1..544,addressmod544 is identity there. Producer
2062 completes0/three roots;copy callback actualSTB_LOCAL. Framingunchanged,
2045host result reused,not proof of this kernelcopy. Firstfour-I/O dry all
available. Report logging corrected to existingdefault15(BPF_LOG_FIXED)
because log7 lost normalized prefixes and cannot supply required history.
No program bytes,ordinarylevel4control,loadflags,logsize,budget,benchmark or
check changes. Oldraw retained;remaining truncation cannot countaspass. Full
producer-2062,r22-value-copy-plan/dry/emitted retained. No admission,
publication,Redis timing or gain yet.

R21 report2054/review2061 complete0/inner0. Receive first ordinaryverified
185967instructions but siteopen2;closeverified2755/siteopen60. Send still
ordinary-13 minimum pointer range,10692instructions,complete directPC311
byte store in scratch-copy neighborhood;site rejects1/pending269. Originals
verified/siteaccepted. Shared scratch alone did not remove the send refusal;
receive ordinary success does not prove which source change caused it. Full
raw/controls/review/resources in sites-2054/r21-result.json. No publication,
program execution,Redis timing or gain. Next source emits cache-value copy
with input-bounded indexed callbacks rather than the generic byte-copy loop;
no guard,permission,cap or verifier change.

R21 source16e5f99388 moves one existing cache-fill scratch field to the
already-serialized shared map owner(no new map) and returns the existing
validated reply length with its pointer. Source hypotheses after2046,not
proven failure causes or gains. Producer2050 completes0/three roots;framing
unchanged,so2045host diagnostic reused without a redundant run. No proof
of changed kernel dataflows follows. First six-request dry allavailable;
new close object included because component map value layouts changed.
Existing RC_BYTES bound/settings unchanged;derived connection capacity
reflects its smaller record. Fullproducer-2050 and r21-cache-value-plan.md
retain inputs/limits. No admission,publication,Redis timing or gain yet.

R20 report2046/review2047 complete0/inner0:originalsverify/siteaccepted;
both I/O ordinary-13 minimum pointer range(receive159510/send9563insns).
Send directcomplete lastPC302,in scratch-write/map-update neighborhood;
receive verbose-28/truncated,so its last cache-copy source markers are not
an exact terminal attribution. Site receive rejects1/pending2,send1/pending268.
Fullraw/controls/review/resources in sites-2046/r20-result.json. No publication,
execution,Redis timing or gain. Next proposal moves temporary cache-fill
storage to its already-serialized shared owner and returns the validated
cache length alongside its pointer;these are source hypotheses,not proof
of the receive failure cause. No guard,contract or verifier change.

R20 source98077331d0 completes number/simple-line CRLF reads inside callbacks
and uses helper index+fixedbase for progress in all three scans/compaction.
Existing byte order,stop/error decisions and total allowance remain. The
real first direct iteration still retains private callbacks. Producer2044
completes0/three roots;host2043/2045 existing ASanUBSan framing diagnostic
passes(not kernel execution or compaction proof). Actual callbacks STB_LOCAL;
firstfour-I/O dry allavailable. Complete producer/protocol evidence retained
in producer-2044 and protocol-2043/2045;old2041raw intact. No ordinary/site,
publication,Redis timing or gain yet;closeoldsiteopen60 remains.

R19report2041/review2042 complete0/inner0:originalsverify/siteaccepted.
Callback relocation/static-linkage failures are absent. Receiveordinary-22
reports infinite loop atinsn1134,state.h145 context at++;4816instructions.
Sendordinary-13 reports unbounded memory atprotocol.h80 post-number-helper
CRLF reads;763instructions,directlastPC268. Site receive rejects3/pending465,
send rejects1/pending252. Fullcontrols/raw/resources/review in sites-2041,
compact r19-result retains diagnostics without machine-state lines. No
publication,program execution,Redis timing or gain. Next source keeps
post-scan byte reads inside their scanning callbacks,and compaction uses
helper-supplied index+fixedbase instead of a mutable contextcounter. Same
existing bytes/stops/limits,no new check,contract or verifier change.

R19 source55db69425e executes each real first iteration through a private
noinline direct callee,then the same BPF helper for remaining work. No dummy
call or truncation. Host2038/2040 existing ASanUBSan protocol diagnostic passes.
Producer2039 completes0/three roots without separately selected callback
support roots;actual ELF callbacks are STB_LOCAL in both I/O objects. This
is evidence of the intended private retention,not BTF-static admission or
helper execution. First four-I/O ordinary/item19 dry requests allavailable.
Close oldsiteopen60 remains. No publication,Redis timing or gain. Full
evidence in producer-2039,protocol-2038/2040,r19-emitted-callbacks.json.

R18 provider report2036/review2037 complete0/inner0:originals verify;both I/O
candidates now reach ordinary analysis but reject-22:callback function not
static(receive2930/send262instructions). Missing rc_number_step is resolved;
provider presence is not admission. Callback roots are exported by existing
extraction;the BPF helper requires static callback functions. Complete raw,
controls and site evidence in sites-2036 and r18-provider-result.json. No
publication,helper execution,Redis timing or gain;closeopen60 unchanged.
Next source repair executes the real first iteration through a direct private
callee so existing extraction retains its body,with remaining iterations
using the same helper. No dummy call,contract or verifier change.

R18 missing-callback-provider repair30b6918788 uses only the existing
source_proposal functions/targets distinction. Producer2035 completes0 with
three publication entries;rc_number_step/rc_line_step/rc_compact_step are
compiled provider bodies and actual BPF functions in send,number/compact in
receive. No Native symbol or contract was fabricated;compiler/verifier/JIT
are unchanged. Component C and host2030 diagnostic remain unchanged. Repaired
dry hasfouravailable I/O requests;close is not repeated. This corrects the
missing provider input seen in2031 but is not yet ordinary/site admission,
helper execution,publication or Redis gain. See producer-2035 and
r18-provider-emission.json. Original2029/2031 raw remains preserved.

R18 report2031/review2032 complete0;inner/export/launch0. Both originals
ordinaryverified/siteaccepted;both I/O candidates fail Native relocation
-ENOENT for rc_number_step,processed0. This is not a body safety rejection,
termination result,helper execution or memory improvement. Existing extraction
leaves function-valued callbacks as declarations requiring a compiled provider;
2029 selected only the three publication roots. Full evidence in sites-2031
and r18-result.json;old close verified2755/siteopen60 unchanged. No publication,
entry,Redis timing or gain. Next examine existing support-provider selection
through the same producer;no compiler/verifier/grant changes.

R18 sourceda816d140f replaces only existing number/simple-reply scans and
compaction loops with the frozen BPF_FUNC_loop callback iterator. Original
length/stop/error/byte-order semantics remain;no new cap,guard,contract or
budget. Host2028 compilation/2030 ASanUBSan diagnostic pass on existing
cases using the same callbacks;not actual helper execution. Producer2029
completes0/three roots. ELF retains helper181 calls(send4,recv3) but no named
rc_number_step/rc_line_step/rc_compact_step symbols. Callback representation
and helper availability must be decided by real loading,not source inspection
or host success. First ordinary/item19 dry selects four available I/O
requests,no close repeat. Its existing normalverified2755/siteopen60 remains
unresolved. No publication,execution,cohort or Redis gain exists. See
r18-loop-plan.md,r18-emitted-loops.json,producer-2029 and protocol-2028/2030.

R17 report2022/review2023 complete:outer0/inner137/export0/launch0,guest OOM
kills threePython helpers+image_export. Originals ordinaryverified/siteaccepted;
recv/send lack complete ordinary controls/normalized terminal and remain
unknown/siteopen2;close ordinaryverified2755/siteopen60. Actual ELF outlined
parsers/compactor did not recover admission. No precise failing instruction
survives for either I/O root;no safety refusal/admission or loop culprit is
inferred. Full raw/controls/kernel/serial/review/resources in sites-2022,
r17-result.json and unchanged raw tree. No publication,entry/cache-hit witness,
GET throughput/p99 or cohort exists. Current Redis component remains
unadmitted under the frozen producer/image/verifier/settings. No further
arithmetic/call-boundary rewrite is justified by these incomplete traces;
continue the already-open W2 common-coalescer first-admission step.

R17 source07861457dd and kernel attribute repair32a8135511 separate parser
and stream loops while retaining r16 address indices. Producer2019 failed at
kernel noinline macro expansion;full frontend log retained. Corrected
producer2021 completes0/three roots with no image build. Actual ELF function
symbols retain rc_reply_frame+rc_compact in send and rc_command_frame+
rc_input+rc_compact in receive. Existing host protocol2018/2020 passes with
ASan/UBSan;this does not establish kernel execution or safety. First ordinary/
item19 dry plan has6 available requests,no producer/build/attach. No admission,
publication or performance claim follows. See r17-subprogram-plan.md,
r17-emitted-subprograms.json and producer-2019/2021.

R16 split reports2012/2013 complete (reviews2015/2016): each has outer0,
inner137 and actual guest OOM killing two Python helpers plus image_export.
Each original is ordinary verified/siteaccepted;each candidate lacks the
ordinary control and complete normalized function,remaining unknown/siteopen2.
Neither root admits after removing simultaneous verification of the other
complex root. Actual workers2 (configured maximum4) and6144MiB remain recorded.
No safety rejection,timeout,publication,entry,Redis latency or throughput is
inferred. Full raw archives/kernel logs/controls/reviews/resources retained in
sites-2012 and sites-2013;original raw trees remain untouched. Close's open60
is unchanged. See r16-split-result.json. No timed cohort was consumed.

R16 OOM continuation (d1943c420e): the existing exact retained objects are
now queued separately for recv/original (job2012) and send/original (job2013,
after2012). Each dry run has two available requests; no producer/build/attach
is planned. Request grouping is the only change:6144MiB/4CPU/4loadworkers/
60CPU-seconds/log7 and12GiB host address-space ceiling remain the same.
The named infrastructure defect is report2002 guest OOM;this recovery does
not repeat a timed cohort. Close's completed ordinary load is not repeated:
its open60 includes actual map mutex/cookie source/BTF/guard correspondence
obligations,not merely missing loader completion. Current admission remains
incomplete and publication/GET throughput/p99 remain unmeasured. The next
step is collect/review of the two unchanged-object reports after completion.

R16 source5fd5d93f61 expresses variable frame addresses through one shared
index&(4096-1) helper. Host ASan/UBSan protocol compile1999/run2001 passes;
producer2000 completes0/three roots. Its first ordinary/item19 report2002
has outer0/inner137/export0/launch0 and RT_COMPONENT_COMPLETE. The retained
kernel log records guest OOM, killing three python3.12 helpers and image_export.
The completion marker means export completed,not that all programs finished.

| Candidate root | Ordinary control | Direct diagnostic | Item19 | Published/task time/services p99/integrity |
|---|---|---|---|---|
| tcp_recvmsg | unavailable | load_infrastructure/no terminal | open2 | no/not measured |
| tcp_sendmsg | unavailable | load_infrastructure/no terminal | open2 | no/not measured |
| tcp_close | verified,2755insns | verified | open60 | no/not measured |

All originals verified/siteaccepted. Both I/O submitted syscall captures survive,
but neither has a complete ordinary control or normalized terminal. Do not
infer a safety rejection,admission,timeout or exact allocating verifier site
from OOM alone. Host protocol success and source production are separate
from admission. No version was published,executed or timed;no Redis gain,
service p99 or application integrity result exists. The first-kept-gain time
for this component remains unavailable. No repeat,settings/budget change,
new permission,contract or fallback was made. Image CC/LD/AR=0/0/0.
Evidence:r16-result.json,sites-2002 (raw archive,serial,controls,review,resources
and request),r16-frame-index-plan.md,r16-build.json,protocol-1999/2001 and
producer-2000. The original raw tree remains intact.

R15 historical:at2e21da4c8a requires the five shared framing helpers and
rc_compact to inline,without changing any statement or guard. Question:
does this preserve the caller's length relations through ordinary admission?
Producer1995 completed0/three entries;the retained receive/send IR definition
lists show these helpers no longer remain as independent subprograms. Host
protocol compile1994/run1996 passed ASan/UBSan. First ordinary/item19 report1997
completed outer/inner/export/launch0 with RT_COMPONENT_COMPLETE,at unchanged
6144MiB/4CPU/4workers/60s limits and12GiB address-space ceiling;27GiB host
memory was available before submission. Its actual request was checked.

| Candidate root | Ordinary control | Processed instructions | Item19 | Published/task time/services p99/integrity |
|---|---|---|---|---|
| tcp_recvmsg | -13,map end22640,PC920 | 260822 | rejected,2pending | no/not measured |
| tcp_sendmsg | -13,map end22640,PC181 | 139168 | rejected,2pending | no/not measured |
| tcp_close | verified | 2755 | open60 | no/not measured |

All originals verified/siteaccepted. The two I/O verbose traces remain
truncated/incomplete(-28),separate from their complete ordinary refusal
controls. Conclusion: inlining took effect but did not establish normal I/O
admission;the hypothesis alone is insufficient. No candidate was published
or executed,and there is no task-time,Redis performance,p99,guest integrity
or first-kept-gain result for this component. Shared map identity is observed
within this report guest as detailed below;application lifetime and site
obligations remain unresolved. No extra guard,contract,
permission,budget,trusted fallback or repeated cohort was introduced.
See r15-result.json,sites-1997,r15-inline-framing-plan.md,r15-build.json,
producer-1995 and protocol-1994/1996;all original raw output stays in place.

Retained map observations,read after report1997 without another guest:the
existing syscall capture already duplicates each map FD and reads its kernel
map ID. All three candidate captures refer to state map2 and connection
map3;both I/O captures refer to cache map9;receive also refers to zero-template
map8. State key0 lookup succeeds and returns all-zero bytes in each capture.
These are actual shared allocations within this verify-only guest,not merely
matching names or source declarations. The original root captures have no
component maps. map-identity-1997.json preserves the raw map observations and
capture paths;the complete captures already remain in sites-1997/run-output.tar.gz.
This fills the shared-ID/initial-state observation for this load report only.
It establishes no application publication,mutex initialization/concurrency,
connection drain,withdrawal lifetime or retirement. Ordinary I/O refusals and
all site verdicts remain unchanged;no new contract,permission or gate follows.

R14 historical: source0a2f611478 keeps both bulk ends in the existing32-bit
cursor width. First ordinary/item19 report1991 completed with outer/inner/
export/launch0 and RT_COMPONENT_COMPLETE. The ordinary receive control
rejects-13 for unbounded memory access at PC594 (134382 processed);send
rejects-13 at map value end22640/PC216 (119756 processed). Their direct
verbose traces remain truncated/incomplete(-28);the complete ordinary
controls independently retain those refusals. Close verifies2755 but its
site report remains open60. All three originals verify/siteaccept;both
candidate I/O site reports reject. No version was published or executed,
and no Redis performance,p99,integrity or first-kept-gain result exists.
Host protocol diagnostic1989 passed ASan/UBSan including4096-byte complete
command/reply and final-byte truncations;producer1990 compiled three roots.
These diagnostics do not establish admission. Evidence is r14-result.json,
sites-1991,protocol-1988/1989 and producer-1990;original raw stays in the
persistent tree. R13's incomplete result remains separately retained.

Route review: repeated cursor/end rewrites have not resolved the shared
scalar-range problem after about four hours. Another expression spelling
alone has no demonstrated route to executable I/O admission. Shared map
identity/lifetime and site premises also remain unresolved independently
of the ordinary verifier. Preserve this negative result before choosing
the next source mechanism;do not repeat1991 or infer a speedup from it.

R13 historical: first report1987 finished outer0/inner1 with an incomplete
guest. Six requests started;three console completions have no exported
normal captures. All six ordinary/site outcomes are open. Queue success
and console rc0 are not normal acceptance. No version was published or
executed;no Redis timing exists. Full failure evidence is in sites-1987
and r13-result.json. R13 sourcecd221a82c9,host ASan/UBSan1985 and three-root
producer1986 completed0;those are separate from guest admission. There is
no retained OOM cause or particular verifier terminal for this guest.

R12 historical: producer1981 compiled three roots;host ASan/UBSan diagnostic1980
passed. First ordinary/site report1982 completed0:receive rejects-13 for an
unbounded R12 access (212320 processed),send rejects-13 at map end22640
(120403 processed),close verifies2755. Item19 rejects both I/O roots and
leaves close open60. The receive terminal is the final bulk CRLF read after
at+=size;send's terminal is PC213 without a retained source marker. Originals
verify/siteaccept. No component was published,executed or timed. The existing
comparison rewrites changed the diagnostics but did not establish admission.
Complete controls and raw are in sites-1982,r12-result.json and versions.csv.
Circular16MiB traces remain incomplete:true receive187460298/send125718941
bytes. No new permission,Native range contract or verifier budget was added.

R11 historical: r11 producer1977 compiled three roots;host diagnostic1976 passed
ASan/UBSan,including exact versus zero-padded command prefixes. First
ordinary/site report1978 completed0. Receive still rejects-13 at map end22640
(293315 processed),send rejects-13 at the same endpoint (313144 processed),
and close verifies2755. Item19 rejects receive/send and leaves close open.
Originals verify and inherit sites reflexively. No component was published,
executed or timed. Buffer initialization alone has not established admission.
Circular16MiB verbose logs remain incomplete (receive306,062,300 and
send262,604,367 true bytes);ordinary exporter controls separately retain the
complete refusal summaries. Requests,receipts,raw archives,controls and full
site review are in sites-1978 and r11-result.json. The current host diagnostic
is protocol evidence only,not a checker proof or performance measurement.

R10 historical: r10 producer1970 compiled three roots. First ordinary/site report1971
completed0: receive rejects-13 at map end22640 (83558 processed), send now
rejects-13 at map end22640 (313144 processed), and close verifies2755.
Item19 rejects receive/send and leaves close open; none is admitted for
publication. Originals verify and inherit their sites reflexively. Circular
16MiB verbose logs remain incomplete (receive49,529,227 and send262,604,367
true bytes); their tails are diagnostics, not full provenance proofs.
R10's forward compaction changed send's failure from unbounded offset to
map endpoint; ordinary admission is still unresolved. No component has
been published or executed, and there is no Redis performance result.
Full requests, receipts, raw guest archives, separate ordinary controls and
site review are in producer-1970, sites-1971 and r10-result.json. R9 and all
earlier failures remain retained; no image, budget or benchmark changed.

R8 producer1959 compiled three roots; its first ordinary/site report
is 1960. R7 producer1955/report1958 verified tcp_close, rejected receive for
sock-to-tcp_sock extent and send for an unbounded output-buffer offset; all
three site reports rejected. R8 removes unnecessary socket-field reads under
the explicit Redis-only scope and expresses both buffer capacities without
unsigned subtraction wrap. Report1960 completed: close again verified; recv/send normal controls
rejected -13, while their log15 attempts returned ENOSPC -28 and were
truncated. Shared parallel stderr retains a map-end access and an unbounded
R5 access; it does not establish which root owns each terminal. All site
reports reject. Full raw and diagnostic limits remain in sites-1960 and
r8-result.json. Report1963 uses the same objects after the named collection
repair362e80e2ae: separate unchanged-exporter logs attribute the map endpoint
failure (value_size22640/off22640/size1;83558 processed) to receive and the
unbounded R5 access (57657 processed) to send. Both normal loads return-13;
close again verifies2755. The verbose I/O logs remain truncated/ENOSPC;
those are separate from the complete ordinary summaries. All three site
reports still reject. Full control logs and raw are in sites-1963 and
r8-control-result.json. No candidate has been published or executed.

R5 producer1950/report1951 verified close, rejected receive for nullable
msg_get_inq and send for a misaligned iov_iter aggregate copy. R6 producer1954
compiled the read/iterator repair but was superseded before admission: exact
Redis7.2.5 benchmark source exposed CONFIG GET preflight permanently disabling
the cache. R7 forwards/invalidate/waits for its two read-only queries; the
existing protocol diagnostic1957 passed with ASan/UBSan. R1-R4 failures remain
in versions.csv and their retained reports. Details follow for r1 only.
No Redis throughput/p99 cohort or cache-hit witness exists yet.

Question: can a Redis-cgroup specialization serve small cached GETs after TCP
and improve the unchanged application workload? The first proposed component
compiled, but none of its three changed entry bodies could be loaded. There
is no execution or performance result.

Setup: will, frozen kernel c6426300d83284b1a41d6fc039ca20944912e017,
the existing `edit-loop-native` configuration and producer, unchanged Native
image. Source commit 60185e40e7 supplies `protocol.h`, `state.h` and the
`tcp_recvmsg`, `tcp_sendmsg`, `tcp_close` replacements. Only one flat changed
`net/ipv4/tcp.c` is compiled with its existing Kbuild recipe. No kernel, image,
compiler, verifier or JIT was rebuilt. Item 6 Redis cycle samples directly
contain the two I/O roots; `selection.csv` keeps all cycle observations and
the absence-of-sample boundary. The cleanup root still lacks an entry witness.

Producer 1937/trial1795744497392177355 completed rc 0 with three entries.
Normal/site replay 1938/trial1795744678658377473 completed rc 0 as a diagnostic
job, with six load attempts and no program attachment or execution. Its guest
used the existing 6144 MiB, four CPUs, four loader workers and 60-second CPU
limit. Job success means the report completed, not that the candidate loaded.

| Entry | Image original normal/site | Candidate normal | Candidate site |
|---|---|---|---|
| tcp_recvmsg | verified / accepted | -ENOENT: `uc1_redis_mutex`; 0 instructions processed | rejected: normal-load control |
| tcp_sendmsg | verified / accepted | -ENOENT: `uc1_redis_disabled`; 0 instructions processed | rejected: normal-load control |
| tcp_close | verified / accepted | -ENOENT: `uc1_redis_mutex`; 0 instructions processed | rejected: normal-load control |

The original loads processed 187, 14 and 39 instructions respectively. The
candidate first diagnostics are actual `ldimm64 failed to find the address
for kernel symbol` messages. They are relocation failures before body
analysis, not a verdict about pointer safety, loop termination or correctness
of the cache. `versions.csv` keeps these categories distinct. The site report
rejects because its unchanged normal-load control rejects; it does not prove
all of the changed effects were checked.

The existing storage path explains the failure: `importNativeSymbolRelocations`
in `tools/componentizer/native_set/native_symbol_relocations.h` converts live
mutable C source allocations into `.ksyms` imports. These new globals have no
allocation in the frozen image. `program_storage.h` reserves program storage
for generated callers and excludes C source allocations; readonly constant
pools cannot hold the mutable cache. `image_link.c`'s existing map FD reuse
serves image operation tables. `object_side.h` requires an owner/lifetime
adapter and CONFIG_LIVEPATCH; it is not an installed allocation for this
component. None of these inspected paths directly provides its new shared
state. Borrowing unrelated storage, giving each root a separate cache or
claiming a fabricated Native symbol would not implement this component.

The source's ordering/invalidation argument and application premises remain
in `plan.md`. They are unproven source obligations, including publication
before the first connection, per-connection FIFO completion, cross-connection
mutation exclusion, consistent shared allocation identity, short-send retry
under the actual Redis reader, and cleanup before withdrawal. The host
RESP2 framing check passed with GCC ASan/UBSan; that is no proof of those
obligations, ordinary admission, or kernel execution. No expected benefit is
inferred from sample shares or BMC's different workload.

Conclusion: one component proposed and compiled; three changed roots failed
normal loading because new state has no kernel-symbol address, and all three
site reports rejected on that normal-load control. No candidate was published
or run, and no entry/cache-hit witness or timed cohort was submitted. GET
throughput, p99, values-vs-Redis integrity and time to a kept gain remain
unmeasured. The existing producer must be able to supply coherent shared
component-owned storage before this proposal can proceed under the frozen
image/toolchain constraints. There was no trusted fallback or extra guest
retry after the failure.

Raw paths:
`/workspaces/store/trees/edit-loop-native/raw/redis-tcp-20261127` and
`/workspaces/store/trees/edit-loop-native/raw/redis-tcp-sites-20261127`.
Tracked `producer-1937/` and `sites-1938/` retain requests, receipts, resources,
full diagnostics and source/entry metadata; original raw archives and serial
output remain in place. `result.json` records all three per-entry results.
The application benchmark settings and paper remain unchanged.

Full-history2066/review2067 completed0: all6 verbose histories untruncated. Recv185967/close2755 ordinaryverified;send60462 rejected-13 atPC620,state.h127 value-copy source load. Constant modulo544 lowered to multiply/shift/subtract and index range lost. Candidate site recv5fail439pending/send1fail275pending/close2fail56pending;all original sites accepted. No whole-component admission/publication/execution/timing. Same source2062;diagnostic repair only,not new proposal/cohort. Full evidence sites-2066 and r22-full-log-result.json.

R23 report2072/review2074 completed outer0/export0/launch0;actual kernel OOM killed python3.12(pid74),candidate direct child9/load_infrastructure and no ordinary control terminal. Original verified14/siteaccepted,candidate ordinaryunknown/siteOPEN2. Not safety rejection/admission;no exact failing instruction or loop culprit. Full sites-2072/r23-result retained,no publication/execution/timing. Next structural experiment uses one copy callback/one helper loop,selecting512-body or32-tail addresses per iteration;no budget increase.

Full2066 site blockers separately inspected:recv new B site busy_poll.h47,new C/D sites sock.h1713,and new_shared_write in rc_input helper for rc_shared epoch/disabled;the normalized BTF path is helper argument1,with no demonstrated map-owner correspondence. Close new C/D site refcount.h400. These are retained report failures,not approved premises;standard map IDs observed1997 alone do not discharge helper ownership or Native mutex/lifetime obligations. No checker rule/grant/contract changed. R24 producer2075 completed0/3roots/privatecopycallback128B;firstsend+original report2076 submitted with same settings.

R24 report2076/review2077 outer0:actualguestOOM kills diagnostic Python75,observer68 and exporter71. Originalverified14/siteaccepted,candidate ordinarycontrolABSENT/directchild9/load_infrastructure/siteOPEN2. One-loop source did not recover a terminal;no exact culprit inferred. Fullsites-2076/r24-result retained. Census trace_loads performs direct verbose load before releasing original exporter syscall;the OOM can prevent the ordinarycontrol. Next reuse same objects2075 for candidate-only level4/4MiB direct normal+unchanged exportercontrol,within sameCPU60/6144MiB4CPU4workers/hostAS12GiB. Diagnostic isolation of missing ordinary terminal,not new proposal/performance repeat/siteproof or budget increase.

Normal diagnostic2078 outer0 but actualguestOOM kills Python70/Python67/image_export69 at level4/4MiB;candidate directchild9/load_infrastructure,no exportercontrol or ordinaryterminal. Fullnormal-2078/r24-normal-result retained. Ordinary4MiB still fails to finish,so verbose288MiB allocation alone does not explain OOM;no precise failing PC or source-loop attribution. No new proposal/siteproof/publication/execution/timing. Next structural source step will express outer reply-frame traversal with existing BPF_LOOP,one frame per callback,using original byte count as sufficient iteration count because every successful frame consumes>=1 byte;all incomplete/error/disable paths unchanged.

R25source8011f8cb9e/producer2079 completed0/3roots;output-step472B andvalue-copy128B bothSTB_LOCAL. Existingnormal diagnostic dry1available/unavailable0. Firstcandidate-only ordinarylevel4/4MiB2080submitted;same6144MiB4CPU4workers/CPU60/hostAS12GiB,available25GiB. No ordinary/site outcome inferred from production;recv/close2066 site failures retained. No publication/execution/timing.

R25 ordinary2080 outer0 but actualguestOOM kills Python71/Python68/image_export70 at level4/4MiB;directchild9/load_infrastructure,no exportercontrol/ordinaryterminal. Fullnormal-2080/r25-normal-result retained. Frame iterator did not recover a terminal;no exact loop blame. Stop speculative source edits pending additional trace evidence. Next diagnostic repair retains the same existing logger buffer in a file-backed shared mapping so a killed verifier child does not erase all prefix history;no verdict or resource allowance changes.

2081 actualguestOOM/child9/no ordinarycontrol;unknown remains. Retention repair succeeded:live log compressed12989733 bytes/uncompressed301989888,prefix ends at301989887,fixedbuffer filled. Summary2082 rc0 retained345058 instruction visits/625uniquePC;PC423 visited11030 and numeric PCs387..403 about5512 each. protocol.h44..59 numeric accumulator/line-callback neighborhood repeats;not runtime hotness,complete verifier counts or exact OOM PC. Fullretained-log-2081/r25-retained-log-result kept. Next algorithm separates arbitrary leading-zero scan from at-most-five significant decimal digits;original pre-multiply value>4096 guard mathematically rejects sixth significant digit,so finite unrolling need not add a refusal/cap. No newC yet at this result commit.

R26 host2083 compile0;initial execution could not reserve ASan shadow under host12GiB virtual limit,so no protocol code ran. Named host-only diagnostic repair2084 ran the same binaries without that virtual limit:existing RESP2 framing0 and four parallel numeric differential shards0,total1620547 comparisons/0mismatches,ASan/UBSan silent. This is host parsing evidence only,not kernel map/state/site proof. R26source025eb7ff88 now proceeds through the existing single-component producer;no kernel/image/compiler/verifier/JIT/guest resource or benchmark change. Rawhost files and both requests/receipts retained in protocol-2083-2084.

R26 existingproducer2086 actualrc0/threeTCPentries. ActualboundELF callback emission retained in r26-emitted-callbacks.json;zero parser is private in the I/O bodies. Host differential is not a callback/BTF/ordinary/site proof. No close replay because protocol-only changes do not affect its unchanged implementation/map definitions. First new receive/send ordinary reports remain pending. Fullproducer metadata/request/receipt/resource evidence in producer-2086;all raw objects/logs remain.

2088 r26 ordinary outer0 but actual guestOOM killed Python69/74. Neither recv nor send ordinary terminal/control survived;unknown,not safety rejection or performance loss. Fullnormal-2088/r26-normal-result retained. Coordinator18:50Z asks for the smallest fixed-key,prepopulated single-reply GET path and first end-to-end number;the generic framing/online-fill route is superseded before any performance cohort.

Coordinator18:50Z scope reduction implemented2fd7e25b92:r27 fixed16-bytekey/36-byteGET/264-bytereply snapshot,onlyrecv+close;completeoriginalfallbackandancillary path retained. No mutableNative mutex/cookie/stream/FIFO/sendobserver/onlinefill. Socketmapstateunderoriginalsocklock persists shortsend/consume;firstdelegation blocks thatconnection,close deletesbeforeNativeclose. PrefetchedactualRedisreplies/read-onlyDB0phase;no concurrentmutation coherenceclaim. Existingproducer2090actual0/twoTCPentries,fullproducerrecords retained. Firstnormal/fullsitepending;no publication/execution/GETnumber yet.

R27 report2091/review2092 complete0:both changed roots and originals ordinaryverified;all four verbose logs untruncated(max4113084bytes),no OOM. Standalone item19 still rejects recv3/pending169,close2/pending10. Recv inherited MSG_ERRQUEUE guard differs only redundant u32 nesting at busy-poll/lock sites;close inherited refcount warning site lacks original matched path/guard. Other BTF/map/helper obligations remain pending. No checker/contract/grant changed,no complete site-policy proof claimed. sites.py declares itself report-only and never publication/admission;this diagnostic result is retained beside the kernel ordinary verdict,not introduced as a new runtime gate. Next real preflight uses the existing loader normal-verified mode only,and records its actual verdict/publication/restoration plus actual returned bytes,hits and Redis GET counters before any cohort. No trusted fallback.

Firstpreflight2095 stoppedbeforeguest/loader/client:adapter wrote inputs.json,which existing record_inputs opens exclusively. Fullfailedmetadata/request/receipt/resource retained preflight-2095. Namedrepair changes ONLY adaptermetadata name to prepared.json;existingrecorder/runtime/candidate/benchmark unchanged. No publication or timed arm was consumed. Continue realpreflight in a new raw path preserving all prior files.

Operator18:55Z authority consumed:verifier/site reports never decide publication;trusted runtime default is authorized and verified-first gate removed in ae8d27dee5. Five-pair2097 submitted immediately,no dependency on2096. Existing2096 completed0:actualverified2/trusted0,publication/restoration2/2/errors0;99997 table entries/100001 actualRedis snapshot keys,0mismatches,612353 of1000000 GET replies bypassed Redis (Redis delta387647). Binarywitness firsttwoGETs caused0RedisGETcalls andlivehits2;PING thenGET/fragmentfallback produced2nativeGETcalls,allbytescorrect. Redis shutdown0. Untimed CSV35672.24GET/s,p992.767ms is executionwitness only,notpairedgain. Fullraw/request/receipt/resources retained preflight-2096. Trusted2097 executes unchangedclientforfivepairs;no newtest initiatedduringliteraturesearch.
