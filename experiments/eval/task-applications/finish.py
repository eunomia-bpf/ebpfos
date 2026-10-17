#!/usr/bin/env python3
"""Publish the failed baseline and a byte-checked compressed derived replay."""
from pathlib import Path
import csv,gzip,json,subprocess,sys,zipfile
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE));import report
s=json.loads((ROOT/'.build/wk-whole-kernel/task-applications-current.json').read_text());w=Path(s['build']);raw=Path(s['raw'])
result=report.extract(raw,HERE)
readback=w/'readback';report.extract(raw,readback)
assert len(list(readback.glob('*.csv')))==6
for p in readback.glob('*.csv'):assert p.read_bytes()==(HERE/p.name).read_bytes()
q=subprocess.run([sys.executable,str(HERE/'test_report.py')],capture_output=True);(raw/'host-controls.txt.gz').write_bytes(gzip.compress(q.stdout+q.stderr,mtime=0));assert q.returncode==0
keep=[p for p in(w/'users').rglob('*')if p.is_file()and not p.is_symlink()]+[w/'controller',w/'controller.cpp']
for p in HERE.glob('*.py'):
 target=w/'readers'/p.name;target.parent.mkdir(exist_ok=True);target.write_bytes(p.read_bytes());keep.append(target)
with zipfile.ZipFile(raw/'replay-inputs.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
 for p in sorted(set(keep)):z.write(p,str(p.relative_to(w)))
with zipfile.ZipFile(raw/'replay-inputs.zip')as z:
 assert not z.testzip()
 for n in z.namelist():assert z.read(n)==(w/n).read_bytes()
 members=len(z.namelist());manifest=json.loads(z.read('users/task-components.json'));assert manifest[0]==manifest[1]and len(manifest[0])==10
report.table(HERE,'readback',[dict(check='actual raw CSV projections reproduce',records=6,passed=True,new_KVM=0),dict(check='compressed derived replay members match',records=members,passed=True,new_KVM=0),dict(check='two target manifests byte-identical',records=10,passed=True,new_KVM=0),dict(check='host false-credit refusal methods',records=4,passed=True,new_KVM=0)])
(HERE/'analysis.md').write_text(f'''# Application baseline stopped on a native-path sort fault

**Acceptance failed; zero matched cost comparisons and zero new linked names.** The first complete native boot passes all90 jobs. The next boot admits20 real compiled graphs (ten unchanged-source exports loaded as two identical copies), but BusyBox `sort` segfaults during the first pipeline in phase0, with both process groups selected to native code. The failure ends before either group first selects a compiled copy. Its root cause is **unknown**: this ordering does not attribute the fault to compiled execution, nor does one successful native boot prove the underlying image/application reliable. The remaining three planned boots were not started. This attempt stops within minutes, rather than sampling until a favorable run appears. [Boots, including not-run arms](arms.csv),[actual failure](failures.csv),[summary](summary.csv).

Raw: `{raw.relative_to(ROOT)}/`, with actual KVM commands, compressed serial logs, kernel logs and output tarballs. No canonical IR/BTF/image is copied. [Saved jobs](jobs.csv) contain90 native jobs and89 resident-boot jobs:88 successful and1 failed. These are **diagnostic spans only**, not a performance sample. The worker records its error at exit; the parent then aborts while its peer still has one final job outstanding. Missing completion and release receipts stay missing. [All selections](selections.csv) preserve ten successful API selections in the partial resident boot; their wall spans do not bound a global pause. No counted boot ran, so actual compiled-entry witnesses are **unmeasured**.

[Twenty named graph admissions](admissions.csv) each have the actual original function's safe verdict and successful loaded target address. These are real derived bodies with their normal checked native callees, not placeholder bodies. All-eBPF closure is unestablished. Target release is unmeasured in the failed resident boot, not a proved leak or successful retirement. The ordinary task manager and target ELFs/authority tables come from RT's pushed derive archive; no runtime, kernel, verifier, field permission, target body or budget changes. The two target manifests are identical. Fresh KVM loading does not add new names already present in the lane union.

[Application inputs](cases.csv): file copy/comparison/archive/extract/find, numeric sort through pipes, and100 BusyBox execs per job. Two process groups coexist, pinned to CPUs0/1. Each group uses native/copy0/native/copy1/native phases, three repetitions per case. Input generation and directory cleanup stay outside the application `CLOCK_MONOTONIC` spans. Both actual boots retain TSC before/after;4 CPUs/2,048MiB and image `{s['image_sha256']}` are unchanged. Inherited subprogram ceiling2048 versus upstream256 and instruction budget1,000,000 remain. Actual scratch filesystem magic is16914836 (`0x01021994`); the experiment does not substitute an ext4 or database workload. Native boot and resident boot differ in graph residency and chronology, so even their complete cells would not isolate a causal compiler cost.

An earlier setup boot stops before all jobs because the minimal guest root lacks `/tmp`. [Initial refusal](initial-refusal.csv) and compressed `kvm-missing-tmp/` receipts preserve it. Creating the parent before timing repairs the harness without mounting another filesystem; it does not repair the later native-path sort fault. The initial controller source/binary are also compressed. There are **three actual KVM boots total**, including this setup refusal, versus two boots with job records.

[Input identities](inputs.csv) retain the corrected controller and unchanged image. [Readback](readback.csv) reproduces all6 diagnostic tables, checks{members} compressed derived replay members byte for byte, and runs4 host controls refusing a missing fault, fabricated completion, missing admission and wrongly attributed compiled phase. These controls make no new KVM calls. Raw analysis, CSV and replay precede cleanup of the owned build. The two most recent **completed** full scoped raw runs remain entry-round5/round4; this stopped diagnostic does not replace either.

This follows the latest real-application usefulness direction, but supplies no changed policy, agent keep/rollback decision, application speedup or PoC8 acceptance. The prior PoC8 attempt remains stopped and unaccepted. The next usefulness prerequisite is a reliable native application baseline and actual counted descendant entry evidence; this failed boot must remain in that accounting. The whole-image census and checked-entry intake continue independently.
''')
s.update(phase='application baseline stopped; native-path sort fault published, no paired pricing',result=result,replay_members=members);(ROOT/'.build/wk-whole-kernel/task-applications-current.json').write_text(json.dumps(s));print(json.dumps(result))
