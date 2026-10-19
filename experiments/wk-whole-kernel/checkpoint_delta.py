"""Compare immutable named prefixes, preserving own and complete-load stops."""
from collections import Counter
from report import cause


def own(row):
    return row.get('own_body_verdict')=='admitted'


def complete(row):
    return row.get('rc')==0 and row.get('load_verification')=='admitted'


def first_stop(row,scope):
    if scope not in ['own','complete']:
        raise ValueError('unknown verdict scope: '+scope)
    if (own(row)if scope=='own'else complete(row)):
        return ''
    failed=dict(row)
    if failed['compiled']:
        if scope=='complete'and own(row):
            failed['verifier_class']=row.get('load_verifier_class')or row.get('load_verification')or'not_checked'
            failed['verifier_message']=row.get('load_verifier_message','')
        else:
            failed['verifier_class']=row.get('verifier_class')or row.get('verification')or'not_checked'
    return cause(failed)


def compare(before,after,busybox=(),scheduler=()):
    """Inputs contain the same canonical originals; auxiliary rows stay out."""
    old={r['function']:r for r in before}
    if len(old)!=len(before):raise ValueError('duplicate earlier original')
    names=[r['function']for r in after]
    if len(set(names))!=len(names):raise ValueError('duplicate current original')
    if not set(names)<=old.keys():raise ValueError('unmatched current original')
    joined=[]
    for current in after:
        name=current['function'];prior=old[name]
        row=dict(function=name,BusyBox=int(name in busybox),scheduler=int(name in scheduler))
        for prefix,source in [('before',prior),('after',current)]:
            row.update({prefix+'_compiled':int(source['compiled']),
                        prefix+'_own':int(own(source)),prefix+'_complete':int(complete(source)),
                        prefix+'_own_verdict':source.get('own_body_verdict','not_checked'),
                        prefix+'_own_cause':first_stop(source,'own'),
                        prefix+'_complete_cause':first_stop(source,'complete'),
                        prefix+'_own_PC':source.get('verifier_instruction'),
                        prefix+'_load_PC':source.get('load_verifier_instruction')})
        joined.append(row)
    summary=[];advances=[]
    for label,population in [('published prefix',joined),
                             ('BusyBox in prefix',[r for r in joined if r['BusyBox']]),
                             ('scheduler in prefix',[r for r in joined if r['scheduler']])]:
        record=dict(scope=label,common_functions=len(population))
        for field in ['compiled','own','complete']:
            for prefix in ['before','after']:
                record[prefix+'_'+field]=sum(r[prefix+'_'+field]for r in population)
        for scope in ['own','complete']:
            record['newly_'+scope+'_admitted']=sum(not r['before_'+scope]and r['after_'+scope]for r in population)
            record[scope+'_admission_lost']=sum(r['before_'+scope]and not r['after_'+scope]for r in population)
            record[scope+'_cause_changed']=sum(r['before_'+scope+'_cause']!=r['after_'+scope+'_cause']for r in population)
            classes=Counter(r['before_'+scope+'_cause']for r in population if not r['before_'+scope]and r['after_'+scope])
            advances.extend(dict(scope=label,verdict=scope,previous_cause=c,now_admitted=n,
                                 interpretation='same-name admission crosses this prior stop; recipe effects not isolated')
                            for c,n in classes.most_common())
        record['first_PC_changed']=sum((r['before_own_PC'],r['before_load_PC'])!=(r['after_own_PC'],r['after_load_PC'])for r in population)
        summary.append(record)
    return joined,summary,advances


"""Compare immutable published prefixes with the preceding completed epoch."""
from pathlib import Path
from collections import Counter
import argparse,csv,gzip,json,os,sys,time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(Path(__file__).parent))
from object_closure import published_rows
from report import owner
from scheduler_kinds import KINDS,kind
from runtime.measurement import table
from publication import locked,submit_locked


def render(before,after):
    prior,terminal=published_rows(before)
    if terminal['counts']['pending']:
        raise ValueError('baseline must be a completed census')
    current,snapshot=published_rows(after)
    busybox={r['function']for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
    scheduler={r['function']for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open())if r['module']=='kernel/sched'}
    joined,counts,advances=compare(prior,current,busybox,scheduler)
    out=ROOT/'experiments/wk-whole-kernel/open-image'/after.name/'delta'
    out.mkdir(exist_ok=True)
    raw=after/'delta';raw.mkdir(exist_ok=True)
    causes=Counter()
    for row in current:
        cause=first_stop(row,'complete')
        if cause.startswith(('assembly:','assembly_abi:','assembly_decode:')):cause='assembly: inline asm'
        if cause:causes[cause]+=1
    classes=[dict(cause=c,functions=causes[c],owner=owner(c,[]))for c in sorted(set(causes)|{'assembly: inline asm','codegen: unimplemented opcode','dependency not compiled'},key=lambda c:(-causes[c],c))]
    kinds=[]
    for label in KINDS:
        selected=[r for r in joined if r['scheduler']and kind(r['function'])==label]
        kinds.append(dict(kind=label,measured_functions=len(selected),own_gained=sum(not r['before_own']and r['after_own']for r in selected),own_lost=sum(r['before_own']and not r['after_own']for r in selected),complete_gained=sum(not r['before_complete']and r['after_complete']for r in selected),complete_lost=sum(r['before_complete']and not r['after_complete']for r in selected)))
    regressions=[]
    for row in joined:
        for verdict in ['own','complete']:
            if row['before_'+verdict]and not row['after_'+verdict]:
                cause=row['after_'+verdict+'_cause']
                regressions.append(dict(function=row['function'],verdict=verdict,scheduler=row['scheduler'],BusyBox=row['BusyBox'],cause=cause,first_PC=row['after_own_PC'if verdict=='own'else'after_load_PC'],owner='P/V'if'not a scalar'in cause else owner(cause,[])))
    # Batches are immutable. Freeze the exact prefix indices, not a later live view.
    (raw/'input-prefixes.json.gz').write_bytes(gzip.compress(json.dumps(dict(before=str(before.relative_to(ROOT)),after=str(after.relative_to(ROOT)),baseline=terminal,current=snapshot)).encode(),mtime=0))
    (raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    with locked(ROOT)as phase:
        previous_tables=set(out.glob('*.csv'))
        for name,rows in [('functions',joined),('counts',counts),('complete-first-causes',classes)]:table(out,name,rows)
        table(out,'scheduler-kinds',kinds)
        table(out,'regressions',regressions,['function','verdict','scheduler','BusyBox','cause','first_PC','owner'])
        table(out,'admitted-past-class',advances,['scope','verdict','previous_cause','now_admitted','interpretation'])
        c,b=counts[:2]
        analysis=out/'analysis.md'
        first='functions.csv'if(out/'functions.csv').exists()else'functions-01.csv'
        analysis.write_text('# Matched published epoch prefix\n\nRaw comparison inputs: `'+str(raw.relative_to(ROOT))+'/input-prefixes.json.gz`;actual immutable verifier rows remain in both cited epochs\' `batches/NNNN/per-function.jsonl.gz`. This performs0 new compiler/KVM/link calls;it reads the existing receipts. Baseline `'+before.name+'` is complete;current `'+after.name+'` covers'+str(len(current))+'/20,965 originals. Suffix names remain pending,not losses. Recipes differ;movement isnot attributed to one compiler rule.\n\n[Counts](counts.csv),[every matched name,first cause andinstruction position]('+first+'),[admissions past prior classes](admitted-past-class.csv),[cause-only ranking](complete-first-causes.csv). Own-body admission andcomplete load remain separate;checked native imports do not establish source-equivalent all-eBPF closure. Inline asm,unimplemented opcode anddependency-not-compiled are explicit cause rows even atzero. Canonical inputs are borrowed;both epochs use the same runtime358 image,4CPU/4GiB,unchanged1M budget andinherited2048 subprogram cap versus upstream256.\n')
        analysis.write_text(analysis.read_text()+'\nInitial host readback catches two CSV-helper details:small tables use the unsuffixed filename,andempty tables require an explicit schema. The reader now resolves the actual part andretains an empty advancement header. A fixed64-row host check also ran afterthe live prefix had advanced to128;qualified readback captures tables andprefix under the existing publication lock. These reporting corrections change no compiler/verifier flag. [Initial bounded readback](initial-readback.csv).\n')
        if(out/'null-guard-normalization.csv').exists():
            analysis.write_text(analysis.read_text()+'\n[NULL-guard cause normalization](null-guard-normalization-counts.csv) merges root-name/clipping variants of the exact undefined-source refusal;[every affected name](null-guard-normalization.csv) retains unchanged verdicts andinstruction positions. This reporting correction supplies0 admissions and0 compiler/KVM calls.\n')
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';body=status.read_text();prefix='**Current epoch prefix:**'
        line=(prefix+f' {len(current):,}/20,965 measured;{c["after_compiled"]:,} compiled/{c["after_own"]:,} own/{c["after_complete"]:,} complete loads. Matched own +{c["newly_own_admitted"]}/−{c["own_admission_lost"]},complete +{c["newly_complete_admitted"]}/−{c["complete_admission_lost"]};{c["first_PC_changed"]} position changes. BusyBox matched{b["common_functions"]}:own +{b["newly_own_admitted"]}/−{b["own_admission_lost"]},complete +{b["newly_complete_admitted"]}/−{b["complete_admission_lost"]}. [First stops andcrossed classes](open-image/'+after.name+'/delta/analysis.md).')
        logic=next(r for r in kinds if r['kind']=='scheduler logic and initialization')
        wrappers=next(r for r in kinds if r['kind']=='trace-forwarding wrappers')
        line+=f' Scheduler logic +{logic["own_gained"]}/−{logic["own_lost"]};trace wrappers +{wrappers["own_gained"]}/−{wrappers["own_lost"]}. [Losses, stops andowners](open-image/'+after.name+'/delta/regressions.csv).'
        lines=body.splitlines();index=next((i for i,l in enumerate(lines)if l.startswith(prefix)),None)
        if index is None:lines.extend(['',line])
        else:lines[index]=line
        status.write_text('\n'.join(lines)+'\n')
        paths=[analysis,status,*out.glob('*.csv'),Path(__file__)]
        submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],removed=[str(p.relative_to(ROOT))for p in previous_tables-set(out.glob('*.csv'))],note='WK compares actual immutable published epoch prefixes by canonical name,own/load cause andinstruction position;pending suffix isnot a loss. Reporting only,0 new compiler/KVM/link calls.')
    return snapshot


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('before',type=Path);p.add_argument('after',type=Path);p.add_argument('--watch',action='store_true');a=p.parse_args()
    seen=None;loaded=Path(__file__).stat().st_mtime_ns
    while True:
        if a.watch and Path(__file__).stat().st_mtime_ns!=loaded:os.execv(sys.executable,sys.orig_argv)
        publication=a.after/'stream-publication.json.gz'
        if publication.exists():
            state=json.loads(gzip.decompress(publication.read_bytes()))
            if state['batch']!=seen:
                result=render(a.before.resolve(),a.after.resolve());seen=result['batch'];print(json.dumps(result['counts']),flush=True)
                if not result['counts']['pending']:return
        if not a.watch:return
        time.sleep(30)


if __name__=='__main__':main()
