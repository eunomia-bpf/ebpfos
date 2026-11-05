"""Unread pointer formals grant no capability and keep explicit roles checked."""
import csv,gzip,io,json,os,struct,subprocess
from pathlib import Path
import pytest
from tests.toolchain import libbpf
from tools.kvm_guest import guest
from tools.common import run_recorded
ROOT=Path(__file__).resolve().parents[2]

@pytest.fixture(scope='module')
def unused_objects(request,tmp_path_factory):
    supplied=os.environ.get('EBPFOS_UNUSED_ARGUMENT_BTF')
    if not supplied:pytest.skip('set EBPFOS_UNUSED_ARGUMENT_BTF to the retained image vmlinux')
    work=tmp_path_factory.mktemp('unused-arguments');output=request.config.getoption('--guest-results')/'unused-arguments'
    output.mkdir(parents=True,exist_ok=True);library=libbpf();commands=[]
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu','-I'+str(work)]
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(output/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
    header=work/'header';run_recorded(['cc', '-O2', *includes, ROOT / 'tools/componentizer/btf/btf_header.c', library, '-lelf', '-lz', '-lzstd', '-o', header], commands, output / 'commands.json', newline='\n')
    (work/'native_types.h').write_text(run_recorded([header, supplied, 'anon_inode_getfile', 'try_module_get'], commands, output / 'commands.json', newline='\n').stdout)
    loader=work/'check';run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/record_readers_check.c', library, '-lelf', '-lz', '-lzstd', '-o', loader], commands, output / 'commands.json', newline='\n')
    files={'check':loader};generator=os.environ.get('EBPFOS_UNUSED_ARGUMENT_CODEGEN')
    if not generator:pytest.skip('set EBPFOS_UNUSED_ARGUMENT_CODEGEN to the production native-ABI BPF backend')
    for case in range(14):
        before=work/f'before-{case}.bc';bc=work/f'case-{case}.bc';obj=work/f'case-{case}.o'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-Xclang', '-disable-llvm-passes', '-g', '-funsigned-char', f'-DCASE={case}', *includes, '-emit-llvm', '-c', ROOT / 'runtime/tests/unused_arguments.bpf.c', '-o', before], commands, output / 'commands.json', newline='\n')
        # Keep the real call and BTF signature: function-local simplification
        # removes unused spills without interprocedural constant specialization.
        run_recorded(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', before, '-o', bc], commands, output / 'commands.json', newline='\n')
        if case==13:run_recorded([generator, '-mcpu=v3', bc, '-o', obj], commands, output / 'commands.json', newline='\n')
        else:run_recorded(['llc-18', '-mcpu=v3', '-filetype=obj', bc, '-o', obj], commands, output / 'commands.json', newline='\n')
        files[f'case-{case}.o']=obj
    # Remove the only R2 producer in the real two-argument caller. The
    # callee ignores R2, but tracing helpers could copy its raw bits; callers
    # must still establish definite initialization. This unsafe object is
    # loaded only, never executed.
    data=bytearray(files['case-9.o'].read_bytes())
    offset=struct.unpack_from('<Q',data,40)[0]
    stride,count,names=struct.unpack_from('<HHH',data,58)
    headers=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*stride)for i in range(count)]
    strings=headers[names];strings=data[strings[4]:strings[4]+strings[5]]
    section=next(h for h in headers if strings[h[0]:].split(b'\0')[0]==b'syscall')
    producers=[i for i in range(section[4],section[4]+section[5],8)if data[i:i+8]==b'\x79\x12\x00\x00\x00\x00\x00\x00']
    assert len(producers)==1,producers
    data[producers[0]+1]=0x10 # load R0 instead, leaving incoming R2 unset
    obj=work/'case-14.o';obj.write_bytes(data);files['case-14.o']=obj
    return work,output,files

@pytest.mark.guest
@pytest.mark.parametrize('arm',['baseline','candidate'])
def test_unused_argument_contracts(request,unused_objects,arm):
    work,output,files=unused_objects
    baseline=os.environ.get('BPF_UNUSED_BASELINE_IMAGE')
    if arm=='baseline'and not baseline:pytest.skip('set BPF_UNUSED_BASELINE_IMAGE for paired previous-verifier control')
    image=Path(baseline)if arm=='baseline'else request.config.getoption('--kernel-image')
    safe=[7]if arm=='baseline'else[0,1,2,7,9,13]
    mask=sum(1<<i for i in safe)
    guest(work/arm,output,image,files,'/check '+str(mask)+' '+' '.join(f'/case-{i}.o'for i in range(15))+
          ' > /output/results.csv 2> /output/loader.log\n',arm,memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/arm/(name+'.gz')).read_bytes()).decode()
    rows=list(csv.DictReader(io.StringIO(read('results.csv'))));assert len(rows)==15,rows
    for i,row in enumerate(rows):
        assert (row['loaded']=='1')==(i in safe),(arm,i,row,read(f'case-{i}.verifier')[-3000:])
        if i in safe:
            assert row['tier']=='0'and int(row['verified_insns'])>0,row
            assert row['run_error']=='0'and row['return_value']=='17',row
        else:assert row['run_error']=='-1',row
    if arm=='baseline':
        assert 'fixed memory cannot erase typed write authority'in read('case-0.verifier')
        assert 'size cannot be determined'in read('case-1.verifier')
    else:
        assert 'fixed memory cannot erase typed write authority'in read('case-3.verifier')
        assert 'fixed memory cannot erase typed write authority'in read('case-4.verifier')
        assert 'typed pointer requires a pointer'in read('case-6.verifier')
        assert 'incompatible address space'in read('case-8.verifier')
        assert 'R2 !read_ok'in read('case-14.verifier')

@pytest.mark.guest
def test_unused_argument_attachments(request,unused_objects):
    work,output,_=unused_objects
    library=libbpf()
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu','-I'+str(work)]
    loader=work/'attach-check'
    subprocess.run(['cc','-O2','-static',*includes,str(ROOT/'runtime/tests/unused_arguments_attach_check.c'),str(library),'-lelf','-lz','-lzstd','-o',str(loader)],check=True,capture_output=True,text=True)
    files={'check':loader}
    for case in range(5):
        before=work/f'attach-before-{case}.bc';bc=work/f'attach-{case}.bc';obj=work/f'attach-{case}.o'
        subprocess.run(['clang-18','-target','bpf','-O2','-Xclang','-disable-llvm-passes','-g','-funsigned-char',f'-DCASE={case}',*includes,'-emit-llvm','-c',str(ROOT/'runtime/tests/unused_arguments_attach.bpf.c'),'-o',str(before)],check=True,capture_output=True,text=True)
        subprocess.run(['opt-18','-passes=function(mem2reg,instcombine,simplifycfg)',str(before),'-o',str(bc)],check=True,capture_output=True,text=True)
        subprocess.run(['llc-18','-mcpu=v3','-filetype=obj',str(bc),'-o',str(obj)],check=True,capture_output=True,text=True)
        files[f'attach-{case}.o']=obj
    guest(work/'attachments',output,request.config.getoption('--kernel-image'),files,
          '/check > /output/attachments.csv 2> /output/attachments.log\n','attachments',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    def read(name):return gzip.decompress((output/'attachments'/(name+'.gz')).read_bytes()).decode()
    rows=list(csv.DictReader(io.StringIO(read('attachments.csv'))));assert len(rows)==4,read('attachments.log')
    assert [r['verdict']for r in rows]==['accepted','rejected','rejected','accepted']
    assert 'R1 !read_ok'in read('attach-2.verifier')
    assert 'has no input contract'in read('attach-3.verifier')


@pytest.mark.guest
@pytest.mark.parametrize('kind',['opaque','callable','dynptr'])
def test_native_opaque_arguments(request,tmp_path,kind):
    """Native argument roles preserve their declared address, callable and memory contracts."""
    from tests.toolchain import build
    from tools.aot.frames import frames
    codegen=os.environ.get('EBPFOS_UNUSED_ARGUMENT_CODEGEN')
    if not codegen:pytest.skip('set EBPFOS_UNUSED_ARGUMENT_CODEGEN to the production native-ABI BPF backend')
    image=request.config.getoption('--kernel-image')
    output=request.config.getoption('--guest-results')
    library=libbpf();packager=os.environ.get('EBPFOS_UNUSED_ARGUMENT_PACKAGER')or build('../aot/census_unit.cpp')
    includes=['-I'+str(library.parent.parent/'uapi'),'-I'+str(ROOT/'kernel/tools/lib'),
              '-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/include/uapi')]
    exporter=tmp_path/'exporter'
    subprocess.run(['cc','-O2','-static','-ffunction-sections','-fdata-sections','-Wl,--gc-sections',
                    *includes,ROOT/'runtime/aot/image_export.c',ROOT/'runtime/link/entry_bpf.c',
                    library,'-lelf','-lz','-lzstd','-o',exporter],check=True)
    supplied=os.environ.get('EBPFOS_UNUSED_ARGUMENT_BTF')
    callback_targets=kind=='callable' and bool(supplied)
    if kind=='dynptr' or callback_targets:
        if not supplied:pytest.skip('set EBPFOS_UNUSED_ARGUMENT_BTF to the matching image vmlinux')
        header=tmp_path/'header'
        subprocess.run(['cc','-O2',*includes,ROOT/'tools/componentizer/btf/btf_header.c',
                        library,'-lelf','-lz','-lzstd','-o',header],check=True)
        (tmp_path/'native_types.h').write_bytes(subprocess.check_output([header,supplied,*(['klist_init','klist_del','fput']if kind=='callable'else['fput','bpf_dynptr_size'])]))
    source=tmp_path/'opaque.c'
    source.write_text('''struct file;
volatile unsigned long observed;
#if CASE >= 18
#include "native_types.h"
extern void klist_del(struct klist_node *);
extern void fput(struct file *);
#if CASE == 22
__attribute__((noinline,optnone)) void accept_known(void (*cb)(const struct klist_node *)) {observed=cb!=0;}
#else
__attribute__((noinline,optnone)) void accept_known(void (*cb)(struct klist_node *)) {observed=cb!=0;}
#endif
void klist_init(struct klist *k,void (*get)(struct klist_node *),void (*put)(struct klist_node *)) {
#if CASE == 24
 k->get=klist_del;
#elif CASE == 25
 k->get=(void (*)(struct klist_node *))fput;
#elif CASE == 26
 k->get=0;
#elif CASE == 22
 accept_known((void (*)(const struct klist_node *))klist_del);
#elif CASE == 18 || CASE == 27
 accept_known(klist_del);
#elif CASE == 19 || CASE == 28
 accept_known((void (*)(struct klist_node *))fput);
#elif CASE == 20 || CASE == 29
 observed=*(volatile unsigned char *)klist_del;
#else
 observed=(unsigned long)klist_del;
#endif
}
#elif CASE >= 12
#if CASE == 17
#include "native_types.h"
#else
struct bpf_dynptr {unsigned long __opaque[2];};
#endif
#if CASE == 17
__attribute__((noinline)) void accept_dynptr(struct bpf_dynptr *p
 __attribute__((btf_decl_tag("arg:nonnull")))) {p->__opaque[0]=17;}
void fput(struct file *p __attribute__((btf_decl_tag("arg:trusted")))) {
 accept_dynptr((struct bpf_dynptr *)p);
}
#else
unsigned long bpf_dynptr_size(const struct bpf_dynptr *p
#if CASE == 14
 __attribute__((btf_decl_tag("arg:trusted")))
#else
 __attribute__((btf_decl_tag("arg:nonnull")))
#endif
) {
#if CASE == 13
 return p->__opaque[1];
#elif CASE == 14
 *(const void **)p=p;return 0;
#elif CASE == 15
 return ((const volatile unsigned long *)p)[2];
#else
 return p!=0;
#endif
}
#endif
#elif CASE >= 4
struct klist;struct klist_node;
typedef void (*action)(struct klist_node *);
#if CASE >= 10
__attribute__((noinline)) void accept_cb(unsigned long a,unsigned long b,unsigned long c,
 unsigned long d,unsigned long e,unsigned long f,action cb) { observed=a+b+c+d+e+f+(cb!=0); }
#elif CASE == 6
__attribute__((noinline)) void accept_cb(int (*cb)(int)) { observed=cb!=0; }
#else
__attribute__((noinline)) void accept_cb(action cb
#if CASE == 7
 __attribute__((btf_decl_tag("arg:nonnull")))
#endif
) {
#if CASE == 8
 if(cb) observed=*(volatile unsigned char *)cb;
#else
 observed=cb!=0;
#endif
}
#endif
void klist_init(struct klist *k,action get,action put) {
#if CASE >= 10
 if(k) accept_cb(1,2,3,4,5,6,
#if CASE == 11
 (action)k
#else
 get
#endif
 );
#elif CASE == 5
 if(k) accept_cb((action)k);
#elif CASE == 6
 accept_cb((int (*)(int))get);
#elif CASE == 9
 accept_cb(0);
#else
 accept_cb(get);
#endif
}
#elif CASE == 3
void fput(struct file *p) { observed = p != 0; }
#else
void bpf_map_area_free(void *p) {
#if CASE == 0
 observed = p != 0;
#elif CASE == 1
 if(p) observed = *(volatile unsigned char *)p;
#else
 if(p) *(volatile unsigned char *)p = 17;
#endif
}
#endif
''')
    files={'exporter':exporter};launch=''
    cases=list(range(4)if kind=='opaque'else [*range(4,12),*([18,19,20,21,22,24,25,26,27,28,29,30]if callback_targets else[])]if kind=='callable'else[12,13,14,15,17])
    original_sources={}
    for case in cases:
        bc=tmp_path/f'opaque-{case}.bc';load=tmp_path/f'load-{case}.bc';obj=tmp_path/f'opaque-{case}.o'
        subprocess.run(['clang-18','-target','bpf','-O2','-g','-funsigned-char',f'-DCASE={case}',
                        '-emit-llvm','-c',source,'-o',bc],check=True)
        original_sources[case]=bc
        name='klist_init'if case>=18 else'fput'if case==17 else'bpf_dynptr_size'if case>=12 else'klist_init'if case>=4 else'fput'if case==3 else'bpf_map_area_free'
        if 18<=case<27:
            types=os.environ.get('EBPFOS_UNUSED_ARGUMENT_TYPES')or str(build('btf_type_pass.cpp',plugin=True))
            selection=tmp_path/'native-selection.def'
            selection.write_text('NATIVE_FUNCTION(klist_del,klist_del,0)\nNATIVE_FUNCTION(fput,fput,0)\n')
            bound=tmp_path/f'bound-{case}.bc'
            subprocess.run(['opt-18','-load-pass-plugin='+types,'-passes=ebpfos-native-set,verify',bc,'-o',bound],
                           env=dict(os.environ,EBPFOS_TYPE_BTF=supplied,EBPFOS_NATIVE_SET=str(selection)),check=True)
            bc=bound
            if case>=24:
                typed=tmp_path/f'typed-{case}.bc'
                subprocess.run(['opt-18','-load-pass-plugin='+types,'-passes=ebpfos-btf-object-types,verify',bound,'-o',typed],
                               env=dict(os.environ,EBPFOS_TYPE_BTF=supplied),check=True)
                bc=typed
        subprocess.run([packager,'--native-entry','.text.'+name,bc,name,load],
                       env=dict(os.environ,**({'EBPFOS_TYPE_BTF':supplied}if supplied else{})),check=True)
        subprocess.run([codegen,'-mtriple=bpf','-mcpu=v4','-filetype=obj','-stack-size-section',load,'-o',obj],check=True)
        frame=tmp_path/f'opaque-{case}.frames'
        frame.write_text(''.join(f'{name}\t{size}\n'for name,size in frames(obj).items()))
        files[obj.name]=obj;files[frame.name]=frame
        table=tmp_path/f'opaque-{case}.tsv'
        table.write_text(f'/{obj.name}\t{name}\t{name}\tauto\t/{frame.name}\n')
        files[table.name]=table
        launch+=f'/exporter /{table.name} /output/export-{case} > /output/stdout-{case} 2> /output/stderr-{case}\necho $? > /output/rc-{case}\n'
    # The list is traversed in reverse: fail one malformed object first,
    # then retain the ordinary first control's deciding load in the same guest.
    first=cases[0];name='bpf_dynptr_size'if first>=12 else'klist_init'if first>=4 else'bpf_map_area_free'
    malformed=tmp_path/'unresolved.o';malformed.write_bytes(b'invalid ELF\n')
    files[malformed.name]=malformed
    continuation=tmp_path/'continuation.tsv'
    continuation.write_text(f'/opaque-{first}.o\t{name}\t{name}\tauto\t/opaque-{first}.frames\n'
                            f'/unresolved.o\t{name}\tvabi_missing_export_fixture\tauto\t/opaque-{first}.frames\n')
    files[continuation.name]=continuation
    launch+='/exporter /continuation.tsv /output/continuation > /output/continuation.stdout 2> /output/continuation.stderr\necho $? > /output/continuation.rc\n'
    arms={'candidate':image}
    baseline=os.environ.get('BPF_UNUSED_BASELINE_IMAGE')
    if baseline:arms['baseline']=Path(baseline)
    callback_baseline=os.environ.get('BPF_CALLBACK_BASELINE_IMAGE')
    if callback_baseline and kind=='callable':arms['callback-baseline']=Path(callback_baseline)
    for arm,kernel in arms.items():
        armfiles=dict(files)
        if callback_targets:
            # Source-derived destination permission and stored-value typing
            # are independent. Use each guest's BTF IDs for the same source write.
            btf=os.environ.get('BPF_CALLBACK_BASELINE_BTF')if arm=='callback-baseline'else supplied
            assert btf,'provide BPF_CALLBACK_BASELINE_BTF for the paired callback kernel'
            authority=tmp_path/f'field-authority-{arm}.tsv'
            field_tool=build('idioms/field_write_table.cpp')
            subprocess.run([field_tool,'--input',original_sources[24],'--btf',btf,
                            '--table',tmp_path/f'fields-{arm}.tsv','--report',tmp_path/f'fields-{arm}.report',
                            '--load-table',authority],check=True)
            armfiles['field-authority.tsv']=authority
        guest(tmp_path/arm,output,kernel,armfiles,
              launch,
              'native-'+kind+'-'+arm,memory_mib=2048,timeout_seconds=180,retire_staging=True)
        raw=output/('native-'+kind+'-'+arm)
        def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
        continued=list(csv.DictReader(io.StringIO(read('continuation/loads.csv'))))
        assert read('continuation.rc').strip()=='1',continued
        assert [r['function']for r in continued]==['vabi_missing_export_fixture',name],continued
        assert continued[0]['tier']=='pipeline_bug'and int(continued[0]['load_error'])<0,continued
        assert continued[1]['tier']==('trusted'if arm=='baseline'else'verified')and continued[1]['load_error']=='0',continued
        rows=[]
        for case in cases:
            assert read(f'rc-{case}').strip()=='0',read(f'stderr-{case}')
            rows.extend(csv.DictReader(io.StringIO(read(f'export-{case}/loads.csv'))))
        expected=([True,False,False,True]if kind=='opaque'else[True,False,False,False,False,True,True,False,*([True,False,False,True,False,True,False,True,True,False,False,True]if callback_targets else[])]if kind=='callable'else[True,True,False,False,False])
        if arm=='callback-baseline'and callback_targets:expected[8]=False;expected[13]=False
        if callback_targets and os.environ.get('EBPFOS_CALLBACK_ADDRESS_BASELINE'):expected[16]=False
        assert len(rows)==len(cases),rows
        assert [r['tier']for r in rows]==(['verified'if yes else'trusted'for yes in expected]if arm!='baseline'else['trusted']*len(cases)),rows
        assert all(r['load_error']=='0'for r in rows),rows
        if arm=='candidate':
            assert all('size cannot be determined'not in r['rejection']for r in rows)
            if kind=='opaque':
                assert all('invalid access to memory' in rows[i]['rejection']for i in [1,2]),rows
            elif kind=='callable':
                assert all('matching typed native callback'in rows[i]['rejection']for i in [1,2,3,7]),rows
                assert 'invalid mem access'in rows[4]['rejection'],rows
                if callback_targets:
                    assert 'matching typed native callback'in rows[9]['rejection'],rows
                    assert 'invalid mem access'in rows[10]['rejection'],rows
                    assert 'matching typed native callback'in rows[12]['rejection'],rows
                    assert 'incompatible BTF pointee'in rows[14]['rejection'],rows
            else:
                assert 'store'in rows[2]['rejection']or'leaks addr'in rows[2]['rejection'],rows
                assert 'invalid access to memory'in rows[3]['rejection'],rows
                assert 'fixed memory cannot erase typed write authority'in rows[4]['rejection'],rows


@pytest.mark.guest
def test_required_callback_arguments(request, tmp_path):
    """A mandatory source callback call creates a checked input requirement."""
    import json
    candidate = os.environ.get('EBPFOS_UNUSED_ARGUMENT_CODEGEN')
    baseline = os.environ.get('EBPFOS_CALLBACK_BASELINE_CODEGEN')
    if not candidate or not baseline:
        pytest.skip('set paired production callback codegens')
    count_protocol=bool(os.environ.get('EBPFOS_CALLBACK_COUNT'))
    data_protocol=bool(os.environ.get('EBPFOS_CALLBACK_DATA_PROTOCOL'))
    scalar_data=bool(os.environ.get('EBPFOS_CALLBACK_SCALAR_DATA'))
    call_union=bool(os.environ.get('EBPFOS_CALLBACK_CALL_UNION'))
    output = request.config.getoption('--guest-results') / 'required-callback'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    includes = ['-I'+str(library.parent.parent/'uapi'),
                '-I'+str(ROOT/'kernel/tools/lib'), '-I/usr/include/x86_64-linux-gnu']
    commands = []
    def run(argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (output/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        result.check_returncode()
    driver = tmp_path/'driver'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/native_call_check.c', library, '-lelf', '-lz', '-lzstd', '-o', driver], commands, output / 'commands.json', newline='\n')
    if data_protocol:
        header=tmp_path/'header'
        run_recorded(['cc', '-O2', *includes, ROOT / 'tools/componentizer/btf/btf_header.c', library, '-lelf', '-lz', '-lzstd', '-o', header], commands, output / 'commands.json', newline='\n')
        supplied=os.environ['EBPFOS_UNUSED_ARGUMENT_BTF']
        (tmp_path/'task-native.h').write_bytes(subprocess.check_output([header,supplied,'wake_up_process']))
    source = tmp_path/'callback.c'
    source.write_text(r"""
#if CASE >= 30
#include <asm-generic/int-ll64.h>
#include "task-native.h"
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#else
#include <linux/bpf.h>
#endif
#include <bpf/bpf_helpers.h>
extern unsigned long long sched_clock(void) __ksym;
#define CAT_(a,b) a##b
#define CAT(a,b) CAT_(a,b)
#define observed CAT(observed_,CASE)
unsigned observed;
__attribute__((noinline)) unsigned long long invoke(unsigned long long (*callback)(void)) {
#if CASE == 1
  if (!callback) return 7;
#endif
  return callback();
}
#if CASE >= 24 && CASE <= 28
#if CASE == 24
#define COUNT_TYPE int
#define COUNT_INDEX "1"
#elif CASE == 25
#define COUNT_TYPE unsigned
#define COUNT_INDEX "9"
#elif CASE == 28
#define COUNT_TYPE unsigned short
#define COUNT_INDEX "1"
#else
#define COUNT_TYPE unsigned
#define COUNT_INDEX "1"
#endif
#if CASE == 26
__attribute__((noinline)) unsigned long long malformed(void *callback
    __attribute__((btf_decl_tag("arg:nonnull-if-count:" COUNT_INDEX))), COUNT_TYPE n) {
  if(n) ((unsigned long long (*)(void))callback)();
  return 0;
}
#else
__attribute__((noinline)) unsigned long long malformed(unsigned long long (*callback)(void)
    __attribute__((btf_decl_tag("arg:nonnull-if-count:" COUNT_INDEX))), COUNT_TYPE n) {
#if CASE == 27
  return callback();
#else
  if(n) callback();
  return 0;
#endif
}
#endif
#endif
#if CASE >= 4
__attribute__((noinline)) unsigned long long counted(unsigned long long (*callback)(void),
    unsigned n, unsigned m) {
  if(n) callback();
  if(m) callback();
  return 0;
}
__attribute__((noinline)) unsigned long long wide(unsigned long long (*callback)(void),
    unsigned long long n) {
  if(n) callback();
  return 0;
}
__attribute__((noinline)) unsigned long long pair(unsigned long long (*first)(void),
    unsigned n, unsigned long long (*second)(void), unsigned m) {
  if(n) first();
  if(m) second();
  return 0;
}
__attribute__((noinline)) unsigned long long stacked(unsigned p0,unsigned p1,unsigned p2,
    unsigned p3,unsigned p4,unsigned p5,unsigned long long (*callback)(void),unsigned n) {
  if(n) callback();
  return 0;
}
#endif
#if CASE >= 30
extern int wake_up_process(struct task_struct *) __ksym;
#if CASE == 38
#define DATA_FORMAL void
#else
#define DATA_FORMAL struct task_struct
#endif
#if CASE == 39
#define DATA_ROLE __attribute__((btf_decl_tag("arg:untrusted")))
#else
#define DATA_ROLE
#endif
#if CASE == 37
#define DATA_COUNT unsigned long long
#else
#define DATA_COUNT unsigned
#endif
__attribute__((noinline)) unsigned long long data_counted(struct task_struct *task DATA_ROLE,
    int (*callback)(DATA_FORMAL *),DATA_COUNT n) {
#if CASE != 35
  int pid=*(volatile int *)&task->pid;
#endif
#if CASE == 36
  if(callback) callback(task);
#else
  if(n) callback(task);
#endif
#if CASE == 35
  return 0;
#else
  return n ? pid:0;
#endif
}
#endif
#if CASE >= 41
extern void _raw_spin_lock(raw_spinlock_t *) __ksym;
#if CASE == 47
#define SCALAR_ROLE __attribute__((btf_decl_tag("arg:untrusted")))
#elif CASE == 50
#define SCALAR_ROLE __attribute__((btf_decl_tag("arg:readonly")))
#else
#define SCALAR_ROLE
#endif
__attribute__((noinline)) unsigned long long scalar_counted(
    raw_spinlock_t *value SCALAR_ROLE,void (*callback)(raw_spinlock_t *),unsigned n) {
#if CASE != 46
  unsigned first=*(volatile unsigned *)value;
#endif
#if CASE == 48 || CASE == 49
  if(callback) callback(value);
#else
  if(n) callback(value);
#endif
#if CASE == 46
  return 0;
#else
  return n ? first:0;
#endif
}
#endif
#if CASE >= 51
#if CASE == 59
#define UNION_ROLE __attribute__((btf_decl_tag("arg:nullable")))
#else
#define UNION_ROLE
#endif
__attribute__((noinline)) unsigned long long union_invoke(
    unsigned long long (*callback)(void) UNION_ROLE,unsigned flag) {
#if CASE == 58
  if(!flag) return 0;
#endif
  unsigned long long value;
  if(flag) {
    bpf_get_prandom_u32();
    value=callback();
    bpf_ktime_get_ns();
  } else {
    bpf_ktime_get_ns();
    value=callback();
    bpf_get_prandom_u32();
  }
  return value;
}
#endif
SEC("syscall") int control(void *ctx) {
#if CASE == 8 || CASE == 10 || CASE == 13
  unsigned a=bpf_get_prandom_u32(),b=bpf_get_prandom_u32();
#endif
#if CASE == 51
  return union_invoke(sched_clock,0);
#elif CASE == 52
  return union_invoke(sched_clock,1);
#elif CASE == 53
  return union_invoke(sched_clock,bpf_get_prandom_u32());
#elif CASE == 54 || CASE == 58
  return union_invoke(0,0);
#elif CASE == 55
  return union_invoke(0,1);
#elif CASE == 56
  return union_invoke((unsigned long long (*)(void))&observed,0);
#elif CASE == 57
  return union_invoke((unsigned long long (*)(void))wake_up_process,0);
#elif CASE == 59
  return union_invoke(sched_clock,0);
#elif CASE >= 41
  struct task_struct *task=(struct task_struct *)bpf_get_current_task_btf();
  raw_spinlock_t *value=&task->pi_lock;
#if CASE == 43
  return scalar_counted((raw_spinlock_t *)1UL,_raw_spin_lock,1);
#elif CASE == 42 || CASE == 49
  return scalar_counted(value,0,0);
#elif CASE == 44
  return scalar_counted(value,0,1);
#elif CASE == 45
  return scalar_counted(value,(void (*)(raw_spinlock_t *))sched_clock,1);
#else
  return scalar_counted(value,_raw_spin_lock,1);
#endif
#elif CASE >= 30
#if CASE == 33
  struct task_struct *task=(struct task_struct *)1UL;
#elif CASE == 40
  struct task_struct *task=0;
#else
  struct task_struct *task=(struct task_struct *)bpf_get_current_task_btf();
#endif
#if CASE == 31 || CASE == 36 || CASE == 40
  return data_counted(task,0,0);
#elif CASE == 32
  return data_counted(task,0,1);
#elif CASE == 34
  return data_counted(task,(int (*)(struct task_struct *))sched_clock,1);
#elif CASE == 38
  return data_counted(task,(int (*)(void *))wake_up_process,1);
#else
  return data_counted(task,wake_up_process,1);
#endif
#elif CASE == 4
  return counted(sched_clock,1,0);
#elif CASE == 5
  return counted(0,0,0);
#elif CASE == 6
  return counted(0,1,0);
#elif CASE == 7
  return counted(0,0,1);
#elif CASE == 8
  return counted(0,a,0);
#elif CASE == 9
  return counted((unsigned long long (*)(void))&observed,0,0);
#elif CASE == 10
  return counted(sched_clock,a,b);
#elif CASE == 11
  return wide(0,0);
#elif CASE == 12
  return wide(0,1);
#elif CASE == 13
  return wide(sched_clock,a);
#elif CASE == 14
  return pair(sched_clock,1,sched_clock,1);
#elif CASE == 15
  return pair(0,0,0,0);
#elif CASE == 16
  return pair(0,0,0,1);
#elif CASE == 17
  return pair(0,1,sched_clock,0);
#elif CASE == 18
  return stacked(0,0,0,0,0,0,sched_clock,1);
#elif CASE == 19
  return stacked(0,0,0,0,0,0,0,0);
#elif CASE == 20
  return stacked(0,0,0,0,0,0,0,1);
#elif CASE == 21
  return counted(sched_clock,0,1);
#elif CASE == 22
  return counted(0,(unsigned)0x100000000ULL,0);
#elif CASE == 23
  return counted(0,(unsigned)0x100000001ULL,0);
#elif CASE >= 24 && CASE <= 28
  return malformed(sched_clock,0);
#elif CASE == 29
  return wide(0,0x100000000ULL);
#elif CASE == 1 || CASE == 2
  return invoke(0);
#elif CASE == 3
  return invoke((unsigned long long (*)(void))&observed);
#else
  return invoke(sched_clock);
#endif
}
char LICENSE[] SEC("license") = "GPL";
""")
    files = {'driver':driver}
    cases=range(60 if call_union else 51 if scalar_data else 41 if data_protocol else 30 if count_protocol else 4)
    for case in cases:
        bc = tmp_path/f'case-{case}.bc'
        original = tmp_path/f'original-{case}.bc'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-Xclang', '-disable-llvm-passes', *includes, *(['-funsigned-char'] if data_protocol and case >= 30 else []), f'-DCASE={case}', '-emit-llvm', '-c', source, '-o', original], commands, output / 'commands.json', newline='\n')
        run_recorded(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', original, '-o', bc], commands, output / 'commands.json', newline='\n')
        for arm,codegen in [('before',baseline),('after',candidate)]:
            obj = tmp_path/f'{arm}-{case}.o'
            run_recorded([codegen, bc, '-o', obj], commands, output / 'commands.json', newline='\n')
            files[obj.name] = obj
    launch = ''
    for arm in ['before','after']:
        launch += '/driver '+' '.join(f'/{arm}-{case}.o'for case in cases)
        launch += f' > /output/{arm}.csv 2> /output/{arm}.log\n'
        launch += f'echo $? > /output/{arm}.rc\n'
        for case in cases:
            launch += f'mv /output/control-{case}.verifier /output/{arm}-{case}.verifier\n'
    if count_protocol:
        execution_cases=[5,11,15,19,22]+([31] if data_protocol else [])+([42,49] if scalar_data else [])+([58] if call_union else [])
        launch+='/driver --execute '+' '.join(f'/after-{case}.o'for case in execution_cases)
        launch+=' > /output/execution.csv 2> /output/execution.log\n'
        launch+='echo $? > /output/execution.rc\n'
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image').resolve(),
          files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    raw = output/'candidate'
    def read(name):
        return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
    rows = {arm:list(csv.DictReader(io.StringIO(read(arm+'.csv'))))
            for arm in ['before','after']}
    assert all(read(arm+'.rc').strip()=='0'for arm in rows),rows
    positives={4,5,10,11,13,14,15,18,19,21,22}
    after_expected=['1','1','0','0']+['1' if case in positives else '0'for case in range(4,30)] if count_protocol else ['1','1','0','0']
    before_expected=after_expected.copy() if data_protocol else ['1','1','0','0']+['0']*26 if count_protocol else ['0','1','0','0']
    if data_protocol:
        before_expected+=['1' if case==36 else '0'for case in range(30,41)]
        after_expected+=['1' if case in {30,31,36,37}else '0'for case in range(30,41)]
    if scalar_data:
        before_expected=after_expected.copy()+['0']*10
        after_expected+=['1' if case in {41,42,48,49}else '0'for case in range(41,51)]
    if call_union:
        before_expected=after_expected.copy()+['1' if case==58 else '0'for case in range(51,60)]
        after_expected+=['1' if case in {51,52,53,58}else '0'for case in range(51,60)]
    assert [r['loaded']for r in rows['before']]==before_expected,rows
    assert [r['loaded']for r in rows['after']]==after_expected,rows
    if not count_protocol:
        pass
    else:
        for case in [6,7,8,12,16,17,20,23,29]:
            assert 'callback requires non-NULL when count' in read(f'after-{case}.verifier')
    assert 'matching typed native callback'in read('after-2.verifier')
    assert 'matching typed native callback'in read('after-3.verifier')
    if data_protocol:
        for case in ([] if scalar_data else [30,31,37]):
            assert 'fixed memory cannot erase typed write authority' in read(f'before-{case}.verifier')
        assert 'callback requires non-NULL when count' in read('after-32.verifier')
        assert 'typed pointer requires a pointer or literal NULL' in read('after-33.verifier')
        assert 'Possibly NULL pointer passed to trusted arg0' in read('after-35.verifier')
        assert 'matching typed native callback' in read('after-34.verifier')
    if scalar_data:
        for case in ([] if call_union else [41,42,48,49]):
            assert 'fixed memory cannot erase typed write authority' in read(f'before-{case}.verifier')
        assert 'typed pointer requires a pointer or literal NULL' in read('after-43.verifier')
        assert 'callback requires non-NULL when count' in read('after-44.verifier')
        assert 'matching typed native callback' in read('after-45.verifier')
        assert 'Possibly NULL pointer passed to trusted arg0' in read('after-46.verifier')
        assert 'must be referenced or trusted' in read('after-47.verifier')
    if call_union:
        for case in [54,55,56,57]:
            assert 'matching typed native callback' in read(f'after-{case}.verifier')
        assert 'arg#0 has invalid combination of tags' in read('after-59.verifier')




    if count_protocol:
        assert read('execution.rc').strip()=='0'
        execution=list(csv.DictReader(io.StringIO(read('execution.csv'))))
        assert len(execution)==len(execution_cases) and all(r['loaded']=='1' and r['error']=='0'for r in execution)
        for index,r in enumerate(execution):
            values=list(csv.DictReader(io.StringIO(read(f'run-{index}.csv'))))
            assert len(values)==int(r['runs']) and all(int(v['result'])==0 for v in values)


@pytest.mark.guest
def test_callback_owner_arguments(request, tmp_path):
    """Typed callback owners retain their field prototypes and source guards."""
    from tests.toolchain import build
    from tools.aot.frames import frames
    import json
    candidate=os.environ.get('EBPFOS_UNUSED_ARGUMENT_CODEGEN')
    baseline=os.environ.get('EBPFOS_CALLBACK_BASELINE_CODEGEN')
    supplied=os.environ.get('EBPFOS_UNUSED_ARGUMENT_BTF')
    optional_owner=bool(os.environ.get('EBPFOS_CALLBACK_OPTIONAL_OWNER'))
    callback_input=bool(os.environ.get('EBPFOS_CALLBACK_INPUT'))
    callback_namespace=os.environ.get('EBPFOS_CALLBACK_NAMESPACE')
    callback_joins=bool(os.environ.get('EBPFOS_CALLBACK_JOIN'))
    callback_forward=bool(os.environ.get('EBPFOS_CALLBACK_FORWARD'))
    if not candidate or not baseline or not supplied:
        pytest.skip('set paired production codegens and matching image BTF')
    output=request.config.getoption('--guest-results')/'callback-owner'
    output.mkdir(parents=True,exist_ok=True)
    library=libbpf();includes=['-I'+str(library.parent.parent/'uapi'),
        '-I'+str(ROOT/'kernel/tools/lib'),'-I/usr/include/x86_64-linux-gnu']
    commands=[]
    def run(argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
        (output/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        r.check_returncode()
    header=tmp_path/'header'
    run_recorded(['cc', '-O2', *includes, ROOT / 'tools/componentizer/btf/btf_header.c', library, '-lelf', '-lz', '-lzstd', '-o', header], commands, output / 'commands.json', newline='\n')
    (tmp_path/'native.h').write_bytes(subprocess.check_output([header,supplied,'clockevents_tick_resume']))
    exporter=tmp_path/'exporter'
    run_recorded(['cc', '-O2', '-static', '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections', *includes, '-I' + str(ROOT / 'kernel/include/uapi'), ROOT / 'runtime/aot/image_export.c', ROOT / 'runtime/link/entry_bpf.c', library, '-lelf', '-lz', '-lzstd', '-o', exporter], commands, output / 'commands.json', newline='\n')
    source=tmp_path/'owner.c'
    source.write_text(r"""
#include "native.h"
#if CASE == 1
#define ROLE __attribute__((btf_decl_tag("arg:untrusted")))
#elif CASE == 2
#define ROLE __attribute__((btf_decl_tag("arg:readonly")))
#elif CASE == 3
#define ROLE __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable")))
#elif CASE == 4
#define ROLE __attribute__((btf_decl_tag("arg:trusted")))
#else
#define ROLE
#endif
#if CASE >= 6
#if CASE == 7
#define INPUT_ROLE __attribute__((btf_decl_tag("arg:untrusted")))
#else
#define INPUT_ROLE
#endif
void clockevents_exchange_device(struct clock_event_device *old INPUT_ROLE,
    struct clock_event_device *next __attribute__((btf_decl_tag("arg:trusted")))) {
  if (old->next_event && next->tick_resume) next->tick_resume(old);
}
#else
int clockevents_tick_resume(struct clock_event_device *dev ROLE) {
#if CASE == 3 || CASE == 5
 if(!dev) return 0;
#endif
#if CASE == 4
 if(dev->cpumask) return ((int (*)(struct clock_event_device *))dev->cpumask)(dev);
#else
 if(dev->tick_resume) return dev->tick_resume(dev);
#endif
 return 0;
}
#endif
""")
    packager=build('../aot/census_unit.cpp')
    files={'exporter':exporter};launch=''
    cases=range(8 if callback_input else 6)
    for case in cases:
        bc=tmp_path/f'case-{case}.bc';load=tmp_path/f'load-{case}.bc'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, f'-DCASE={case}', '-emit-llvm', '-c', source, '-o', bc], commands, output / 'commands.json', newline='\n')
        symbol='clockevents_exchange_device' if case>=6 else 'clockevents_tick_resume'
        run_recorded([packager, '--native-entry', '.text.' + symbol, bc, symbol, load], commands, output / 'commands.json', newline='\n')
        for arm,codegen in [('before',baseline),('after',candidate)]:
            obj=tmp_path/f'{arm}-{case}.o';run_recorded([codegen, load, '-o', obj], commands, output / 'commands.json', newline='\n')
            frame=tmp_path/f'{arm}-{case}.frames'
            frame.write_text(''.join(f'{n}\t{size}\n'for n,size in frames(obj).items()))
            plan=tmp_path/f'{arm}-{case}.tsv'
            plan.write_text(f'/{obj.name}\t{symbol}\t{symbol}\tauto\t/{frame.name}\n')
            files.update({obj.name:obj,frame.name:frame,plan.name:plan})
            launch+=f'/exporter /{plan.name} /output/{arm}-{case} > /output/{arm}-{case}.stdout 2> /output/{arm}-{case}.stderr\n'
    # Check the actual compiled-call boundary too: NULL remains a valid
    # source input, while an initialized scalar is not a typed owner.
    check=tmp_path/'call-check'
    run_recorded(['cc', '-O2', '-static', *includes, ROOT / 'runtime/tests/native_call_check.c', library, '-lelf', '-lz', '-lzstd', '-o', check], commands, output / 'commands.json', newline='\n')
    files['call-check']=check
    caller=tmp_path/'caller.c'
    caller.write_text(r'''
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#include "native.h"
#ifdef OPTIONAL_OWNER
volatile unsigned long long callback_control;
#endif
__attribute__((noinline)) unsigned long long invoke_owner(struct clock_event_device *dev
#ifdef OPTIONAL_OWNER
 , unsigned long long skip
#endif
 ) {
#ifdef OPTIONAL_OWNER
 if (skip) return 17;
#endif
 if (!dev) return 0;
#ifdef CALLBACK_JOIN
 int (*callback)(struct clock_event_device *);
 if (dev->next_event) {
   callback=dev->tick_resume;
   if (!callback) return 0;
 } else {
   callback=dev->set_state_shutdown;
   if (!callback) return 0;
 }
 callback(dev);
#else
 int (*callback)(struct clock_event_device *) = dev->tick_resume;
 if (callback) callback(dev);
#endif
 return 0;
}
SEC("syscall") unsigned long long control(void *ctx) {
 return invoke_owner((struct clock_event_device *)(unsigned long)BAD_OWNER
#ifdef OPTIONAL_OWNER
 , callback_control
#endif
 );
}
char LICENSE[] SEC("license") = "GPL";
''')
    for case in range(2):
        original=tmp_path/f'caller-original-{case}.bc';bc=tmp_path/f'caller-{case}.bc'
        run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-Xclang', '-disable-llvm-passes', *includes, *(['-DOPTIONAL_OWNER'] if optional_owner else []), *(['-DCALLBACK_JOIN'] if callback_joins else []), f'-DBAD_OWNER={case}', '-emit-llvm', '-c', caller, '-o', original], commands, output / 'commands.json', newline='\n')
        run_recorded(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', original, '-o', bc], commands, output / 'commands.json', newline='\n')
        for arm,codegen in [('before',baseline),('after',candidate)]:
            obj=tmp_path/f'{arm}-caller-{case}.o';run_recorded([codegen, bc, '-o', obj], commands, output / 'commands.json', newline='\n')
            files[obj.name]=obj

    if callback_input:
        (tmp_path/'task-native.h').write_bytes(subprocess.check_output([header,supplied,'wake_up_process']))
        data_caller=tmp_path/'data-caller.c'
        data_caller.write_text(r"""
#include <asm-generic/int-ll64.h>
#include "task-native.h"
typedef __u16 __be16;
typedef __u32 __be32;
typedef __u32 __wsum;
#include <bpf/bpf_helpers.h>
extern int wake_up_process(struct task_struct *) __ksym;
extern unsigned long long sched_clock(void) __ksym;
#ifdef CALLBACK_JOIN
#define CALLBACK_PAIR(cb) cb, cb
#else
#define CALLBACK_PAIR(cb) cb
#endif
__attribute__((noinline)) unsigned long long invoke_input(
    struct task_struct *task, int (*callback)(struct task_struct *)
#ifdef CALLBACK_JOIN
    , int (*other)(struct task_struct *)
#endif
    ) {
#ifdef CALLBACK_FORWARD
  if (!task) return 0;
  if (callback) callback(task);
#elif defined(CALLBACK_JOIN)
  if (!task->pid) return 0;
  int (*selected)(struct task_struct *);
  if (task->prio) {
    if (!callback) return 0;
    selected=callback;
  } else {
    if (!other) return 0;
    selected=other;
  }
  selected(task);
#else
  if (task->pid && callback) callback(task);
#endif
  return 0;
}
SEC("syscall") unsigned long long control(void *ctx) {
#if INPUT_CASE == 2
  struct task_struct *task=(struct task_struct *)1UL;
#elif INPUT_CASE == 4
  struct task_struct *task=0;
#else
  struct task_struct *task=(struct task_struct *)bpf_get_current_task_btf();
#endif
#if INPUT_CASE == 1
  return invoke_input(task,CALLBACK_PAIR(wake_up_process));
#elif INPUT_CASE == 3
  return invoke_input(task,CALLBACK_PAIR((int (*)(struct task_struct *))sched_clock));
#else
  return invoke_input(task,CALLBACK_PAIR(0));
#endif
}
char LICENSE[] SEC("license")="GPL";
""")
        for case in range(5):
            original=tmp_path/f'data-original-{case}.bc';bc=tmp_path/f'data-{case}.bc'
            run_recorded(['clang-18', '-target', 'bpf', '-O2', '-g', '-Xclang', '-disable-llvm-passes', *includes, *(['-funsigned-char'] if callback_namespace else []), *(['-DCALLBACK_JOIN'] if callback_joins else []), *(['-DCALLBACK_FORWARD'] if callback_forward else []), f'-DINPUT_CASE={case}', '-emit-llvm', '-c', data_caller, '-o', original], commands, output / 'commands.json', newline='\n')
            run_recorded(['opt-18', '-passes=function(mem2reg,instcombine,simplifycfg)', original, '-o', bc], commands, output / 'commands.json', newline='\n')
            for arm,codegen in [('before',baseline),('after',candidate)]:
                obj=tmp_path/f'{arm}-data-{case}.o';run_recorded([codegen, bc, '-o', obj], commands, output / 'commands.json', newline='\n')
                files[obj.name]=obj
        for arm in ['before','after']:
            launch+='/call-check '+' '.join(f'/{arm}-data-{case}.o' for case in range(5))
            launch+=f' > /output/{arm}-data.csv 2> /output/{arm}-data.log\n'
            for case in range(5):
                launch+=f'mv /output/control-{case}.verifier /output/{arm}-data-{case}.verifier\n'
        # These callers remain load-only; component publication and Native
        # callback execution require separate checks.
    for arm in ['before','after']:
        launch+=f'/call-check /{arm}-caller-0.o /{arm}-caller-1.o > /output/{arm}-callers.csv 2> /output/{arm}-callers.log\n'
        for case in range(2):
            launch+=f'mv /output/control-{case}.verifier /output/{arm}-caller-{case}.verifier\n'
    # Execute only the accepted literal-NULL fixture; negative objects remain load-only.
    launch+='/call-check --execute /after-caller-0.o > /output/caller-execution.csv 2> /output/caller-execution.log\n'
    launch+='echo $? > /output/caller-execution.rc\n'
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image').resolve(),
          files,launch,'candidate',memory_mib=2048,timeout_seconds=240,retire_staging=True)
    raw=output/'candidate';rows={}
    for arm in ['before','after']:
        for case in cases:
            path=raw/f'{arm}-{case}/loads.csv.gz'
            row=list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
            assert len(row)==1,row
            rows[arm,case]=row[0]
    (output/'verdicts.json').write_text(json.dumps({f'{a}-{c}':v for(a,c),v in rows.items()},indent=2)+'\n')
    from tools.eval.whole_image.verifier_diagnostics import verifier_failure
    # The target/type diagnostic clears, but the native-entry load still
    # returns EOPNOTSUPP without a terminating verifier diagnostic. This
    # is a protocol check, not proof of publication or a verified-tier gain.
    for arm,case in [('before',0),('after',0),('before',3),('after',3),('after',5)]:
        row=rows[arm,case]
        assert row['verified_error']=='-95'and verifier_failure(row['rejection'])[0]=='no terminating verifier diagnostic',rows
    if optional_owner:
        row=rows['before',5]
        assert row['verified_error']=='-95'and verifier_failure(row['rejection'])[0]=='no terminating verifier diagnostic',rows
    else:
        pass
    for case in [1,2,4]:
        assert all(rows[arm,case]['tier']!='verified'and rows[arm,case]['rejection']
                   for arm in ['before','after']),rows

    if callback_input:
        # The preceding raw-buffer baseline stops before the callback.
        # Joined-target mode uses modern compilers on both sides; their
        # existing direct data-object contract is unchanged here.
        if callback_joins:
            row=rows['before',6]
            assert row['verified_error']=='-95' and verifier_failure(row['rejection'])[0]=='no terminating verifier diagnostic',rows
        else:
            assert "R1 invalid mem access 'mem_or_null'" in rows['before',6]['rejection'],rows
        row=rows['after',6]
        assert row['verified_error']=='-95' and verifier_failure(row['rejection'])[0]=='no terminating verifier diagnostic',rows
        assert all(rows[arm,7]['tier']!='verified' and 'R1 must be referenced or trusted' in rows[arm,7]['rejection']
                   for arm in ['before','after']),rows

    def caller_read(name):
        return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
    callers={arm:list(csv.DictReader(io.StringIO(caller_read(arm+'-callers.csv'))))
             for arm in ['before','after']}
    (output/'caller-verdicts.json').write_text(json.dumps(callers,indent=2)+'\n')
    assert [r['loaded']for r in callers['before']]==(['1','0'] if callback_forward or callback_input and not callback_joins else ['0','0']),callers
    assert [r['loaded']for r in callers['after']]==['1','0'],callers
    assert 'typed pointer requires a pointer or literal NULL'in caller_read('after-caller-1.verifier')
    assert caller_read('caller-execution.rc').strip() == '0'
    execution = list(csv.DictReader(io.StringIO(caller_read('caller-execution.csv'))))
    assert len(execution) == 1 and execution[0]['loaded'] == '1' and execution[0]['error'] == '0'
    values = list(csv.DictReader(io.StringIO(caller_read('run-0.csv'))))
    assert values and len(values) == int(execution[0]['runs'])
    assert all(int(row['result']) == (17 if optional_owner and int(row['input']) else 0)
               for row in values)

    if callback_input:
        data={arm:list(csv.DictReader(io.StringIO(caller_read(arm+'-data.csv'))))
              for arm in ['before','after']}
        (output/'data-verdicts.json').write_text(json.dumps(data,indent=2)+'\n')
        assert [r['loaded'] for r in data['before']]==['0']*5,data
        expected=(['1','1','0','0','1'] if callback_forward else ['1','1','0','0','0']) if callback_namespace=='after' else ['0']*5
        assert [r['loaded'] for r in data['after']]==expected,data
        for case in [0,1]:
            assert 'fixed memory cannot erase typed write authority' in caller_read(f'before-data-{case}.verifier')
            diagnostic=caller_read(f'after-data-{case}.verifier')
            if callback_namespace=='after':
                assert 'expected pointer to STRUCT task_struct' not in diagnostic
                # Ordinary program loading is not component publication or execution.
                assert data['after'][case]['loaded']=='1' and data['after'][case]['error']=='0',data
            else:
                assert 'expected pointer to STRUCT task_struct but R1 has a pointer to STRUCT task_struct' in diagnostic
        assert 'typed pointer requires a pointer or literal NULL' in caller_read('after-data-2.verifier')
        assert 'matching typed native callback' in caller_read('after-data-3.verifier')
