#!/usr/bin/env python3
"""Extract emitted sizes, named verification checks and native output pairs."""
import argparse,csv,gzip,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(path):return gzip.decompress(path.read_bytes()).decode()
def table(name,rows):
    with (HERE/name).open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    assert (HERE/name).stat().st_size<=1_000_000
def body(blob,name):
    offset=struct.unpack_from('<Q',blob,40)[0]
    stride,count=struct.unpack_from('<HH',blob,58)
    sections=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)]
    for section in sections:
        if section[1]!=2:continue
        strings=sections[section[6]];names=blob[strings[4]:strings[4]+strings[5]]
        for n in range(section[5]//section[9]):
            symbol=struct.unpack_from('<IBBHQQ',blob,section[4]+n*section[9])
            if names[symbol[0]:].split(b'\0',1)[0].decode()==name:
                code=sections[symbol[3]]
                return blob[code[4]+symbol[4]:code[4]+symbol[4]+symbol[5]]
    raise ValueError(name)
def named_checks(log):
    starts=list(re.finditer(r'Validating (\S+)\(\) func#(\d+)\.\.\.',log))
    result=[]
    for i,m in enumerate(starts):
        segment=log[m.end():starts[i+1].start() if i+1<len(starts) else len(log)]
        result.append(dict(name=m[1],function_id=int(m[2]),
            safe=int(bool(re.search(r'Func#'+m[2]+r'.* is safe',segment)))))
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True)
    raw=p.parse_args().raw.resolve()
    completion=json.loads(read(raw/'completion.json.gz'))
    assert completion['completed_loads']==8 and completion['native_cases']==8192
    cases=list(csv.DictReader(read(raw/'native/0.csv.gz').splitlines()))
    assert len(cases)==8192 and read(raw/'native/0.rc.gz').strip()=='0'
    assert all(int(r['bad'])==0 and r['source']==r['outlined']==r['oracle'] for r in cases)
    table('native-cases.csv',cases)
    table('native-summary.csv',[dict(cases=len(cases),bad=sum(int(r['bad']) for r in cases),
        min_bits=min(int(r['bits']) for r in cases),max_bits=max(int(r['bits']) for r in cases),
        distinct_bits=len({r['bits'] for r in cases}),patterns=len({r['pattern'] for r in cases}),
        unmasked_tail_wrong=sum(r['unmasked_tail']!=r['oracle'] for r in cases),
        raw=(raw/'native/0.csv.gz').as_posix())])
    repairs=(raw/'initial-loads/0.json.gz').exists()
    admissions=[];btfs=[];checks=[];shapes=[]
    inline=body(gzip.decompress((raw/'0.o.gz').read_bytes()),'__bitmap_weight')
    helper_reference=None
    for v in json.loads(read(raw/'variants.json.gz')):
        i=v['object'];record=json.loads(read(raw/f'loads/{i}.json.gz'))
        log=read(raw/f'loads/{i}.verifier.gz')
        stats=re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)',log)
        assert stats,('No statistics',i)
        processed,maximum,total,peak,mark=map(int,stats[-1])
        blob=gzip.decompress((raw/f'{i}.o.gz').read_bytes())
        root=body(blob,'__bitmap_weight')
        helper=b'' if v['shape']=='inline' else body(blob,'word_popcount')
        if helper:
            if helper_reference is None:helper_reference=helper
            assert helper==helper_reference,('Changed helper bytes',i)
        verdict='admitted' if record['rc']==0 else 'instruction_work' if 'Processed 1000001 insn' in log else 'jump_complexity' if 'sequence of 8193 jumps' in log else 'infinite_loop' if 'infinite loop detected' in log else 'other'
        error_match=re.search(r'^.*(?:too complex|infinite loop detected|Processed 1000001|invalid mem access).*$' ,log,re.M)
        error=error_match[0].strip() if error_match else ''
        assert 'BTF is optional, ignoring' not in read(raw/f'loads/{i}.libbpf.gz'),('Dropped BTF',i)
        validations=named_checks(log)
        checks.extend(dict(object=i,**r) for r in validations)
        helper_check=next((r for r in validations if r['name']=='word_popcount'),None)
        root_check=next((r for r in validations if r['name']=='__wk_btf_5f5f6269746d61705f776569676874'),None)
        stack=re.search(r'Functions: \[__bitmap_weight\]\s+Size: (0x[0-9a-f]+)',read(raw/f'{i}-stack.log.gz'))
        assert stack
        admissions.append(dict(**v,load_attempt=('initial' if i in [0,3,6] else 'corrected') if repairs else 'reproduction',root_slots=len(root)//8,helper_slots=len(helper)//8,
            root_stack=int(stack[1],16),root_identical_to_inline=int(root==inline),**record,
            processed=processed,max_states_per_insn=maximum,total_states=total,peak_states=peak,
            mark_read=mark,verdict=verdict,message=error,
            helper_independent_check=int(helper_check is not None),
            helper_independent_safe=helper_check['safe'] if helper_check else 0,
            root_independent_check=int(root_check is not None),
            root_independent_safe=root_check['safe'] if root_check else 0,
            raw=(raw/f'loads/{i}.verifier.gz').as_posix()))
        btfs.extend(dict(object=i,**r) for r in csv.DictReader(read(raw/f'{i}-btf.csv.gz').splitlines()))
        ir=read(raw/f'{i}.ll.gz')
        root_ir=ir.split('define dso_local i32 @__bitmap_weight',1)[-1] if v['root_linkage']=='global' else ir.split('define internal i32 @__bitmap_weight',1)[-1]
        root_ir=root_ir.split('\n}',1)[0]
        shapes.append(dict(object=i,shape=v['shape'],
            root_popcount_calls=len(re.findall(r'call i64 @llvm.ctpop.i64',root_ir)),
            root_helper_calls=len(re.findall(r'call i64 @word_popcount',root_ir)),
            natural_loops=len(re.findall(r'Loop at depth',read(raw/f'{i}-loops.log.gz'))),
            helper_identical_bytes=1 if helper else 'not present',
            raw=(raw/f'{i}.ll.gz').as_posix()))
    table('admission.csv',admissions);table('btf.csv',btfs)
    table('named-checks.csv',checks);table('shape.csv',shapes)
    guests=[]
    for label in (['native','stock','corrected'] if repairs else ['native','stock']):
        serial=read(raw/(label+'-serial.log.gz'));args=json.loads(read(raw/(label+'-qemu-command.json.gz')))
        assert 'PROTO_COMPLETE' in serial
        uname=re.search(r'Linux \(none\)[^\r\n]+',serial);assert uname
        guests.append(dict(guest=label,uname=uname[0],vcpus=args[args.index('-smp')+1],
            memory_mib=args[args.index('-m')+1],kvm=int('-enable-kvm' in args),
            image=args[args.index('-kernel')+1],completed_loads=8 if label=='stock' else 5 if label=='corrected' else 0,
            btf_only_loads=2 if label=='corrected' else 0,
            native_cases=len(cases) if label=='native' else 0,bpf_entry_executions=0,
            raw=(raw/(label+'-serial.log.gz')).as_posix()))
    table('guests.csv',guests)
    wk=json.loads(read(raw/'wk-row.json.gz'))
    fields=['function','id','instructions','load_instructions','rc','errno','own_body_verdict','verifier_message','compilation_cache_key']
    table('selected-wk.csv',[{k:wk[k] for k in fields}])
    if repairs:
        initial=[]
        for i in range(8):
            record=json.loads(read(raw/f'initial-loads/{i}.json.gz'))
            log=read(raw/f'initial-loads/{i}.verifier.gz')
            lib=read(raw/f'initial-loads/{i}.libbpf.gz')
            stats=re.findall(r'processed (\d+) insns.*?total_states (\d+) peak_states (\d+)',log)
            assert stats
            initial.append(dict(object=i,**record,processed=int(stats[-1][0]),total_states=int(stats[-1][1]),
                peak_states=int(stats[-1][2]),btf_dropped=int('BTF is optional, ignoring' in lib),
                scalar_memory_failure=int("invalid mem access 'scalar'" in log),
                raw=(raw/f'initial-loads/{i}.verifier.gz').as_posix()))
        table('initial-loads.csv',initial)
        metadata=[]
        for name in ['old','fixed']:
            record=json.loads(read(raw/f'corrected-loads/btf-{name}.json.gz'))
            log=read(raw/f'corrected-loads/btf-{name}.verifier.gz')
            metadata.append(dict(variant=name,**record,invalid_arg_1=int('Invalid arg#1' in log),
                raw=(raw/f'corrected-loads/btf-{name}.verifier.gz').as_posix()))
        assert metadata[0]['rc']<0 and metadata[0]['parameter_name_offset']==0 and metadata[0]['invalid_arg_1']==1
        assert metadata[1]['rc']==0 and metadata[1]['parameter_name']=='word'
        table('btf-metadata.csv',metadata)
        unchanged=[]
        for i in [1,2,4,5,7]:
            old=gzip.decompress((raw/f'initial/{i}.o.gz').read_bytes())
            new=gzip.decompress((raw/f'{i}.o.gz').read_bytes())
            row=dict(object=i,root_bytes_equal=int(body(old,'__bitmap_weight')==body(new,'__bitmap_weight')),
                     helper_bytes_equal=int(body(old,'word_popcount')==body(new,'word_popcount')))
            assert row['root_bytes_equal']==row['helper_bytes_equal']==1
            unchanged.append(row)
        table('metadata-code.csv',unchanged)
        failed=json.loads(read(raw/'btf-host-failed-btf-check-build.log.gz').splitlines()[0])
        succeeded=json.loads(read(raw/'btf-check-build.log.gz').splitlines()[0])
        table('host-attempts.csv',[
            dict(attempt=1,step='btf-check-build',rc=failed['rc'],detail='size_t needed an explicit conversion to the u32 log_size field',raw=(raw/'btf-host-failed-btf-check-build.log.gz').as_posix()),
            dict(attempt=2,step='btf-check-build',rc=succeeded['rc'],detail='Same fixed 1 MiB diagnostic buffer with explicit u32 conversion',raw=(raw/'btf-check-build.log.gz').as_posix())])
    print(json.dumps(dict(native_cases=len(cases),admission=admissions,csv_bytes=sum(p.stat().st_size for p in HERE.glob('*.csv'))),indent=2))
if __name__=='__main__':main()
