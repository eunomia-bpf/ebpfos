"""Audit call-free source leaves against their actual admitted ELF and receipt.

This establishes a conservative closure lower bound. Other functions remain
unassessed by this audit; a failed audit is not a compiler/verifier rejection.
"""
from tools.aot.elf import ELF, EHDR, ELFError
from pathlib import Path
import argparse,csv,gzip,hashlib,io,json,re,struct,subprocess,sys,tempfile
from tools.common import thread_map
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cache import Cache,verdict_key

def elf_root(obj,name):
    if obj[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',obj,18)[0]!=247:
        raise ValueError('unsupported ELF format')
    header=EHDR.unpack_from(obj);size,count,names=header[11:14]
    if size!=64 or not count or names>=count:raise ValueError('unsupported section layout')
    image=ELF(obj,relocatable=False,machine=None,load_symbols=False)
    sections=[section.header for section in image.sections]
    def data(s):
        start,length=s[4:6]
        if start+length>len(obj):raise ValueError('truncated section')
        return obj[start:start+length]
    strings=data(sections[names])
    def string(table,at):
        if at>=len(table)or b'\0'not in table[at:]:raise ValueError('invalid string offset')
        return table[at:].split(b'\0',1)[0].decode()
    symbol_tables={};roots=[]
    for i,s in enumerate(sections):
        if s[1]!=2:continue
        if s[9]!=24 or s[5]%24 or s[6]>=count:raise ValueError('unsupported symbol table')
        raw=data(s);text=data(sections[s[6]]);symbols=[]
        for n,info,other,section,value,length in image.symbol_entries(i):
            symbol=dict(name=string(text,n),type=info&15,section=section,start=value,size=length)
            symbols.append(symbol)
            if symbol['name']==name and symbol['type']==2 and 0<section<count:roots.append(symbol)
        symbol_tables[i]=symbols
    if len(roots)!=1:raise ValueError('missing or ambiguous actual root symbol')
    root=roots[0];section=sections[root['section']];start,length=root['start'],root['size']
    if not section[2]&4 or not length or start%8 or length%8 or start+length>section[5]:
        raise ValueError('invalid executable root extent')
    code=data(section)[start:start+length]
    shape=scan_code(code);references=0
    for i,s in enumerate(sections):
        if s[1]not in [4,9]or s[7]!=root['section']:continue
        step=24 if s[1]==4 else 16
        if s[9]!=step or s[5]%step or s[6]not in symbol_tables:raise ValueError('unsupported relocation table')
        raw=data(s)
        for location,info,*_ in image.relocation_entries(i):
            if not start<=location<start+length:continue
            symbols=symbol_tables[s[6]];index=info>>32
            if index>=len(symbols):raise ValueError('invalid relocation symbol')
            target=symbols[index];index=target['section']
            references+=int(target['type']==2 or (0<index<count and bool(sections[index][2]&4)))
    exceptions=sum(s[5]for s in sections if string(strings,s[0])=='.ebpfos.exceptions')
    return dict(**shape,function_relocations=references,exception_bytes=exceptions,
                section=string(strings,section[0]),root_start=start,root_bytes=length,code_hex=code.hex())


def _legacy_elf_root(obj,name):
    if obj[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<H',obj,18)[0]!=247:
        raise ValueError('unsupported ELF format')
    offset=struct.unpack_from('<Q',obj,40)[0]
    size,count,names=struct.unpack_from('<HHH',obj,58)
    if size!=64 or not count or names>=count:raise ValueError('unsupported section layout')
    sections=[struct.unpack_from('<IIQQQQIIQQ',obj,offset+i*size)for i in range(count)]
    def data(s):
        start,length=s[4:6]
        if start+length>len(obj):raise ValueError('truncated section')
        return obj[start:start+length]
    strings=data(sections[names])
    def string(table,at):
        if at>=len(table)or b'\0'not in table[at:]:raise ValueError('invalid string offset')
        return table[at:].split(b'\0',1)[0].decode()
    symbol_tables={};roots=[]
    for i,s in enumerate(sections):
        if s[1]!=2:continue
        if s[9]!=24 or s[5]%24 or s[6]>=count:raise ValueError('unsupported symbol table')
        raw=data(s);text=data(sections[s[6]]);symbols=[]
        for at in range(0,len(raw),24):
            n,info,other,section,value,length=struct.unpack_from('<IBBHQQ',raw,at)
            symbol=dict(name=string(text,n),type=info&15,section=section,start=value,size=length)
            symbols.append(symbol)
            if symbol['name']==name and symbol['type']==2 and 0<section<count:roots.append(symbol)
        symbol_tables[i]=symbols
    if len(roots)!=1:raise ValueError('missing or ambiguous actual root symbol')
    root=roots[0];section=sections[root['section']];start,length=root['start'],root['size']
    if not section[2]&4 or not length or start%8 or length%8 or start+length>section[5]:
        raise ValueError('invalid executable root extent')
    code=data(section)[start:start+length]
    shape=scan_code(code);references=0
    for s in sections:
        if s[1]not in [4,9]or s[7]!=root['section']:continue
        step=24 if s[1]==4 else 16
        if s[9]!=step or s[5]%step or s[6]not in symbol_tables:raise ValueError('unsupported relocation table')
        raw=data(s)
        for at in range(0,len(raw),step):
            location,info=struct.unpack_from('<QQ',raw,at)
            if not start<=location<start+length:continue
            symbols=symbol_tables[s[6]];index=info>>32
            if index>=len(symbols):raise ValueError('invalid relocation symbol')
            target=symbols[index];index=target['section']
            references+=int(target['type']==2 or (0<index<count and bool(sections[index][2]&4)))
    exceptions=sum(s[5]for s in sections if string(strings,s[0])=='.ebpfos.exceptions')
    return dict(**shape,function_relocations=references,exception_bytes=exceptions,
                section=string(strings,section[0]),root_start=start,root_bytes=length,code_hex=code.hex())

def scan_code(code):
    calls=references=implicit=0;at=0
    while at<len(code):
        op=code[at];registers=code[at+1]
        calls+=int(op&0xf0==0x80 and op&7 in [5,6])
        implicit+=int(op&7==0 and op&0xe0 in [0x20,0x40])
        if op==0x18:
            if at+16>len(code)or code[at+8]!=0:raise ValueError('invalid double-width immediate')
            references+=int(registers>>4==4)
            at+=16
        else:at+=8
    return dict(call_instructions=calls,function_values=references,implicit_packet_loads=implicit)

def source_leaf(row):
    return not row['internal_callees']and all(row[k]=='0'for k in ['donor_calls','indirect_calls','asm_sites'])

def dependency_leaf(row):
    # The newer splitter also follows function values in global initializers.
    # A call-free instruction extent alone cannot discharge those obligations.
    return row is not None and not row['callees']and all(row[k]=='0'for k in ['indirect','assembly'])

def complete_loaded(row):
    # Subprogram attribution intentionally rewrites admitted/verification to
    # the own-body verdict. The original complete-load result stays separate.
    return row.get('rc')==0 and row.get('load_verification')=='admitted'

def llvm_view(path,name):
    report=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--symbols','--sections','--relocations',str(path)]))[0]
    sections={r['Section']['Index']:r['Section']for r in report['Sections']}
    symbols=[r['Symbol']for r in report['Symbols']]
    roots=[r for r in symbols if r['Name']['Name']==name and r['Type']['Value']==2]
    if len(roots)!=1:raise ValueError('LLVM root symbol unavailable')
    root=roots[0];start,size=root['Value'],root['Size'];index=root['Section']['Value']
    relocs=[]
    for group in report['Relocations']:
        if sections[group['SectionIndex']]['Info']!=index:continue
        for wrapped in group['Relocs']:
            row=wrapped['Relocation']
            if not start<=row['Offset']<start+size:continue
            target=symbols[row['Symbol']['Value']];section=sections.get(target['Section']['Value'],{})
            relocs.append(dict(offset=row['Offset'],target=target['Name']['Name'],function=target['Type']['Value']==2,executable=bool(section.get('Flags',{}).get('Value',0)&4)))
    # LLVM's symbol filter can stop at a local LBB label inside this function.
    # Use the independently read full ELF symbol extent instead.
    disassembly=subprocess.check_output(['llvm-objdump-18','-d','--section='+root['Section']['Name'],'--start-address='+str(start),'--stop-address='+str(start+size),str(path)]).decode()
    return dict(root=root,root_relocations=relocs,exception_bytes=sum(s['Size']for s in sections.values()if s['Name']['Name']=='.ebpfos.exceptions'),disassembly=disassembly)

def measure(source,out,scratch,jobs):
    root=Path(__file__).resolve().parents[3]
    source,out,scratch=(Path(p).resolve()for p in (source,out,scratch))
    sys.path.insert(0,str(root));from runtime.measure.measurement import table
    out.mkdir(parents=True,exist_ok=True);scratch.mkdir(parents=True,exist_ok=True)
    raw=source/'call-free-closure';raw.mkdir(exist_ok=True)
    original=Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv')
    with original.open()as f:inventory={r['function']:r for r in csv.DictReader(f,delimiter='\t')}
    with gzip.open(source/'functions.tsv.gz','rt')as f:dependencies={r['function']:r for r in csv.DictReader(f,delimiter='\t')}
    with gzip.open(source/'per-function.jsonl.gz','rt')as f:rows=[json.loads(line)for line in f]
    selected=[r for r in rows if r['function']in inventory and source_leaf(inventory[r['function']])and r.get('compiled')and r.get('admitted')and r.get('own_body_verdict')=='admitted'and r.get('global_root_verified')]
    inputs={}
    for path in sorted((source/'batches').glob('*/verdict-cache-inputs.json.gz')):
        record=json.loads(gzip.decompress(path.read_bytes()))
        for index in record['objects']:inputs[int(index)]=(path,record)
    cache=Cache(root/'results/wk-cache',raw);tool=Path('/usr/bin/llvm-objdump-18')
    def one(row):
        name,index=row['function'],row['id'];record=dict(function=name,id=index,compiled=1,own_body_admitted=1,complete_object_admitted=int(complete_loaded(row)),load_rc=row.get('rc'),closure_complete=0,status='not established by call-free audit')
        proof=dict(function=name,id=index)
        try:
            path,context=inputs[index];identity=context['objects'][str(index)]
            obj=cache.read_blob(identity)
            expected=verdict_key(obj,context['image'],context['btf'],context['loader'],context.get('object_protocols',{}).get(str(index),context['protocol']))
            if expected!=row['verdict_cache_key']:raise ValueError('loaded-object/verdict recipe mismatch')
            saved=cache.read(expected)
            if saved is None:raise ValueError('actual verifier receipt unavailable')
            header,payload=saved;load=json.loads(payload['json'])
            record.update(load_object_SHA256=identity,verdict_cache_key=expected,verdict_origin=header['origin']['run'],verdict_input=str(path.relative_to(root)))
            proof.update(load=load,load_object_SHA256=identity)
            if load['rc']or not complete_loaded(row):
                record.update(complete_object_admitted=0,status='own body admitted; complete load rejected; no closure credit')
                return record,proof
            if load['stage']!='load':raise ValueError('complete load stage unavailable')
            spelling=row['own_body_evidence']['raw_function']
            message=("('"+spelling+"') is safe for any args that match its prototype").encode()
            if message not in payload['verifier']:
                raise ValueError('positive named global-body verdict unavailable')
            proof.update(verifier_global_line=next(line.decode()for line in payload['verifier'].splitlines()if message in line),verifier_global_name=spelling,verdict_cache_key=expected,verdict_recipe=dict(object=identity,image=context['image'],btf=context['btf'],loader=context['loader'],protocol=context.get('object_protocols',{}).get(str(index),context['protocol'])))
            shape=elf_root(obj,name)
            record.update(load_object_SHA256=identity,verdict_cache_key=expected,verdict_origin=header['origin']['run'],verdict_input=str(path.relative_to(root)),**{k:v for k,v in shape.items()if k!='code_hex'})
            proof.update(shape=shape,load_object_SHA256=identity,verifier_SHA256=hashlib.sha256(payload['verifier']).hexdigest(),source_facts=inventory[name],source_dependencies=dependencies.get(name),load=load)
            if any(shape[k]for k in ['call_instructions','function_values','function_relocations','exception_bytes','implicit_packet_loads']):
                record['status']='call/function-value/exception edge retained; no closure credit'
            elif not dependency_leaf(dependencies.get(name)):
                record['status']='source function-value/indirect/assembly dependency retained; no closure credit'
            else:
                with tempfile.TemporaryDirectory(dir=scratch)as folder:
                    p=Path(folder)/'actual-admitted.o';p.write_bytes(obj)
                    view=llvm_view(p,name)
                if ('<'+name+'>:')not in view['disassembly']:raise ValueError('independent LLVM root disassembly unavailable')
                if re.search(r'\bcall(?:x)?\s',view['disassembly']):raise ValueError('LLVM disassembler found a call')
                if view['exception_bytes']or any(r['function']or r['executable']for r in view['root_relocations']):raise ValueError('LLVM found an outgoing function/exception edge')
                if view['root']['Value']!=shape['root_start']or view['root']['Size']!=shape['root_bytes']:raise ValueError('independent root extent mismatch')
                proof['LLVM']=view
                record.update(closure_complete=1,status='call-free source and actual universally admitted root; singleton eBPF closure')
        except (ValueError,FileNotFoundError,KeyError,struct.error,ELFError)as error:
            record['status']='unavailable audit evidence: '+str(error)
        return record,proof
    with thread_map(one, selected, jobs=jobs) as mapped_results:results=list(mapped_results)
    records=[r for r,_ in results];proofs=[p for _,p in results]
    table(out,'functions',records)
    accepted=[r for r in records if r['closure_complete']]
    summary=dict(original_functions=len(inventory),source_call_asm_free_leaves=sum(source_leaf(r)for r in inventory.values()),own_admitted_leaves=len(selected),eligible_complete_admitted_leaves=sum(complete_loaded(r)for r in selected),own_only_complete_load_rejected=sum(not complete_loaded(r)for r in selected),singleton_closures_established=len(accepted),unassessed_originals=len(inventory)-len(accepted),new_KVM_calls=0,new_original_compiles=0,scope='lower bound from exact prior KVM-loaded roots; not a complete closure census or source-equivalence proof')
    table(out,'counts',[summary])
    table(out,'causes',[dict(cause=c,functions=sum(r['status']==c for r in records))for c in sorted({r['status']for r in records},key=lambda c:-sum(r['status']==c for r in records))])
    (raw/'proofs.json.gz').write_bytes(gzip.compress(json.dumps(proofs).encode(),mtime=0))
    (raw/'reader.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
    (raw/'counts.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode(),mtime=0))
    return summary

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['source','out','scratch']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--jobs',type=int,default=4);args=parser.parse_args()
    print(json.dumps(measure(args.source,args.out,args.scratch,args.jobs)),flush=True)
