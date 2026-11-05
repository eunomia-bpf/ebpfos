"""The compiler emits standard relocations and refuses escaping layouts."""
from tools import toolchain
import json
import subprocess



def test_static_field_core(tmp_path):
    tool=toolchain.path('test-migrate-core_fields')
    common='''typedef unsigned long word;
struct unrelated { word *pointer; }; struct unrelated untouched;
word unrelated(void){return untouched.pointer!=0;}
'''
    def source(label,fields,extra=''):
        path=tmp_path/(label+'.c')
        path.write_text(common+'struct object {'+fields+'};\nstruct object state={.value=5,.other=19};\n'
                        'word update(word x){__atomic_fetch_add(&state.value,x,__ATOMIC_SEQ_CST);return state.value+3*state.other;}\n'+extra)
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',path,'-o',tmp_path/(label+'.bc')],check=True)
        return tmp_path/(label+'.bc')
    old=source('old','word value;word other;')
    new=source('new','word other;word value;')
    def lower(input):return subprocess.run([tool,old,input,tmp_path/'out.bc',tmp_path/'report.json'],capture_output=True,text=True)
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
