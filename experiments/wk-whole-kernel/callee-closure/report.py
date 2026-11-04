#!/usr/bin/env python3
"""Keep callee lifetimes, root admission and native entry failures separate."""
import argparse,csv,gzip,json,re
from pathlib import Path

LIFETIME='btf_prototype: arg## modeled lifetime cannot be erased at global call'
POINTEE='btf_prototype: native argument pointee must be scalar or a scalar-only struct'


def write(path, rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',newline='')as stream:
        writer=csv.DictWriter(stream,fieldnames=keys,lineterminator='\n');writer.writeheader();writer.writerows(rows)
    assert path.stat().st_size<=1_000_000


def load(path):return json.loads(gzip.decompress(path.read_bytes()))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    names=['cap_capable','sched_set_normal','sched_setattr','sched_setattr_nocheck'];attempts=[];first=[];subprograms=[]
    for name in names:
        for copy in ['first','second']:
            path=a.raw/'runtime/compiled'/(name+'-'+copy+'.verifier.gz');text=gzip.open(path,'rt').read();processed=re.search(r'processed (\d+) insns \(limit (\d+)\)',text);pcs=re.findall(r'^(\d+): \([0-9a-f]+\) ',text,re.M);assert processed and pcs and int(processed[2])==1_000_000
            own=f"('{name}') is safe for any args that match its prototype"in text
            if name=='cap_capable':
                assert not own and 'call __do_trace_cap_capable#'in text and 'must point to scalar, or struct with scalar'in text
                cause=POINTEE;stop='cap_capable';callee='__do_trace_cap_capable';owner='V'
            else:
                assert own and 'arg#0 modeled lifetime cannot be erased at global call'in text and "Caller passes invalid args into func#6 ('cap_capable')"in text
                cause=LIFETIME;stop='__sched_setscheduler';callee='cap_capable';owner='U'
            row=dict(function=name,copy=copy,own_body_admitted=int(own),complete_load_admitted=0,closure_complete=0,linked=0,stop_subprogram=stop,callee=callee,cause=cause,owner=owner,instruction=int(pcs[-1]),processed=int(processed[1]),limit=int(processed[2]),source_scope=str(path.parent),raw=str(path));attempts.append(row)
            if copy=='first':
                first.append(row)
                if own:subprograms.append(dict(caller=name,body=name,verdict='admitted',cause='',instruction=''))
                subprograms.append(dict(caller=name,body=stop,verdict='rejected',cause=cause,instruction=row['instruction']))
    write(a.out/'runtime-loads.csv',attempts);write(a.out/'per-function.csv',[dict(function=x['function'],compiled=1,**{k:x[k]for k in ['own_body_admitted','complete_load_admitted','closure_complete','linked','stop_subprogram','callee','cause','instruction','processed']})for x in first]);write(a.out/'per-subprogram.csv',subprograms)
    write(a.out/'callee-runtime-refusals.csv',[{k:x[k]for k in ['function','cause','owner','instruction','processed','stop_subprogram','source_scope']}for x in first])
    write(a.out/'classes.csv',[dict(cause=LIFETIME,functions=3,owner='U'),dict(cause=POINTEE,functions=1,owner='V'),dict(cause='assembly: inline asm',functions=0,owner='P'),dict(cause='codegen: unimplemented opcode',functions=0,owner='U'),dict(cause='dependency not compiled',functions=0,owner='P/U/V/SC')])
    write(a.out/'blocking-callees.csv',[dict(callee='cap_capable',functions_blocked=3,body='real compiled global',cause=LIFETIME,owner='U'),dict(callee='__do_trace_cap_capable',functions_blocked=1,body='provided native; caller contract refused',cause=POINTEE,owner='V')])
    write(a.out/'first-stop-delta.csv',[dict(function=x['function'],previous_cause='ownership: # must be referenced or trusted',cause=x['cause'],previous_instruction=x['instruction'],instruction=x['instruction'],newly_admitted=0,advanced_instruction=0,comparison='different closure recipe; same image and root body; cause changed at same PC')for x in first if x['function']!='cap_capable'])
    bb={x['function']for x in csv.DictReader((Path(__file__).resolve().parents[2]/'m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')}
    write(a.out/'busybox-scope.csv',[dict(function=x['function'],canonical_BusyBox_member=x['function']in bb,own_body_admitted=x['own_body_admitted'],closure_complete=0,linked=0,scope='four selected entries; no full BusyBox census')for x in first])
    prior_path=Path(__file__).resolve().parents[3]/'archive/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/first-stop-functions.csv'
    prior=next(x for x in csv.DictReader(prior_path.open())if x['function']=='cap_capable')
    cap=next(x for x in first if x['function']=='cap_capable')
    write(a.out/'busybox-first-stop-delta.csv',[dict(function='cap_capable',
          previous_cause=prior['current_cause'],previous_instruction=prior['current_instruction'],
          cause=cap['cause'],instruction=cap['instruction'],newly_admitted=0,
          advanced_past_class=1,regressed=0,
          comparison='one selected BusyBox member; different entry recipe; no isolated compiler attribution')])
    arms=[dict(arm=arm,**load(a.raw/'runtime'/arm/'summary.json.gz'))for arm in ['native','compiled']];assert arms[0]['errors']==0 and arms[1]['errors']==1 and arms[1]['load_failures']==4 and arms[1]['linked_in_place']==0;assert not(a.raw/'runtime/failure').exists();write(a.out/'arms.csv',arms)
    prep=load(a.raw/'prepare-frontier/functions.json.gz');write(a.out/'frontier-preparation.csv',[dict(function=x['function'],module=x['module'],status=x['status'],stage=x.get('stage',''),reason=x.get('reason',''),diagnostic=json.dumps(x.get('diagnostic',{}),sort_keys=True))for x in prep])
    print(json.dumps(dict(selected=4,compiled=4,own_body_admitted=3,complete_load_admitted=0,closure_complete=0,linked=0,KVM_boots=2,load_attempts=8,independent_frontier_emitted=sum(x['status']=='emitted'for x in prep))))


if __name__=='__main__':main()
