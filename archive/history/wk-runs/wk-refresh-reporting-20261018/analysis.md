# Reporting changes must not schedule another compiler census

Observed scheduling defect:the old compiler-epoch key changes for both real receipt-only commits`d67df550d`and`70d259d82`. Their changes affect the linked ledger,tests and documentation,not source lowering or load inputs. After the12-hour interval,those changes alone could schedule another full inventory traversal. [Actual three-commit comparison](comparisons.csv). No duplicate census is started to demonstrate the bug.

The key now omits four known receipt/supervision-only WK modules and Python test files. All compiler source/header/native-definition inputs,driver/load/cache modules,the scoped controller and kvm_guest remain in the conservative projection. The actual native-storage rule`6650a97c0`still changes the key. Adopted compiler revisions are recomputed with the same projection as current HEAD,so changing the key algorithm itself is not mistaken for changed source. Actual content-addressed compilation/preparation/verdict cache recipes are unchanged;no old receipt is relabeled and no cache bypass,verifier change or budget change occurs.

Nine host methods pass:the two real receipt commits stop triggering epochs;the real compiler change still triggers;synthetic native-header changes remain visible;12-hour cadence,unchanged compiler,reused PID,zombie and live-adoption behavior remain checked. This is a scheduling repair,not evidence that all changed-tool outputs can avoid recompilation or a new compiler/admission gain.

Only the supervisor is replaced. The original compiler PID2569392 and its KVM children continue with frozen`d3897b148618d797a1f1fd06f23584cb01192fb6`,same canonical runtime358 image/BTF/configuration,4CPUs/4GiB and unchanged limits. The replacement adopts the live state and retains the existing minimum12-hour refresh interval. It may refresh after this census completes because actual compiler rules have also changed;receipt changes alone no longer suffice. No new build tree,raw-run directory,compiler process or KVM guest is created by this repair.

Raw host evidence remains under`results/wk-open-image-20261017T055349Z/refresh-reporting-{old-reader.py,before,tests}.gz`(the before/tests files carry `.json.gz`),with the original supervisor argv and actual old/new key observations. Canonical IR/BTF/images are neither copied nor modified. The committed9-test suite and comparison CSV provide the small extract for that existing run.

## Adopted owner and startup correction

[Actual adoption](adoption.csv) retains the same compiler PID2569392 and gives
one replacement supervisor4018512 an exclusive nonblocking lease. A second
claim returns without starting or waiting for a census;the lease releases on
owner exit. The first ad-hoc restart inspected child argv before exec,failed
after spawn and briefly left two adopters. Extra4011979 was stopped before
the original census completed;intermediate4012737 was then replaced by the
leased owner. No duplicate compiler or KVM guest started. The corrected
restart retains its Popen handle and terminates that exact child if readiness
fails. Raw correction:`refresh-reporting-supervisor-correction.json.gz`;
current adoption:`refresh-reporting-adoption.json.gz`;nine host methods,
including the real exclusive-lease/release test,pass.

The first fix commit's push client stalled even after the remote advanced.
An independent bounded ls-remote and ancestry check confirms the actual
remote and local origin/main both contain6f1f71f9e;only then is the stalled
HTTP client terminated. No branch,index,credentials or remote history is
changed. Raw:`refresh-reporting-{git-transport,push-readback}.json.gz`.
Queued WK publication can resume.
