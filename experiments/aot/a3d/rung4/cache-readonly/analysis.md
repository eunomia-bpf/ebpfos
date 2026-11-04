# Read-only offline cache reuse

## Question

Can the corrected rung 4 lowering reuse the completed Source cache without adding another result set to node storage, while cache misses still produce real outputs? Can completed Source inputs also be compacted while later packaging and binding continue?

## Setup

The existing Cache class already bypasses optional writes after capacity exhaustion. Its existing policy environment now also exposes that bypass as `EBPFOS_WK_CACHE_POLICY=read-only`. Reads and primary outputs outside the cache retain the same implementation. No compiler, verifier or JIT eligibility rule changes. After corrected Native37/global-VAR Source0 completed and native-ABI providers were published, Source IR for already emitted units was also archived. A fresh program.o after provider publication establishes that the unit’s packaging use has ended. Current imports read retained provider load.bc; subsequent binding also re-emits load.bc. All those files, BPF objects, logs and queued Source units remain.

The existing host cache test now checks warm reuse and repeated cold producer calls with primary outputs. The existing KVM verdict-cache control uses Clang 18 BPF syscall fixtures, the retained Native49 image and the current production exporter built through tools.aot.build_export. config.json records exact image/driver hashes and raw receipts. Existing test functions were extended; no host test was added.

## Results

| Check | Result |
| --- | --- |
| Focused host cache control | Pass, 0.11 s |
| Read-only warm KVM export reuse | Cached relocatable code and actual rejection records preserved |
| Read-only cold KVM verifier/JIT export | Pass; tier/error decisions match the ordinary producer and no cache payload receipts are published |
| Complete focused KVM control | Exit 0, 60.770810 s |
| Completed cache compaction | Content-preserving gzip encoding; Source-referenced allocation below 14 GB; no blob or linked input removed |
| Completed Source emission-copy retirement | Existing retirement helper releases Workspace copies after successful flushed records; all source/lowered IR and logs retained |
| Completed-unit Source IR archive | Pass: xz CRC, exact members, tar comparison and Workspace-copy SHA; 2,170,343,424 net Workspace bytes released |

Initial controls stopped before read-only mode because they required a verbose instruction trace. LIVE commit 07e44e8b93 deliberately removed the AOT-only verbosity override; current production defaults yield statistics-only logs. The test now checks the actual verifier error and preserves rejection text/level through cache reuse, retaining the same programs and tier/JIT checks. The older retained exporter also omitted the rejection text; its failed attempt and subsequent current-exporter attempts remain under the raw run. No preceding passing baseline or breaking cache-policy commit is inferred from those attempts.

The subsequent compaction finished normally. It uses the completed original Source cache manifest, validates each decoded content hash, and atomically replaces a compressed representation only when smaller. Its terminal receipt is results/rung4-isolation/full-source/source-cache-staging-headroom.json. The active corrected Source continues reading the same content-addressed inputs; read-only policy prevents another cache payload set. This is storage handling, not an admission or boot result.

Completed original Source backend copies were subsequently retired through the existing measure.retire_build_outputs helper after their successful records were flushed. The producer finishes the object and its optional cache handling before publishing that record. Production tools.aot.census consumes source.bc and lowered.bc and generates its own packaged objects; those IR inputs and all logs remain. The phase-labelled receipt is results/rung4-isolation/full-source/original-bytecode-copy-retirement.jsonl. This preserves queued and in-progress inputs while releasing regenerable copies. After corrected Source reached terminal returncode 0 with complete receipts, the same policy retired its remaining original emission copies, releasing 6,276,587,520 allocated Workspace bytes at 2026-11-04 07:59 UTC. TEST’s canonical corpus preparation remained active and its separately generated objects were untouched. This storage result does not establish complete A or B. The completed engine’s regenerable Kbuild intermediates were also retired, releasing 656,478,208 allocated single-link bytes; the export image, native object/BTF, tools and SDK remain at their canonical paths. The normal B link recreates these outputs. completed-kbuild-intermediate-retirement.json retains the exact paths.

The completed-unit archive is `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched/completed-source-ir-20261104T110756Z.tar.xz` (839,290,456 bytes). Its raw receipt is `results/rung4-isolation/full-source/completed-source-ir-retirement-20261104T110756Z.json`. It retains the original/lowered Source and prepared/source.bc members with hardlinks; the verified Workspace copy was recorded and fsynced before originals were retired through the existing helper. Its temporary node directory was removed. Before any full census stage1 retry, extract this archive into `/workspaces/IMAGE-inputs/build/rung4-source-aot/build`, then reuse the successful Source0 receipt. No new pipeline or restore tool was added.

## Limits

The host producer is a unit fixture. The KVM control loads and JIT-exports fixed programs; it does not invoke their bodies. It does not establish full corrected Native37 Source completion, all-body loading, AOT boot equivalence or a new verified-definition total. The exporter was built from the shared checkout; no clean-source snapshot is claimed. Read-only policy suppresses optional payload publication, while cache lease/pin bookkeeping and primary run receipts remain necessary. Archive checks establish preserved bytes and storage lifetime only; complete A and B remain pending. A preparation retry requires restoration of the archived IR first.

## Conclusion

The shared offline cache can reuse existing data and produce cold verifier/JIT outputs without growing its payload store. Rung 4 can use this policy for its corrected pipeline while retaining primary outputs on Workspace storage. Its A/B verdicts remain separate pending work.
