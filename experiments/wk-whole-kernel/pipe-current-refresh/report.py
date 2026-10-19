"""Read all named bodies, closures and first causes in the pipe cut."""
from pathlib import Path
from collections import Counter,defaultdict
import csv
import gzip
import json
import re
import sys

ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from publication import locked,submit_locked


def read(path):return json.loads(gzip.decompress(path.read_bytes()))


def table(name,rows,fields=None):
    with(HERE/(name+'.csv')).open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    assert(HERE/(name+'.csv')).stat().st_size<=1_000_000


def main():
    state_path=ROOT/'.build/wk-whole-kernel/pipe-refresh-current.json';state=json.loads(state_path.read_text())
    assert state['rc']==0,state
    raw=Path(state['raw']);result=read(raw/'result.json.gz');audit=read(raw/'audit.json.gz')
    assert audit['own_body_evidence_matches'] and result['roots']==44
    roots=result['root_rows'];before={r['function']:r for r in csv.DictReader((HERE/'baseline.csv').open())}
    all_rows=[json.loads(line) for line in gzip.open(raw/'per-function.jsonl.gz','rt')]
    by_name={r['function']:r for r in all_rows}
    causes=Counter();owners={};details=[];functions=[];subprograms=[];delta=[];blocked=defaultdict(set)
    for r in roots:
        name=r['function'];b=before[name];admitted=bool(r['admitted'])
        # The saved blocker list includes transitive source reach, rather than
        # just emitted calls. Rank only observed unresolved load symbols here.
        symbols=re.findall(r"(?:find BTF for extern|bad call relo against|undefined symbol|resolve extern) '([^']+)'",
                           r.get('load_verifier_message',''))
        missing=[n for n in dict.fromkeys(symbols) if n in by_name
                 and not by_name[n]['compiled'] and not by_name[n].get('native_entry')]
        cause=r.get('normalized_cause') or ('admitted' if admitted else r.get('compiler_message')or r.get('verifier_message')or r.get('verification','not checked'))
        if 'unsupported inline assembly'in cause or'unsupported inline asm'in cause:cause='inline asm'
        elif'unimplemented opcode'in cause or'unsupported LLVM opcode'in cause:cause='unimplemented opcode'
        elif cause.startswith('dependency not compiled'):cause='dependency not compiled'
        if missing and r.get('own_body_verdict')=='not_checked':cause='dependency not compiled'
        failure_owner='U' if missing and all(by_name[n].get('compiler_stage')=='kernel-globals' for n in missing) else r.get('owner','')
        if not admitted:causes[cause]+=1;owners[cause]=failure_owner
        row=dict(function=name,compiled=bool(r['compiled']),own_body_verdict=r.get('own_body_verdict','not_checked'),
            own_body_admitted=admitted,complete_load_admitted=r.get('load_verification')=='admitted',
            closure_complete=bool(r['closure_complete']),cause=cause,instruction=r.get('verifier_instruction',''),
            load_first_stop=r.get('load_verifier_message',''),load_instruction=r.get('load_verifier_instruction',''),
            owner=failure_owner,dependency_status='dependency not compiled' if missing else '',new_linked_names=0)
        functions.append(row)
        delta.append(dict(function=name,before_compiled=b['compiled'],after_compiled=row['compiled'],
            before_own=b['own_body_admitted'],after_own=admitted,before_complete_load=b['complete_load_admitted'],
            after_complete_load=row['complete_load_admitted'],before_cause=b['compiler_message']or b['verifier_message'],
            after_cause=cause,before_instruction=b['instruction'],after_instruction=row['instruction'],
            scope='same original names; complete pipe cut/newer compiler differ from frozen independent open-boundary baseline; no isolated rule effect'))
        subprograms.extend(dict(root_function=name,**p)for p in r.get('subprogram_verdicts',[]))
        for callee in missing:blocked[callee].add(name)
        if not admitted:details.append(dict(function=name,normalized_cause=cause,compiler_stage=r.get('compiler_stage',''),
            compiler_message=r.get('compiler_message',''),verifier_message=r.get('verifier_message','')))
    for c in ['inline asm','unimplemented opcode','dependency not compiled']:causes.setdefault(c,0)
    table('functions',functions)
    table('subprograms',subprograms,fields=['root_function',*list(subprograms[0])[1:]] if subprograms else ['root_function','function','subprogram','verdict','message','instruction'])
    table('classes',[dict(cause=c,functions=n,owner=owners.get(c,'P/U/V/SC'))for c,n in sorted(causes.items(),key=lambda item:(-item[1],item[0]))])
    table('first-stop-details',details,fields=list(details[0])if details else ['function','normalized_cause','compiler_stage','compiler_message','verifier_message'])
    blockers=[dict(callee=n,functions_blocked=len(names),blocked_roots=';'.join(sorted(names)),
        compiled=False,first_stop=by_name.get(n,{}).get('compiler_message','body not compiled'),
        scope='observed unresolved load symbol with uncompiled real source body; excludes source reach')for n,names in sorted(blocked.items(),key=lambda item:(-len(item[1]),item[0]))]
    table('uncompiled-callees',blockers,fields=list(blockers[0])if blockers else ['callee','functions_blocked','blocked_roots','compiled','first_stop','scope'])
    table('delta',delta)
    own_gains=[r['function']for r in delta if r['before_own']=='False' and r['after_own']]
    own_losses=[r['function']for r in delta if r['before_own']=='True' and not r['after_own']]
    compiled_gains=[r['function']for r in delta if r['before_compiled']=='False' and r['after_compiled']]
    compiled_losses=[r['function']for r in delta if r['before_compiled']=='True' and not r['after_compiled']]
    # Cached receipt archives are not guest launches; actual command files are.
    fresh_root_verdicts=sum(not r.get('verdict_cached',False) and r.get('verdict_cache_key')is not None for r in roots)
    reused_root_verdicts=sum(bool(r.get('verdict_cached')) for r in roots)
    table('counts',[dict(metric=k,value=v)for k,v in dict(roots=44,compiled=result['compiled'],own_body_admitted=result['admitted'],
        complete_load_admitted=sum(r['complete_load_admitted']for r in functions),closure_complete=result['closure_complete'],
        own_gained=len(own_gains),own_lost=len(own_losses),compiled_gained=len(compiled_gains),compiled_lost=len(compiled_losses),
        root_verdicts_fresh=fresh_root_verdicts,root_verdicts_reused=reused_root_verdicts,
        actual_KVM_attempts=len(list((raw/'kvm').glob('*.serial.gz'))),
        audited_complete_triplets=audit['complete_triplets'],metadata_audit_KVM_calls=0,new_linked_names=0).items()])
    guest_attempts=len(list((raw/'kvm').glob('*.serial.gz')))
    paragraph=(f'\n<!-- CURRENT PIPE READBACK -->\nThe complete 44-name cut compiles **{result["compiled"]}**, admits **{result["admitted"]} own bodies** and '
        f'**{sum(r["complete_load_admitted"] for r in functions)} complete loads**, with **{result["closure_complete"]} closure-complete roots** (checked native set satisfied). '
        '[Every function](functions.csv), [named global subprograms](subprograms.csv), [cause-only ranks](classes.csv), '
        '[actual uncompiled callee blockers](uncompiled-callees.csv). '
        f'Matched original names: compiled +{len(compiled_gains)}/−{len(compiled_losses)}, own +{len(own_gains)}/−{len(own_losses)}. '
        '[Every first stop and position](delta.csv) is retained. The newer compiler and complete source-unit cut both differ from the baseline, so this is not an isolated rule effect. '
        f'Root verdicts reuse {reused_root_verdicts} exact receipts and freshly check {fresh_root_verdicts}; '
        f'{guest_attempts} actual KVM attempts are recorded by compressed serial/command outputs. '
        f'The audit replays {audit["complete_triplets"]} complete archived triplets with zero additional KVM calls. '
        'No entry switch or application execution is credited: zero new linked names. Compiled closures do not establish source equivalence or live entry execution. '
        'Inline asm, unimplemented opcode and dependency-not-compiled remain explicit rows, including zero counts. '
        'Two unresolved do_pipe2 calls are dependency-not-compiled; their original libbpf BTF failures remain in the load-first-stop column. '
        'The saved source-reach blocker list is not an emitted-call ranking. The initial observer is compressed in initial-source-reach-observer.tar.gz under raw. '
        'The full-image compiler/controller remains unchanged.\n<!-- END CURRENT PIPE READBACK -->\n')
    with locked(ROOT)as phase:
        p=HERE/'analysis.md';text=p.read_text();a,b='<!-- CURRENT PIPE READBACK -->','<!-- END CURRENT PIPE READBACK -->'
        text=text.replace('The current compiler/verifier measurement is running; completed readback appears below when available.',
                          'The compiler/verifier measurement is complete; the archived-triplet audit and readback are below.')
        if a in text:
            first,rest=text.split(a,1);_,last=rest.split(b,1);text=first.rstrip()+paragraph+last
        else:text+=paragraph
        p.write_text(text)
        status=HERE.parent/'STATUS.md';text=status.read_text()
        # Keep the one-page text intact; place the diagnostic beside its existing short scope note.
        lines=text.splitlines();index=next(i for i,line in enumerate(lines)if'[Four-loss refresh]'in line)
        lines[index]=lines[index].split(' [Current pipe cut](')[0]+f' [Current pipe cut](pipe-current-refresh/analysis.md): {result["compiled"]}/44 compiled, {result["admitted"]} own, {result["closure_complete"]} closures; 0 new links.'
        status.write_text('\n'.join(lines)+'\n')
        submit_locked(ROOT,phase,[p for p in HERE.iterdir()if p.is_file()]+[status],
            note=f'WK complete pipe cut:44names,{result["compiled"]}compiled/{result["admitted"]}own/{result["closure_complete"]}closures;actual body/load causes anduncompiled dependencies ranked;own+{len(own_gains)}/-{len(own_losses)} withchanged cut/compiler,0newlinks. No source-placeholder,verifier orbudget change.')
    state.update(phase='complete pipe cut readback; publication/entry intake pending')
    state_path.write_text(json.dumps(state));print(json.dumps(dict(compiled=result['compiled'],own=result['admitted'],closures=result['closure_complete'])),flush=True)


if __name__=='__main__':main()
