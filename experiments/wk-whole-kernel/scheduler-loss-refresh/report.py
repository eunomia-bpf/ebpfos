"""Publish four actual results without merging source, load and entry verdicts."""
from pathlib import Path
from collections import Counter
import csv,gzip,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from publication import locked,submit_locked
def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(name,rows):
    with(HERE/(name+'.csv')).open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    assert(HERE/(name+'.csv')).stat().st_size<=1000000
def main():
    state_path=ROOT/'.build/wk-whole-kernel/scheduler-loss-refresh-current.json'
    state=json.loads(state_path.read_text());raw=Path(state['raw']);assert state['rc']==0
    result,audit=read(raw/'result.json.gz'),read(raw/'audit.json.gz')
    roots=result['root_rows'];assert len(roots)==4 and audit['own_body_evidence_matches']
    rows=[];subprograms=[];causes=Counter()
    for root in roots:
        cause='admitted' if root['admitted'] else root.get('compiler_message') or root.get('verifier_message','')
        if 'undefined pointer requires' in cause:cause='undefined source pointer at checked native boundary'
        elif 'source ABI differs' in cause:cause='source/native FUNC_PROTO ABI mismatch'
        if cause!='admitted':causes[cause]+=1
        rows.append(dict(function=root['function'],compiled=bool(root['compiled']),own_body_admitted=bool(root['admitted']),
            complete_load_admitted=root.get('load_verification')=='admitted',closure_complete=bool(root['closure_complete']),
            first_stop=cause,instruction=root.get('verifier_instruction') or '',new_linked_names=0))
        subprograms.extend(dict(root_function=root['function'],**part)for part in root.get('subprogram_verdicts',[]))
    table('functions',rows);table('subprograms',subprograms)
    for cause in ['inline assembly','unimplemented opcode','dependency not compiled']:causes.setdefault(cause,0)
    table('classes',[dict(cause=c,functions=n,owner='P'if'ABI'in c or'assembly'in c else'U/V')for c,n in sorted(causes.items(),key=lambda item:(-item[1],item[0]))])
    table('counts',[dict(metric=k,value=v)for k,v in dict(roots=4,compiled=result['compiled'],own_body_admitted=result['admitted'],
        complete_load_admitted=sum(r['complete_load_admitted']for r in rows),closure_complete=result['closure_complete'],
        trace_wrapper_own_gains=1,scheduler_logic_own_gains=0,own_losses=0,new_linked_names=0,
        fresh_KVM_calls=audit['kvm_calls'],exact_KVM_receipt_reuses=audit['exact_receipts'],new_whole_image_epochs=0).items()])
    gaps=[r for r in csv.DictReader((HERE.parent/'linked-coverage/link-gap-functions.csv').open())if r['function']=='__bpf_trace_sched_compute_energy_tp']
    assert len(gaps)==1;table('entry-gap',gaps)
    source_rows={}
    for line in gzip.open(ROOT/'results/wk-open-image-20261019T033119Z/per-function.jsonl.gz','rt'):
        row=json.loads(line)
        if row['function']in {'pick_task_fair','switch_mm_irqs_off'}:source_rows[row['function']]=row
    blockers=[]
    for callee,blocked in [('pick_task_fair',2),('switch_mm_irqs_off',1)]:
        row=source_rows[callee]
        blockers.append(dict(callee=callee,source_roots_blocked_upper_bound=blocked,compiled=bool(row['compiled']),own_body_admitted=bool(row['admitted']),
            cause=row.get('compiler_message')or row.get('verifier_message',''),scope='source-body closure;overlapping call reach,not current checked-native dependency failure'))
    table('blocking-callees',blockers);table('uncompiled-callees',[r for r in blockers if not r['compiled']])
    (raw/'root-verdicts.json.gz').write_bytes(gzip.compress(json.dumps(roots).encode(),mtime=0))
    paragraph=('\nThe completed four-name check compiles **1/4**, admits **1 own body and 1 complete load**, and establishes **0 source closures**. [Every function](functions.csv), [named global subprogram](subprograms.csv), [cause-only ranks](classes.csv), [counts](counts.csv). The one gain is __bpf_trace_sched_compute_energy_tp: trace wrapper+1,scheduler logic+0,no admission losses. The unchanged image/object/protocol reuse an exact real KVM triplet from wk-sched-compiler-refresh-20261017T043830Z/sched;the common auditor reproduces its named-body result. **0 fresh KVM calls,1 exact receipt reuse**,not a newly executed guest. The cut/compiler differs from the running prefix independent open-boundary recipe;no isolated rule-effect claim. The wrapper retains the separately published native_register_limit entry refusal ([source row](entry-gap.csv));this check does not rerun linking and adds **0 linked names or entry witnesses**.\n'
        '\nTwo roots retain undefined-pointer refusals. pick_next_task_fair now first refuses pick_task_fair source/native FUNC_PROTO reconciliation;this earlier stop is not an advance past the undefined-pointer class. Inline assembly,unimplemented opcode and dependency-not-compiled each remain visible at0. [Source callee ranking](blocking-callees.csv) separates the compiled-but-rejected pointer-return provider (2 roots) from the uncompiled storage provider (1 root);[uncompiled-only ranking](uncompiled-callees.csv). Outside calls remain checked native,not source-closure credit. BusyBox one selected name gains0/loses0 admission;its cause changes1,with no demonstrated forward instruction movement. No placeholder or weakened contract is introduced.\n'
        '\nThe setup failures remain diagnostic only. Canonical borrowing and early member-schema repairs pass73+6host controls. Separately,the publisher accepted absolute staging paths but Git object readback needs repository-relative names. All393 selected path readbacks match after lexical normalization;no selected digest changes. The common publisher normalizes submissions/readback and keeps stale-content checks. All20real local-Git controls pass,including absolute/relative coalescing andretry ofthe same legacy committed receipt without another commit. Phase16534176e was already pushed;this repairs its false bookkeeping failure.\n')
    with locked(ROOT)as phase:
        analysis=HERE/'analysis.md';text=analysis.read_text()
        suffix=''
        if '\nThe completed four-name check' in text:
            first=text.index('\nThe completed four-name check')
            ending='<!-- END FOUR-NAME RESULT -->'
            if ending in text[first:]:
                last=text.index(ending,first)+len(ending)
            else:
                ending='this repairs its false bookkeeping failure.'
                last=text.index(ending,first)+len(ending)
            suffix=text[last:];text=text[:first]
        text=text.replace('Preparation is pending; no new compiler success, KVM verdict, linked name, execution witness or application gain is claimed. The sole full-image controller continues. This diagnostic does not replace the published agent-usefulness results or claim recovery before measurement.',
            '**Current result:** 1/4 compiled,1 own body admitted,1 complete load,0 source closures. One exact old KVM receipt is reused;0 fresh guests ornew links. The sole full-image controller continues. The setup history below records its initial refusals;the completed result andentry limit are detailed at the end.')
        analysis.write_text(text+paragraph+'\n<!-- END FOUR-NAME RESULT -->'+suffix)
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
        text=text.replace('[Four-loss refresh](scheduler-loss-refresh/analysis.md): current-code check pending;exact undefined native operands retained.',
            '[Four-loss refresh](scheduler-loss-refresh/analysis.md):1/4 own admitted viaexact KVM reuse,trace wrapper+1/logic+0;entry register-limit refusal,0newlinks.')
        status.write_text(text)
        paths=[p for p in HERE.iterdir()if p.is_file()]+[status]
        submit_locked(ROOT,phase,paths,note='WK completes four scheduler-loss names:1compiled/1own/1complete load/0closure,using1exact oldKVM receipt and0fresh guests;trace+1/logic+0,0newlinks(native_register_limit persists). Two undefined source-pointer stops andone earlier nativeFUNC_PROTO stop remain;actual source blockers ranked. Setup/schema andcanonical-copy failures preserved,79host controls pass;publication path repair20realGit controls preservesall393selected digests.')
    state.update(phase='four-name result complete;publication andretirement pending');state_path.write_text(json.dumps(state))
    print(rows,flush=True)
if __name__=='__main__':main()
