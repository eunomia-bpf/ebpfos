#!/usr/bin/env python3
"""Check source NULL paths and unchanged instructions in candidate contracts."""
import argparse,gzip,json,os,subprocess,tempfile
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True);p.add_argument('--btf',type=Path,required=True)
    a=p.parse_args();a.tool=a.tool.resolve();a.btf=a.btf.resolve()
    with tempfile.TemporaryDirectory(prefix='scope-arguments-',dir='/var/tmp')as directory:
        w=Path(directory);source=w/'source.c';bc=w/'source.bc'
        source.write_text('''
struct rb_node { unsigned long __rb_parent_color; struct rb_node *rb_right, *rb_left; };
unsigned long required(struct rb_node *p) { return p->__rb_parent_color; }
unsigned long optional(struct rb_node *p) { return p ? p->__rb_parent_color : 0; }
unsigned long conditional(struct rb_node *p, int flag) { return flag ? p->__rb_parent_color : 0; }
unsigned long scalar(unsigned long n) { return n+1; }
unsigned long explicit_nullable(struct rb_node *p __attribute__((btf_decl_tag("arg:nullable")))) { return p ? p->__rb_parent_color : 0; }
unsigned long six_arguments(struct rb_node *p,long a,long b,long c,long d,long e) {return p->__rb_parent_color+a+b+c+d+e;}
unsigned long six_pointer_arguments(struct rb_node *p,void *a,void *b,void *c,void *d,long n) {return p->__rb_parent_color+(unsigned long)a+(unsigned long)b+(unsigned long)c+(unsigned long)d+n;}
''')
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-fno-eliminate-unused-debug-types','-emit-llvm','-c',str(source),'-o',str(bc)],check=True)
        packed=w/'source.bc.gz';packed.write_bytes(gzip.compress(bc.read_bytes()))
        names=['required','optional','conditional','scalar','explicit_nullable','six_arguments','six_pointer_arguments']
        manifest=w/'manifest.tsv';manifest.write_text(''.join(f'{i}\t{name}\t{packed}\n'for i,name in enumerate(names)))
        reports={}
        for mode in ['inventory','A','B']:
            out=w/mode;out.mkdir()
            q=subprocess.run([str(a.tool),str(a.btf),str(manifest),mode,str(out)],capture_output=True,text=True,check=True)
            rows=[json.loads(line)for line in q.stdout.splitlines()];assert len(rows)==len(names)
            reports[mode]={r['function']:r for r in rows}
            for i,name in enumerate(names):
                target=out/f'{i}.bc'
                if target.exists():
                    subprocess.run(['opt-18','-passes=verify',str(target),'-disable-output'],check=True)
                    subprocess.run(['llvm-diff-18',str(bc),str(target),name],check=True)
        b=reports['B'];assert b['required']['changed_arguments']==1,b
        assert all(b[name]['changed_arguments']==0 for name in ['optional','conditional','scalar','explicit_nullable']),b
        assert b['six_arguments']['changed_arguments']==0 and not b['six_arguments']['B_register_interface'],b
        assert b['six_pointer_arguments']['changed_arguments']==0 and not b['six_pointer_arguments']['B_register_interface'],b
        assert reports['A']['required']['changed_arguments']==1
        assert reports['A']['six_arguments']['changed_arguments']==0
        assert reports['A']['six_pointer_arguments']['changed_arguments']==0
        assert reports['A']['scalar']['changed_arguments']==0
        assert reports['A']['explicit_nullable']['changed_arguments']==0
        for mode in ['A','B']:
            target=w/mode/'0.bc';manifest.write_text(f'0\trequired\t{target}\n')
            repeat=w/(mode+'-repeat');repeat.mkdir()
            result=subprocess.check_output([str(a.tool),str(a.btf),str(manifest),mode,str(repeat)],text=True)
            assert json.loads(result)['changed_arguments']==0
            assert not any(repeat.iterdir())
        combined=w/'combined';combined.mkdir()
        manifest.write_text(f'0\trequired\t{w/"A"/"0.bc"}\n')
        result=json.loads(subprocess.check_output([str(a.tool),str(a.btf),str(manifest),'B',str(combined)],text=True))
        assert result['changed_arguments']==1
        text=subprocess.check_output(['llvm-dis-18',str(combined/'0.bc'),'-o','-'],text=True)
        scope_line=next(line for line in text.splitlines() if line.startswith('!') and '!"A"' in line)
        assert '!"B"' in scope_line
        assert not any((w/'inventory').iterdir())
        for mode in ['A','B']:
            for row in reports[mode].values():
                if row['changed_arguments']:
                    text=subprocess.check_output(['llvm-dis-18',row['output'],'-o','-'],text=True)
                    assert '!ebpfos.verifier.scope' in text
        # A loop helper executes its callback in the caller's context. The
        # caller must retain D when only that callback selects the CPU/task.
        callbacks=w/'callbacks.ll';callbacks.write_text('''
target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
define i64 @callback(i64 %i, ptr %context) {
  %task = call ptr inttoptr (i64 158 to ptr)()
  ret i64 0
}
define i64 @callback_caller() {
  %result = call i64 inttoptr (i64 181 to ptr)(i32 4, ptr @callback, ptr null, i64 0)
  ret i64 %result
}
define i64 @ordinary() { ret i64 0 }
''')
        manifest.write_text(f'0\tcallback_caller\t{callbacks}\n1\tordinary\t{callbacks}\n')
        target=w/'D';target.mkdir()
        rows=[json.loads(line)for line in subprocess.check_output(
            [str(a.tool),str(a.btf),str(manifest),'D',str(target)],text=True).splitlines()]
        assert rows[0]['D_candidate'] and rows[0]['D_direct_operations']==0,rows
        assert rows[0]['D_context_sources']==['bpf_get_current_task_btf'],rows
        assert not rows[1]['D_candidate'],rows
        assert not any(target.iterdir())
        target=w/'D-record';target.mkdir()
        records=[json.loads(line)for line in subprocess.check_output(
            [str(a.tool),str(a.btf),str(manifest),'D-record',str(target)],text=True).splitlines()]
        assert [r['D_candidate']for r in records]==[True,False],records
        assert not any(target.iterdir())
        scalar=w/'scalar-scopes.ll';scalar.write_text("""
declare i64 @native(i64) nounwind willreturn memory(none)
@cell = global i64 0
declare i64 @llvm.bswap.i64(i64) nounwind willreturn memory(none)
define i64 @byte_swap(i64 %x) { %y = call i64 @llvm.bswap.i64(i64 %x)
  ret i64 %y }
define i64 @read_global() { %y = load i64, ptr @cell
  ret i64 %y }
define i64 @write_global(i64 %x) { store i64 %x, ptr @cell
  ret i64 0 }
declare ptr @llvm.thread.pointer() nounwind willreturn memory(none)
define i64 @thread_word() { %p = call ptr @llvm.thread.pointer()
  %word = ptrtoint ptr %p to i64
  ret i64 %word }
define i64 @arithmetic(i64 %x) { %y = add i64 %x, 1
  ret i64 %y }
define i64 @external_call(i64 %x) { %y = call i64 @native(i64 %x)
  ret i64 %y }
define i64 @pointer_read(ptr %p) { %y = load i64, ptr %p
  ret i64 %y }
define i64 @assembly(i64 %x) { %y = call i64 asm "", "=r,0"(i64 %x)
  ret i64 %y }
""")
        names=['arithmetic','external_call','pointer_read','assembly','thread_word','byte_swap','read_global','write_global']
        manifest.write_text(''.join(f'{i}\t{name}\t{scalar}\n'for i,name in enumerate(names)))
        records=[json.loads(line)for line in subprocess.check_output(
            [str(a.tool),'--records',str(manifest)],text=True).splitlines()]
        assert [r['scope_body_without_narrowing']for r in records]==[True,False,False,False,False,True,False,False],records
        assert all(r['scope_record_status']=='absent'and r['verifier_scope_options']is None for r in records),records
    print('source NULL and conditional paths retained; scalar excluded; all candidate instructions unchanged; LLVM validation passed')
