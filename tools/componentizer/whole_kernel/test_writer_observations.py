#!/usr/bin/env python3
"""A differential driver must not hide nonzero writes behind link identity."""
import argparse,ctypes,json,struct,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
struct links { void *p[4][2];word values[3]; };
void moving_many(struct links *p) { for(word i=0;i<4;i++){p->p[i][0]=&p->p[i][0];p->p[i][1]=&p->p[i][0];}for(word i=0;i<3;i++)p->values[i]=i+7; }
struct record { void *volatile head; word tail; };
word atomic_rmw(struct record *p,word seed,word mask) { return __atomic_fetch_xor(&p->tail,mask,__ATOMIC_SEQ_CST); }
word atomic_exchange(struct record *p,word seed,word expected,word replacement) { return __atomic_compare_exchange_n(&p->tail,&expected,replacement,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST) ? expected : expected^1; }
struct bool_record { _Bool input; word output; };
void bool_copy(struct bool_record *p) { p->output=p->input ? 11 : 17; }
void clear_then_link(struct record *p) { p->head=0;p->head=&p->tail; }
void link_then_clear(struct record *p) { p->head=&p->tail;p->head=0; }
void conditional_link(struct record *p,unsigned n) { p->head=0;if(n)p->head=&p->tail; }
word conditional_only(struct record *p,unsigned n) { word old=(word)p->head;if(n)p->head=&p->tail;return old; }
void arbitrary_then_link(struct record *p,word n) { *(volatile word *)&p->head=n;p->head=&p->tail; }
void arbitrary_zero_link(struct record *p,word n) { *(volatile word *)&p->head=n;p->head=0;if(n)p->head=&p->tail; }
void link_then_arbitrary(struct record *p,word n) { p->head=&p->tail;*(volatile word *)&p->head=n; }
void differing_targets(struct record *p,unsigned n) { p->head=&p->head;if(n)p->head=&p->tail; }
void straight_targets(struct record *p) { p->head=&p->head;p->head=&p->tail; }
void straight_restore(struct record *p) {p->head=&p->head;p->head=&p->tail;p->head=&p->head;}
void dynamic_targets(struct record *p,unsigned n) {p->head=&p->head;*(void *volatile *)((char *)p+(n&1)*8)=&p->tail;}
void dynamic_restore(struct record *p,unsigned n) {p->head=&p->head;p->head=&p->tail;*(void *volatile *)((char *)p+(n&1)*8)=&p->head;}
void cross_record(struct record *p,struct record *q) {p->head=&p->tail;p->head=&q->tail;q->head=&p->tail;p->tail=17;q->tail=19;}
void partial_then_link(struct record *p,unsigned n) { *(volatile unsigned *)&p->head=n;p->head=&p->tail; }
struct configuration { word wide;unsigned char bytes[3];_Bool bit; };
extern struct configuration config;
void configuration_read(struct bool_record *p) { word n,m;__asm__ volatile("movq %1,%0" : "=r"(n) : "m"(config.wide));__asm__ volatile("movq %1,%0" : "=r"(m) : "m"(*(word *)config.bytes));p->output=n^m; }
extern void *pointer_config;
void pointer_configuration(struct bool_record *p) { p->output=(word)pointer_config; }
'''
def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('--driver',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
    def run(label,argv):
        argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(argv=argv,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (a.out/(label+'.log')).write_text(r.stdout+r.stderr);return r
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc']).check_returncode()
    accepted=('clear_then_link','link_then_clear','conditional_link','conditional_only','atomic_rmw','atomic_exchange','straight_targets','straight_restore','cross_record')
    excluded=('arbitrary_then_link','arbitrary_zero_link','link_then_arbitrary','differing_targets','partial_then_link','dynamic_targets','dynamic_restore')
    for entry in accepted+excluded:
        r=run(entry,[a.driver.resolve(),'--input',a.out/'source.bc','--entry',entry,'--memory-input','--out',a.out/(entry+'.bc')])
        if entry in excluded:
            assert r.returncode==2 and 'unsupported writer view' in r.stderr and not (a.out/(entry+'.bc')).exists(),entry
            continue
        r.check_returncode()
        run(entry+'-verify',['opt-18','-passes=verify','-disable-output',a.out/(entry+'.bc')]).check_returncode()
        for source,name in [('source',entry+'-original'),(entry,entry+'-cloned')]:
            run(name,['llvm-extract-18','--func='+entry,a.out/(source+'.bc'),'-o',a.out/(name+'.bc')]).check_returncode()
        run(entry+'-unchanged',['llvm-diff-18',a.out/(entry+'-original.bc'),a.out/(entry+'-cloned.bc')]).check_returncode()
    # With no source store on one path, starting the observed slot with
    # arbitrary bits would invalidate the NULL-or-fixed-link observation.
    run('native-domain',[a.driver.resolve(),'--input',a.out/'source.bc','--entry','conditional_only',
        '--memory-input','--native','--out',a.out/'native.bc']).check_returncode()
    run('native-object',['clang-18','-shared','-fPIC',a.out/'native.bc','-o',a.out/'native.so']).check_returncode()
    library=ctypes.CDLL(str((a.out/'native.so').resolve()))
    request=ctypes.c_uint64*6;driver=library.__v_scalar_driver
    driver.argtypes=[ctypes.POINTER(ctypes.c_uint64)];driver.restype=ctypes.c_uint32
    for value in (0,1,17,0xffffffffffffffff):
        data=request(0,value,0xdeadbeef,0,0,0)
        assert driver(data)==0 and data[5]==0,value
    for name,expected in [('straight_targets',(1,)),('straight_restore',(1,)),('cross_record',(1,17,1,19))]:
        run(name+'-native',[a.driver.resolve(),'--input',a.out/'source.bc','--entry',name,
            '--memory-input','--native','--out',a.out/(name+'-native.bc')]).check_returncode()
        run(name+'-object',['clang-18','-shared','-fPIC',a.out/(name+'-native.bc'),'-o',a.out/(name+'.so')]).check_returncode()
        linked=ctypes.CDLL(str((a.out/(name+'.so')).resolve())).__v_scalar_driver
        linked.argtypes=[ctypes.POINTER(ctypes.c_uint64)];linked.restype=ctypes.c_uint32
        data=request(0,29,41,53,67,0)
        assert linked(data)==0 and tuple(data[:len(expected)])==expected,(name,list(data))
    for name in ('atomic_rmw','atomic_exchange'):
        run(name+'-native',[a.driver.resolve(),'--input',a.out/'source.bc','--entry',name,
            '--memory-input','--native','--out',a.out/(name+'-native.bc')]).check_returncode()
        run(name+'-object',['clang-18','-shared','-fPIC',a.out/(name+'-native.bc'),'-o',a.out/(name+'.so')]).check_returncode()
        atomic=ctypes.CDLL(str((a.out/(name+'.so')).resolve())).__v_scalar_driver
        atomic.argtypes=[ctypes.POINTER(ctypes.c_uint64)];atomic.restype=ctypes.c_uint32
        for seed in range(64):
            initial=(seed<<32)|seed
            operand=initial if seed%2 else initial^0xdeadbeef
            replacement=0xffffffffffffffff^initial
            data=request(0,initial,operand,replacement,0,0)
            assert atomic(data)==0
            expected=(initial^operand,initial) if name=='atomic_rmw' else (
                (replacement,initial) if operand==initial else (initial,initial^1))
            assert (data[0],data[5])==expected,(name,seed,list(data))
    run('many-native',[a.driver.resolve(),'--input',a.out/'source.bc','--entry','moving_many',
        '--memory-input','--native','--observation-selector','--view-input',a.out/'source.bc',
        '--out',a.out/'many.bc']).check_returncode()
    run('many-object',['clang-18','-shared','-fPIC',a.out/'many.bc','-o',a.out/'many.so']).check_returncode()
    many=ctypes.CDLL(str((a.out/'many.so').resolve())).__v_scalar_driver
    many.argtypes=[ctypes.POINTER(ctypes.c_uint64)];many.restype=ctypes.c_uint32
    expected=((1,1,1,1,1),(1,1,1,7,8),(9,0,0,0,0))
    for index,values in enumerate(expected):
        data=request(index,17,29,41,53,0)
        assert many(data)==0 and tuple(data[:5])==values,index
    for source,name in [('source','many-original'),('many','many-cloned')]:
        run(name,['llvm-extract-18','--func=moving_many',a.out/(source+'.bc'),'-o',a.out/(name+'.bc')]).check_returncode()
    run('many-unchanged',['llvm-diff-18',a.out/'many-original.bc',a.out/'many-cloned.bc']).check_returncode()
    (a.out/'larger.c').write_text(SOURCE.replace('void *p[4][2]','void *p[5][2]'))
    run('larger-source',['clang-18','-O1','-g','-emit-llvm','-c',a.out/'larger.c','-o',a.out/'larger.bc']).check_returncode()
    rejected=run('view-extent',[a.driver.resolve(),'--input',a.out/'source.bc','--entry','moving_many',
        '--memory-input','--observation-selector','--view-input',a.out/'larger.bc','--out',a.out/'rejected.bc'])
    assert rejected.returncode==2 and not (a.out/'rejected.bc').exists()
    run('bool-native',[a.driver.resolve(),'--input',a.out/'source.bc','--entry','bool_copy',
        '--memory-input','--native','--out',a.out/'bool.bc']).check_returncode()
    run('bool-object',['clang-18','-shared','-fPIC',a.out/'bool.bc','-o',a.out/'bool.so']).check_returncode()
    boolean=ctypes.CDLL(str((a.out/'bool.so').resolve())).__v_scalar_driver
    boolean.argtypes=[ctypes.POINTER(ctypes.c_uint64)];boolean.restype=ctypes.c_uint32
    for value in (0,1,2,17,0xffffffff,0xffffffffffffffff):
        data=request(0,value,29,41,53,0)
        bit=(value>>1)%2
        assert boolean(data)==0 and tuple(data[:2])==(bit,11 if bit else 17),value
    for source,name in [('source','bool-original'),('bool','bool-cloned')]:
        run(name,['llvm-extract-18','--func=bool_copy',a.out/(source+'.bc'),'-o',a.out/(name+'.bc')]).check_returncode()
    run('bool-unchanged',['llvm-diff-18',a.out/'bool-original.bc',a.out/'bool-cloned.bc']).check_returncode()
    # A scalar memory field can use the independently varied first request
    # word. The default secondary corpus may miss a real equality branch.
    # Rotate diagnostic inputs only; retain the original source body.
    for word in (0,5):
        name='rotated-'+str(word)
        run(name,[a.driver.resolve(),'--input',a.out/'source.bc','--entry','bool_copy',
            '--memory-input','--native','--writer-input-word',str(word),
            '--out',a.out/(name+'.bc')]).check_returncode()
        run(name+'-object',['clang-18','-shared','-fPIC',a.out/(name+'.bc'),'-o',a.out/(name+'.so')]).check_returncode()
        rotated=ctypes.CDLL(str((a.out/(name+'.so')).resolve())).__v_scalar_driver
        rotated.argtypes=[ctypes.POINTER(ctypes.c_uint64)];rotated.restype=ctypes.c_uint32
        for value in (0,1,2,17,0xffffffff,0xffffffffffffffff):
            data=request(value,1,29,41,53,0)
            bit=(value>>1)%2
            assert rotated(data)==0 and tuple(data[:2])==(bit,11 if bit else 17),value
        run(name+'-extract',['llvm-extract-18','--func=bool_copy',a.out/(name+'.bc'),'-o',a.out/(name+'-body.bc')]).check_returncode()
        run(name+'-unchanged',['llvm-diff-18',a.out/'bool-original.bc',a.out/(name+'-body.bc')]).check_returncode()
    # An explicit native configuration input preserves the source asm while
    # owning its storage privately. It cannot introduce pointer storage or
    # become a compiled-kernel storage provider.
    configuration=struct.pack('<Q',0x123456789abcdef0)+bytes((3,5,7,1,11,13,17,19))
    (a.out/'config.bin').write_bytes(configuration)
    options=[a.driver.resolve(),'--input',a.out/'source.bc','--memory-input','--native',
             '--instruction-effects','--entry','configuration_read']
    setting='--scalar-global-input=config='+str((a.out/'config.bin').resolve())
    run('config-native',[*options,setting,'--out',a.out/'config.bc']).check_returncode()
    run('config-object',['clang-18','-shared','-fPIC',a.out/'config.bc','-o',a.out/'config.so']).check_returncode()
    config=ctypes.CDLL(str((a.out/'config.so').resolve())).__v_scalar_driver
    config.argtypes=[ctypes.POINTER(ctypes.c_uint64)];config.restype=ctypes.c_uint32
    data=request(0,0,0,0,0,0)
    assert config(data)==0 and data[0]==(0x123456789abcdef0^int.from_bytes(configuration[8:],'little'))
    for source,name in [('source','config-original'),('config','config-cloned')]:
        run(name,['llvm-extract-18','--func=configuration_read',a.out/(source+'.bc'),'-o',a.out/(name+'.bc')]).check_returncode()
    run('config-unchanged',['llvm-diff-18',a.out/'config-original.bc',a.out/'config-cloned.bc']).check_returncode()
    (a.out/'short-config.bin').write_bytes(bytes(8))
    for label,argv in (
        ('config-short',[*options,'--scalar-global-input=config='+str((a.out/'short-config.bin').resolve())]),
        ('config-pointer',[a.driver.resolve(),'--input',a.out/'source.bc','--memory-input','--native',
            '--instruction-effects','--entry','pointer_configuration',
            '--scalar-global-input=pointer_config='+str((a.out/'short-config.bin').resolve())]),
        ('config-bpf',[str(x) for x in options if x!='--native']+[setting])):
        rejected=run(label,[*argv,'--out',a.out/(label+'.bc')])
        assert rejected.returncode==2 and not (a.out/(label+'.bc')).exists(),label
    summary=dict(accepted=len(accepted),excluded=len(excluded),original_bodies_unchanged=True,
        null_input_domain_host_checks=4,boolean_input_domain_host_checks=6,
        rotated_memory_input_checks=12,
        selected_windows=3,selected_fields=11,view_extent_rejections=1,
        private_scalar_configuration_checks=1,private_configuration_exclusions=3,
        atomic_slot_host_checks=128,kvm_execution_claim=False)
    summary['fixed_address_identity_host_checks']=3
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))
if __name__=='__main__':main()
