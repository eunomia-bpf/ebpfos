#!/usr/bin/env python3
"""Check pointer truth tables, observable effects and BPF instruction selection."""
import argparse,json,re,subprocess
from pathlib import Path


def main():
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr)
        commands.append(dict(label=label,argv=argv,rc=r.returncode))
        (a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        r.check_returncode();return r.stdout
    functions=[]
    for name,opcode,predicate in [('any','or','ne'),('all','and','ne'),
                                  ('either','or','eq'),('neither','and','eq')]:
        functions.append(f'''define i1 @{name}(ptr %p,ptr %q) {{
          %a=icmp {predicate} ptr %p,null
          %b=icmp {predicate} ptr %q,null
          %v={opcode} i1 %a,%b
          ret i1 %v
        }}''')
        functions.append(f'''define i64 @{name}_wide(ptr %p,ptr %q) {{
          %a=icmp {predicate} ptr %p,null
          %b=icmp {predicate} ptr %q,null
          %aw=zext i1 %a to i64
          %bw=zext i1 %b to i64
          %v={opcode} i64 %aw,%bw
          ret i64 %v
        }}''')
    # Numeric address bits, non-null identity and scalar Boolean operations
    # are different source operations; this rule must retain them.
    functions.extend(['''define i64 @bits(i64 %p,i64 %q) {
      %v=or i64 %p,%q
      ret i64 %v
    }''','''define i1 @identity(ptr %p,ptr %q,ptr %r) {
      %a=icmp eq ptr %p,%q
      %b=icmp eq ptr %q,%r
      %v=or i1 %a,%b
      ret i1 %v
    }''','''define i1 @scalar(i1 %p,i1 %q) {
      %v=or i1 %p,%q
      ret i1 %v
    }''','''define i64 @signed_truth(ptr %p,ptr %q) {
      %a=icmp ne ptr %p,null
      %b=icmp ne ptr %q,null
      %aw=sext i1 %a to i64
      %bw=sext i1 %b to i64
      %v=or i64 %aw,%bw
      ret i64 %v
    }''','''define i1 @effect(ptr %p,ptr %q,ptr %counter) {
      %a=icmp ne ptr %p,null
      %b=icmp ne ptr %q,null
      %v=or i1 %a,%b
      store volatile i64 37,ptr %counter
      ret i1 %v
    }'''])
    checks=[];number=0
    for pval in [0,1,16,255]:
        for qval in [0,1,16,255]:
            for name,expected in [('any',bool(pval or qval)),('all',bool(pval and qval)),
                                  ('either',not pval or not qval),('neither',not pval and not qval)]:
                checks += [f'%v{number}=call i1 @{name}(ptr inttoptr(i64 {pval} to ptr),ptr inttoptr(i64 {qval} to ptr))',
                           f'%c{number}=icmp eq i1 %v{number},{str(expected).lower()}']
                number+=1
                checks += [f'%v{number}=call i64 @{name}_wide(ptr inttoptr(i64 {pval} to ptr),ptr inttoptr(i64 {qval} to ptr))',
                           f'%c{number}=icmp eq i64 %v{number},{int(expected)}']
                number+=1
    checks += ['%counter=alloca i64','%effect=call i1 @effect(ptr null,ptr null,ptr %counter)',
               '%stored=load volatile i64,ptr %counter','%effect_ok=icmp eq i64 %stored,37']
    checks += ['%ok0=and i1 %c0,%effect_ok']
    for i in range(1,number):checks += [f'%ok{i}=and i1 %ok{i-1},%c{i}']
    checks += [f'%bad=xor i1 %ok{number-1},true','%rc=zext i1 %bad to i32','ret i32 %rc']
    body='\n'.join(functions)+'\ndefine i32 @main() {\n'+'\n'.join(checks)+'\n}\n'
    source=a.out/'source.ll';source.write_text('target triple="bpf"\n'+body)
    fixed=a.out/'fixed.ll'
    run('lower',['opt-18','-load-pass-plugin',a.plugin,'-passes=ebpfos-component-subprograms,verify','-S',source,'-o',fixed])
    text=fixed.read_text()
    for name in ['bits','identity','scalar','signed_truth']:
        assert 'pointer.predicate' not in re.search(r'(?ms)^define[^\n]*@'+name+r'\(.*?^}',text)[0]
    assert 'store volatile i64 37' in text
    run('repeat',['opt-18','-load-pass-plugin',a.plugin,'-passes=ebpfos-component-subprograms,verify','-S',fixed,'-o',a.out/'repeated.ll'])
    assert 'POINTER_PREDICATE_CFG' not in (a.out/'repeat.log').read_text()
    # Execute both source and lowered truth tables on LLVM's host backend.
    for label,path in [('source',source),('fixed',fixed)]:
        host=a.out/(label+'-host.bc')
        run(label+'-host',['opt-18','-mtriple=x86_64-unknown-linux-gnu','-passes=verify',path,'-o',host])
        run(label+'-truth',['lli-18',host])
    # The host truth-table driver is not a BPF program; emit the tested bodies.
    run('codegen-bodies',['llvm-extract-18','--delete','--func=main',fixed,'-o',a.out/'codegen.bc'])
    run('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',a.out/'codegen.bc','-o',a.out/'program.o'])
    asm=run('instructions',['llvm-objdump-18','-d',a.out/'program.o'])
    for name in ['any','all','either','neither','effect','any_wide','all_wide','either_wide','neither_wide']:
        section=asm.split('<'+name+'>:',1)[1].split('\n000000000',1)[0]
        assert '|=' not in section,(name,section)
    native=a.out/'native.ll';native.write_text('target triple="x86_64-unknown-linux-gnu"\n'+body)
    run('native',['opt-18','-load-pass-plugin',a.plugin,'-passes=ebpfos-component-subprograms,verify','-S',native,'-o',a.out/'native-fixed.ll'])
    assert 'POINTER_PREDICATE_CFG' not in (a.out/'native.log').read_text()
    result=dict(truth_table_checks=number,effects_retained=True,excluded_operations_retained=True,
                bpf_pointer_predicates_without_or=True,idempotent=True,native_unchanged=True,
                stock_admission_claim=False)
    (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
