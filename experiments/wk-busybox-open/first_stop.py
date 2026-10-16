"""Compare first observed stops without ordering changed bytecode positions."""
from collections import Counter
import csv
import gzip
import io
import json


def rows(raw, names):
    all_rows=[]
    with gzip.open(raw/'per-function.jsonl.gz','rt') as stream:
        for line in stream:
            row=json.loads(line)
            all_rows.append(row)
    graph_path=raw/'functions.tsv.gz'
    if graph_path.is_file():
        from report import dependency_rank
        graph={r['function']:r for r in csv.DictReader(io.StringIO(
            gzip.decompress(graph_path.read_bytes()).decode()),delimiter='\t')}
        dependency_rank(all_rows,graph,set(names))
    result={row['function']:row for row in all_rows if row['function'] in names}
    if result.keys()!=set(names): raise ValueError('first-stop comparison requires every named root')
    return result


def stop(row, normalize):
    if row.get('native_entry'):
        return dict(phase='native',cause='native body; no eBPF credit',instruction=None,function=row['function'],level=None)
    if row.get('admitted'):
        return dict(phase='admitted',cause='admitted',instruction=None,function=row['function'],level=3)
    if not row.get('compiled'):
        phase,level='compiler',0
    elif row.get('own_body_verdict')=='rejected':
        phase,level='own_body',2
    else:
        phase,level='load_or_dependency',1
    instruction=row.get('verifier_instruction')
    if instruction is None and phase=='load_or_dependency':instruction=row.get('load_verifier_instruction')
    cause=normalize(row)
    return dict(phase=phase,cause=cause,instruction=instruction,
                function=row.get('failed_subprogram') or row['function'],level=level)


def compare(before, after, normalize):
    if before.keys()!=after.keys():raise ValueError('first-stop cohorts differ')
    records=[];counts=Counter();classes=Counter()
    for name in sorted(before):
        old=stop(before[name],normalize);new=stop(after[name],normalize)
        if not before[name].get('admitted') and after[name].get('admitted'):
            movement='newly admitted'
        elif before[name].get('admitted') and not after[name].get('admitted'):
            movement='regressed'
        elif old['level'] is not None and new['level'] is not None and new['level']>old['level']:
            movement='advanced phase'
        elif old['level'] is not None and new['level'] is not None and new['level']<old['level']:
            movement='regressed'
        elif (old['phase'],old['cause'])!=(new['phase'],new['cause']):
            movement='changed stop; direction unestablished'
        elif old['instruction']!=new['instruction']:
            movement='position changed; direction unestablished'
        else:movement='unchanged first stop'
        counts[movement]+=1
        if movement=='advanced phase':classes[old['phase'],old['cause']]+=1
        record=dict(function=name,movement=movement)
        for arm,s in [('previous',old),('current',new)]:
            record.update({arm+'_'+k:s[k] for k in ['phase','cause','instruction','function']})
        records.append(record)
    groups=[dict(previous_phase=p,previous_cause=c,functions=n)
            for (p,c),n in sorted(classes.items(),key=lambda x:(-x[1],x[0]))]
    return records,dict(counts),groups


def write(raw, previous, output, names, normalize, table):
    records,counts,classes=compare(rows(previous,names),rows(raw,names),normalize)
    table(output/'first-stop-functions.csv',list(records[0]),records)
    table(output/'first-stop-classes.csv',['previous_phase','previous_cause','functions'],classes)
    table(output/'first-stop-counts.csv',['movement','functions'],
          [dict(movement=k,functions=v) for k,v in sorted(counts.items())])
    return counts,classes


def status_summary(counts, classes):
    def label(cause):
        for text,name in [('unmaterialized native function address','native-address'),
                          ('source ABI differs','native-ABI'),('unsupported argument ABI','argument-ABI'),
                          ('component unit source type mismatch','unit-type'),
                          ('component unit ABI mismatch','unit-ABI'),
                          ('unresolved extern or call binding','native-binding'),
                          ('VAR dummy_ksym','static-VAR'),
                          ('type=map_value expected=','entry-trust'),('processed # insns','verifier-work')]:
            if text in cause:return name
        return cause.split(':',1)[0].replace(' ','_')
    breakdown='/'.join(label(r['previous_cause'])+str(r['functions']) for r in classes)
    return (f"First stops: {counts.get('newly admitted',0)} newly admitted; "
            f"{counts.get('advanced phase',0)} later-phase ({breakdown}); "
            f"{counts.get('regressed',0)} regressions.")
