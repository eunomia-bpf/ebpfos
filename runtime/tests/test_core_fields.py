"""The compiler emits standard relocations and refuses escaping layouts."""
from tools import toolchain
import json
import re
import subprocess



def test_static_field_core(tmp_path):
    tool=toolchain.path('test-migrate-core_fields')
    common='''typedef unsigned long word;
struct unrelated { word *pointer; }; struct unrelated untouched;
word unrelated(void){return untouched.pointer!=0;}
'''
    def source(label,fields,extra='',triple='bpf'):
        path=tmp_path/(label+'.c')
        path.write_text(common+'struct object {'+fields+'};\nstruct object state={.value=5,.other=19};\n'
                        'word update(word x){__atomic_fetch_add(&state.value,x,__ATOMIC_SEQ_CST);return state.value+3*state.other;}\n'+extra)
        subprocess.run(['clang-18','-target',triple,'-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
        return tmp_path/(label+'.bc')
    old=source('old','word value;word other;')
    new=source('new','word other;word value;')
    result=subprocess.run([tool, old, new, tmp_path / 'out.bc', tmp_path / 'report.json'], capture_output=True, text=True);assert result.returncode==0,result.stderr
    report=json.loads((tmp_path/'report.json').read_text())
    assert {row['field']for row in report['relocations']}=={'value','other'}
    # The real BPF backend must accept the intrinsic/type graph; KVM tests
    # exercise libbpf's live relocation and the resulting native aliases.
    subprocess.run(['llc-18','-march=bpf','-mcpu=v3','-filetype=obj',tmp_path/'out.bc','-o',tmp_path/'out.o'],check=True)
    escaped=source('escaped','word other;word value;','struct object *escape(void){return &state;}\n')
    result=subprocess.run([tool, old, escaped, tmp_path / 'out.bc', tmp_path / 'report.json'], capture_output=True, text=True);assert result.returncode and 'escaping' in result.stderr
    widened=source('changed','word other;unsigned value;')
    result=subprocess.run([tool, old, widened, tmp_path / 'out.bc', tmp_path / 'report.json'], capture_output=True, text=True);assert result.returncode and 'migration' in result.stderr

    # A conservative original alignment reaches the real Native backend.
    native_old=source('native-old','word value;word other;',triple='x86_64-unknown-linux-gnu')
    native_new=source('native-new','word other;word value;',triple='x86_64-unknown-linux-gnu')
    text=subprocess.check_output(['llvm-dis-18',native_old,'-o','-'],text=True)
    line=next(line for line in text.splitlines() if line.startswith('@state ='))
    lowered=re.sub(r'align \d+','align 1',line);assert lowered!=line
    original=tmp_path/'native-low-alignment.ll';original.write_text(text.replace(line,lowered))
    output=tmp_path/'native-layout.bc'
    subprocess.run([tool,original,native_new,output,tmp_path/'native-layout.json'],check=True)
    emitted=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
    assert any('atomicrmw' in line and 'align 1' in line for line in emitted.splitlines())
    main=tmp_path/'native-main.c'
    main.write_text('typedef unsigned long word;struct object {word value,other;};struct object state={5,19};word update(word);int main(void){return update(7)!=69 || state.value!=12 || state.other!=19;}')
    executable=tmp_path/'native-check'
    subprocess.run(['clang-18',output,main,'-latomic','-o',executable],check=True)
    subprocess.run([executable],check=True)
