#!/usr/bin/env python3
"""Extract all stock verdicts and bounded semantic checks; no timing claims."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def extract(out,csv_dir):
    report=json.loads(gzip.decompress((out/'results.json.gz').read_bytes()))
    raw=gzip.decompress((out/'checks.txt.gz').read_bytes()).decode()
    admissions,inputs,permutations,oracles,checks,native,walks=[],[],[],[],[],[],[]
    expected,checked,native_checked={},{},{}
    for line in raw.splitlines():
        if not line.startswith(('load ','input ','permutation ','oracle ','check ','nativecheck ','walk ')):continue
        row=dict(p.split('=',1) for p in line.split()[1:])
        for k in list(row):
            if k not in ['entry','shape','cohort','distribution','indices','pattern','commands']:row[k]=int(row[k])
        if line.startswith('load '):admissions.append(row);continue
        if line.startswith('input '):inputs.append(row);continue
        if line.startswith('walk '):
            commands=bytes.fromhex(row['commands'])
            assert len(commands)==256 and set(commands)<=set([0,1])
            walks.append(row);continue
        if line.startswith('permutation '):
            indices=bytes.fromhex(row['indices'])
            assert len(indices)==64 and set(indices)==set(range(64))
            permutations.append(row);continue
        key=(row['cohort'],row['distribution'],row['records'],row['pattern'])
        value=(row['sum'],row['observed'])
        if line.startswith('oracle '):
            assert key not in expected
            expected[key]=value;oracles.append(row);continue
        assert expected[key]==value
        assert row['matched']==row['inputs_unchanged']==row['length_unchanged']==row['commands_unchanged']==1
        if line.startswith('nativecheck '):
            native_key=(row['shape'],*key);assert native_key not in native_checked
            native_checked[native_key]=value
            native.append({k:row[k] for k in ['shape','cohort','distribution','records','pattern','matched']})
        else:
            bpf_key=(row['entry'],*key);assert bpf_key not in checked
            checked[bpf_key]=value
            checks.append({k:row[k] for k in ['entry','cohort','distribution','records','pattern','matched']})
    all_cases={(c,d,n,s) for c in ['zero','groups'] for d in ['hot0','hot7'] for n in range(256) for s in ['forward','backward','alternating','random']}
    assert set(expected)==all_cases and len(expected)==4096
    assert len(inputs)==256 and len(permutations)==2
    assert {r['pattern'] for r in walks}=={'forward','backward','alternating','random'} and len(walks)==4
    assert len(admissions)==6 and len({r['entry'] for r in admissions})==6
    accepted={r['entry'] for r in admissions if r['rc']==0}
    assert len(accepted)==report['record']['admitted']
    assert set(checked)=={(name,*key) for name in accepted for key in all_cases if key[2]<=int(name.split('_')[0][1:])}
    assert len(checks)==report['record']['correct_batches']==16*sum(int(name.split('_')[0][1:])+1 for name in accepted)
    shapes=['o33','n33','o34','n34','o35','n35']
    assert set(native_checked)=={(s,*key) for s in shapes for key in all_cases if key[2]<=int(s[1:])}
    assert len(native)==report['record']['native_batches']==3360
    for c in ['zero','groups']:
        for d in ['hot0','hot7']:
            for pattern in ['forward','backward','alternating','random']:
                assert expected[(c,d,0,pattern)]==(0,(1<<64)-1)
            for pattern in ['forward','backward']:
                total,observed=expected[(c,d,64,pattern)]
                for n in [128,192]:
                    assert expected[(c,d,n,pattern)]==((total*(n//64))%(1<<64),observed)
            for n in [64,128,192]:
                assert expected[(c,d,n,'forward')][0]==expected[(c,d,n,'backward')][0]
            pair,observed=expected[(c,d,2,'alternating')]
            for n in range(2,256,2):
                assert expected[(c,d,n,'alternating')]==((pair*(n//2))%(1<<64),observed)
    functions,loads=[],[]
    for load in admissions:
        name=load['entry'];shape,dispatch,style=name.split('_')
        meta=report['jit'].get(name,{})
        statistics=report['verification'][name]['statistics']
        last=statistics[-1] if statistics else {}
        row=dict(entry=name,shape=shape,max_visits=int(shape[1:]),count_bits=64,visit_group_width=4,remainder_placement='last',record_dispatch='global-noinline',arg_nonnull=int(shape.startswith('n')),record_argument='nonnull-record-pointer' if shape.startswith('n') else 'uint32-index',command_addressing='pointer',command_ordinal_bits='',command_ordinal_signedness='',entry_overflow_flags='-fno-strict-overflow',dispatch=dispatch,style=style,rc=load['rc'],errno=load['errno'],
            verifier_tail=report['verification'][name]['rejection_tail'],
            translated_slots=meta.get('translated_slots',''),jit_bytes=meta.get('jit_bytes',''),
            entry_jit_bytes=meta['functions'][0]['bytes'] if meta else '',
            **{k:last.get(k,'') for k in ['processed','limit','max_states_per_insn','total_states','peak_states','mark_read']})
        loads.append(row)
        if not meta:continue
        fn=meta['functions']
        assert {f['name'] for f in fn}=={name+'_entry',*[style+'_rec'+str(i) for i in range(8)],
                                       *(['nonnull_record'] if shape.startswith('n') else ['inline_record'])}
        for i,f in enumerate(fn):
            end=fn[i+1]['bpf_offset'] if i+1<len(fn) else meta['translated_slots']
            functions.append(dict(entry=name,name=f['name'],translated_slots=end-f['bpf_offset'],
                                  jit_bytes=f['bytes'],address=f['address']))
    load_by_name={r['entry']:r for r in loads}
    deltas=[]
    for style in ['inline']:
        for dispatch in ['guard']:
            for left,right in [('n33','o33'),('n34','o34'),('n35','o35')]:
                a=load_by_name[left+'_'+dispatch+'_'+style];b=load_by_name[right+'_'+dispatch+'_'+style]
                deltas.append(dict(style=style,dispatch=dispatch,comparison=left+'_minus_'+right,left_rc=a['rc'],right_rc=b['rc'],
                    **{k+'_delta':a[k]-b[k] if a[k]!='' and b[k]!='' else '' for k in
                       ['translated_slots','jit_bytes','entry_jit_bytes','processed','max_states_per_insn','total_states','peak_states']}))
    execution=[dict(kvm_runs=1,load_attempts=6,stock_admissions=len(accepted),bpf_checked_batches=len(checks),
        native_checked_batches=len(native),timed_batches=0,requested_length_min=0,requested_length_max=35,visit_bounds='33;33;34;34;35;35',count_widths='64;64;64;64;64;64',visit_group_widths='4;4;4;4;4;4',remainder_placements='last;last;last;last;last;last',command_ordinal_widths=';;;;;',command_ordinal_signedness=';;;;;',entry_overflow_flags='-fno-strict-overflow;-fno-strict-overflow;-fno-strict-overflow;-fno-strict-overflow;-fno-strict-overflow;-fno-strict-overflow',command_addressing='pointer;pointer;pointer;pointer;pointer;pointer',record_dispatches='global-noinline;global-noinline;global-noinline;global-noinline;global-noinline;global-noinline',record_arguments='uint32-index;nonnull-record-pointer;uint32-index;nonnull-record-pointer;uint32-index;nonnull-record-pointer',patterns='forward;backward;alternating;random',
        oracle_cases=len(expected),input_base_records=len(inputs),base_permutations=len(permutations),guest=report['guest_identity'][0])]
    result=dict(guest=report['guest_identity'],checked_batches=len(checks),loads=loads,deltas=deltas,execution=execution)
    (out/'audit.json.gz').write_bytes(gzip.compress(json.dumps(result,indent=2).encode()))
    if csv_dir:
        tables=[('checks.csv',checks,['entry','cohort','distribution','records','pattern','matched']),
                ('native-checks.csv',native,['shape','cohort','distribution','records','pattern','matched']),
                ('oracle.csv',oracles,None),('inputs.csv',inputs,None),('permutations.csv',permutations,None),('walks.csv',walks,None),
                ('admission.csv',loads,None),('proof-delta.csv',deltas,None),
                ('functions.csv',functions,['entry','name','translated_slots','jit_bytes','address']),
                ('native-functions.csv',report['native_functions'],None),('ir.csv',report['ir'],None),
                ('frontend.csv',report['frontend'],None),('code.csv',report['code'],None),
                ('elf.csv',report['elf'],None),('jit-entries.csv',report['jit_entries'],['entry','bytes','conditional_branches','direct_calls','pushes','pops','leaves']),
                ('stack.csv',report['stack'],None),('execution.csv',execution,None)]
        for name,values,fields in tables:
            with (csv_dir/name).open('w',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields or list(values[0]),lineterminator='\n')
                writer.writeheader();writer.writerows(values)
            assert (csv_dir/name).stat().st_size<=1000000
            print(name,len(values),'rows',(csv_dir/name).stat().st_size,'bytes')
        total=sum((csv_dir/n).stat().st_size for n,v,f in tables)
        assert total<=1000000
        print('total CSV bytes',total)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--csv-dir',type=Path,required=True)
    args=parser.parse_args()
    extract(args.out,args.csv_dir)
