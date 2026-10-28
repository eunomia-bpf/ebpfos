"""One native-export composition family; host results are diagnostics only."""

import argparse,json,re,subprocess

from pathlib import Path

def run(label,argv,expected=0):
    argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,text=True)
    (w/(label+'.log')).write_text(r.stdout+r.stderr)
    (w/(label+'.json')).write_text(json.dumps({'argv':argv,'rc':r.returncode}))
    assert r.returncode==expected,(label,r.returncode,r.stderr)
    return r.stdout

source=r'''
#include <stdint.h>
#ifndef STATE_TYPE
#define STATE_TYPE volatile uint64_t
#endif
static STATE_TYPE state;
extern uint64_t external_mix(uint64_t);
extern volatile uint64_t external_state;
uint64_t external_oracle(uint64_t n) { external_state=n;return external_mix(n)+external_state; }
static volatile uint64_t *volatile linked=&state;
uint64_t linked_oracle(void) { return *linked; }
#ifdef PROVIDERS
__asm__(".pushsection .discard.native_replay,\"a\"\n.byte 0\n.popsection");
const char *extra_pool(void) { return "unrelated producer literal"; }
#endif
uint64_t literal_oracle(uint64_t n) { return (unsigned char)"shared native literal"[n%20]; }
struct packet { uint64_t a,b,c,d,e,f; };
struct pair { uint64_t a,b; };
static uint64_t target(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f) {
  state++; return (a+b*3)^(c+d*7)^(e+f*11);
}
uint64_t oracle(struct packet *p) { return target(p->a,p->b,p->c,p->d,p->e,p->f); }
uint64_t read_state(void) { return state; }
void reset_state(void) { state=0; }
#ifdef PROVIDERS
uint64_t export_packet(struct packet *p) { return target(p->a,p->b,p->c,p->d,p->e,p->f); }
struct pair export_pair(struct packet *p) {
  uint64_t v=target(p->a,p->b,p->c,p->d,p->e,p->f);
  return (struct pair){v,v^0x123456789abcdefULL};
}
uint64_t export_state(void) { return state; }
void export_write(uint64_t n) { state=n; }
uint64_t export_literal(uint64_t n) { return (unsigned char)"shared native literal"[n%20]; }
uint64_t export_linked(void) { return *linked; }
uint64_t export_external(uint64_t n) { external_state=n;return external_mix(n)+external_state; }
#endif
'''

driver=r'''
#include <stdint.h>
#include <stdio.h>
struct packet { uint64_t a,b,c,d,e,f; };
struct pair { uint64_t a,b; };
extern uint64_t oracle(struct packet *),export_packet(struct packet *),read_state(void),export_state(void);
extern uint64_t literal_oracle(uint64_t),export_literal(uint64_t);
extern uint64_t external_oracle(uint64_t),export_external(uint64_t);
extern void export_write(uint64_t);
extern struct pair export_pair(struct packet *);
extern void reset_state(void);
int main(void) {
 uint64_t random=0xf123456789abcdefULL,digest=0;
 for(unsigned i=0;i<32768;i++) {
  struct packet p;uint64_t *v=(uint64_t *)&p;
  for(unsigned j=0;j<6;j++){random^=random<<13;random^=random>>7;random^=random<<17;v[j]=random;}
  reset_state();export_write(0);if(read_state()!=0)return 5;
  if(literal_oracle(random)!=export_literal(random))return 6;
  if(external_oracle(random)!=export_external(random))return 7;
  uint64_t expected=oracle(&p);
  if(read_state()!=1 || export_state()!=1)return 1;
  if(export_packet(&p)!=expected || read_state()!=2 || export_state()!=2)return 2;
  struct pair actual=export_pair(&p);
  if(actual.a!=expected || actual.b!=(expected^0x123456789abcdefULL) || read_state()!=3 || export_state()!=3)return 3;
  digest^=actual.a+actual.b;
 }
 printf("cases=32768 differences=0 single_state=1 digest=%llu\n",(unsigned long long)digest);return 0;
}
'''

controls=[{'control':'different-owning-unit','refused':1},{'control':'different-source-definition','refused':1}]

def control(label,base,provider,names='exported\n'):
    directory=w/label;directory.mkdir(exist_ok=True)
    common='target triple = "x86_64-pc-linux-gnu"\n'
    (directory/'base.ll').write_text(common+base)
    (directory/'provider.ll').write_text(common+provider)
    (directory/'names').write_text(names)
    result=json.loads(run(label,[a.tool,directory/'base.ll',directory/'provider.ll',directory/'names',directory/'out.bc'],1))
    assert result['imported']==0 and result['refused'] and not (directory/'out.bc').exists()
    controls.append({'control':label,'refused':len(result['refused'])})

target='define internal fastcc i64 @target(i64 %v) { ret i64 %v }\n'

export='define i64 @exported(i64 %v) { %r=call fastcc i64 @target(i64 %v)\n ret i64 %r }\n'

outside='declare i64 @outside(i64)\n'

forward='define i64 @exported(i64 %v) { %r=call i64 @outside(i64 %v)\n ret i64 %r }\n'

external_data='@external=external global i64, align 8\n'

read_external='define i64 @exported(i64 %v) { %r=load i64,ptr @external\n ret i64 %r }\n'

def storage_control(label,ir,names='export_state\n'):
    folder=w/label;folder.mkdir(exist_ok=True)
    (folder/'provider.ll').write_text(ir);(folder/'names').write_text(names)
    result=json.loads(run(label,[a.tool,w/'base.bc',folder/'provider.ll',folder/'names',folder/'out.bc'],1))
    assert result['imported']==0 and any('storage' in x['reason'] for x in result['refused'])
    assert not (folder/'out.bc').exists()
    controls.append({'control':label,'refused':len(result['refused'])})

def mutate(pattern,replacement):
    value,count=re.subn(pattern,replacement,provider_ir,count=1);assert count==1,pattern;return value


def main():
    global a, driver, extra, failure, flags, ir, kind, label, new, old, output, p, path, provider_ir, result, w, x
    p=argparse.ArgumentParser(__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--tool',type=Path,required=True)
    a=p.parse_args()
    w=a.out.resolve()
    w.mkdir(parents=True,exist_ok=True)
    (w/'unit.c').write_text(source)
    for label,extra in [('base',[]),('provider',['-DPROVIDERS'])]:
        run('compile-'+label,['clang-18','-O2','-g','-fno-inline','-emit-llvm','-c',*extra,w/'unit.c','-o',w/(label+'.bc')])
    (w/'exports.txt').write_text('export_packet\nexport_pair\nexport_state\nexport_write\nexport_literal\nexport_external\n')
    result=json.loads(run('merge',[a.tool,w/'base.bc',w/'provider.bc',w/'exports.txt',w/'merged.bc']))
    assert result['imported']==6 and result['original_callees']==2 and result['original_storage_allocations']==2 and not result['refused']
    run('verify',['opt-18','-passes=verify','-disable-output',w/'merged.bc'])
    ir=run('disassemble',['llvm-dis-18',w/'merged.bc','-o','-'])
    assert ir.count('@state =')==1 and 'internal fastcc noundef i64 @target(' in ir
    assert '@state.1 =' not in ir and '@target.1(' not in ir
    provider_ir=run('provider-disassemble',['llvm-dis-18',w/'provider.bc','-o','-'])
    for label,old,new in [
            ('different-owning-unit','filename: "'+str(w/'unit.c')+'"','filename: "'+str(w/'other.c')+'"'),
            ('different-source-definition','name: "target",','name: "other_target",')]:
        assert old in provider_ir
        path=w/(label+'.ll');path.write_text(provider_ir.replace(old,new))
        result=json.loads(run(label,[a.tool,w/'base.bc',path,w/'exports.txt',w/(label+'.bc')],1))
        assert result['imported']==0 and any('source definition' in x['reason'] for x in result['refused'])
    (w/'driver.c').write_text(driver)
    (w/'external.c').write_text('#include <stdint.h>\nvolatile uint64_t external_state;\nuint64_t external_mix(uint64_t n) {return (n*17)^(n>>11);}\n')
    run('native-link',['clang-18','-O2','-static',w/'driver.c',w/'external.c',w/'merged.bc','-o',w/'native-merge-family'])
    run('host-diagnostic',[w/'native-merge-family'])
    control('calling-convention',target.replace('fastcc ',''),target+export)
    control('argument-width',target.replace('i64 %v','i32 %v').replace('ret i64','ret i32').replace('fastcc i64','fastcc i32'),target+export)
    control('parameter-contract',target.replace('@target(i64 %v)','@target(i64 noundef %v)'),target+export)
    control('return-contract',target.replace('fastcc i64','fastcc noundef i64'),target+export)
    control('function-effects',target.replace('{ ret','nounwind { ret'),target+export)
    control('missing-body','declare fastcc i64 @target(i64)\n',target+export)
    control('missing-callee','',target+export)
    control('duplicate-provider',target+export,target+export)
    control('data-identity',target,target+'@state=internal global i64 0\ndefine i64 @exported(i64 %v) { %r=load i64,ptr @state\n ret i64 %r }\n')
    control('alias-identity',target,target+'@alias=internal alias i64 (i64),ptr @target\n'+export.replace('@target(i64 %v)','@alias(i64 %v)'))
    control('weak-provider',target,target+export.replace('define i64 @exported','define weak i64 @exported'))
    control('fastcc-provider',target,target+export.replace('define i64 @exported','define fastcc i64 @exported'))
    control('repeated-export',target,target+export,'exported\nexported\n')
    control('unavailable-source-origin',target,target+export)
    control('declaration-only','declare fastcc i64 @target(i64)\n','declare fastcc i64 @target(i64)\n'+export)
    control('assembly-unit-identity',target,'define i64 @exported(i64 %v) { call void asm sideeffect "nop", ""()\n ret i64 %v }\n')
    control('external-parameter-contract',outside.replace('(i64)','(i64 noundef)'),outside+forward)
    control('external-return-contract',outside.replace('declare i64','declare noundef i64'),outside+forward)
    control('external-effects',outside.replace('(i64)','(i64) nounwind'),outside+forward)
    control('external-visibility',outside.replace('declare i64','declare hidden i64'),outside+forward)
    control('external-weak',outside.replace('declare i64','declare extern_weak i64'),outside+forward)
    control('external-assembly-binding','module asm ".set outside, alternative"\n'+outside,outside+forward)
    control('external-complex-assembly-binding','module asm ".set outside, alternative + 4"\n'+outside,outside+forward)
    control('external-weakref-binding','module asm ".weakref outside, alternative"\n'+outside,outside+forward)
    control('external-versioned-binding','module asm ".symver outside, outside@VERSION"\n'+outside,outside+forward)
    control('external-storage-alignment',external_data.replace('align 8','align 4'),external_data+read_external)
    control('external-storage-readonly',external_data.replace('global','constant'),external_data+read_external)
    control('external-storage-weak',external_data.replace('external global','extern_weak global'),external_data+read_external)
    control('external-storage-assembly','module asm ".local external"\n'+external_data,external_data+read_external)
    storage_control('storage-initializer',mutate(r'(@state = [^\n]*?global i64 )0',r'\g<1>1'))
    storage_control('storage-variable-name',provider_ir.replace('!DIGlobalVariable(name: "state",','!DIGlobalVariable(name: "other_state",'))
    storage_control('storage-owning-unit',provider_ir.replace('filename: "'+str(w/'unit.c')+'"','filename: "'+str(w/'other.c')+'"'))
    storage_control('storage-source-line',mutate(r'(!DIGlobalVariable\(name: "state",[^\n]*?line: )\d+',r'\g<1>9999'))
    storage_control('storage-thread-local',mutate(r'(@state = [^\n]*?)global',r'\g<1>thread_local global'))
    storage_control('literal-bytes',provider_ir.replace('c"shared native literal\\00"','c"Shared native literal\\00"'),'export_literal\n')
    storage_control('literal-address-identity',provider_ir.replace('private unnamed_addr constant','private constant'),'export_literal\n')
    storage_control('literal-writable',provider_ir.replace('private unnamed_addr constant','private unnamed_addr global'),'export_literal\n')
    storage_control('storage-relocation',provider_ir,'export_linked\n')
    for label,kind in [('storage-signedness','volatile int64_t'),('storage-qualifier','uint64_t')]:
        output=w/(label+'.bc')
        run('compile-'+label,['clang-18','-O2','-g','-fno-inline','-emit-llvm','-c','-DPROVIDERS','-DSTATE_TYPE='+kind,w/'unit.c','-o',output])
        ir=run('disassemble-'+label,['llvm-dis-18',output,'-o','-'])
        storage_control(label,ir)
    (w/'record-unit.c').write_text(r'''
#include <stdint.h>
#ifndef FIELD
#define FIELD uint64_t
#endif
#ifndef NAME
#define NAME node
#endif
#ifndef MEMBER
#define MEMBER value
#endif
#ifndef QUALIFIER
#define QUALIFIER
#endif
struct NAME { FIELD MEMBER; struct NAME *next; };
static uint64_t record_target(QUALIFIER struct NAME *p) {
 ((struct NAME *)p)->MEMBER+=1;return p->MEMBER;
}
uint64_t record_oracle(struct NAME *p) {return record_target(p);}
#ifdef PROVIDERS
uint64_t record_export(struct NAME *p) {return record_target(p);}
#endif
''')
    (w/'record.names').write_text('record_export\n')
    for label,flags in [('record-base',[]),('record-provider',['-DPROVIDERS']),
            ('record-layout',['-DPROVIDERS','-DFIELD=uint32_t']),
            ('record-name',['-DPROVIDERS','-DNAME=other_node']),
            ('record-field-name',['-DPROVIDERS','-DMEMBER=other_field']),
            ('record-qualifier',['-DPROVIDERS','-DQUALIFIER=const'])]:
        run('compile-'+label,['clang-18','-O2','-g','-fno-inline','-emit-llvm','-c',*flags,w/'record-unit.c','-o',w/(label+'.bc')])
        if label=='record-base':continue
        failure=label!='record-provider'
        result=json.loads(run(label,[a.tool,w/'record-base.bc',w/(label+'.bc'),w/'record.names',w/(label+'-merged.bc')],1 if failure else 0))
        if failure:
            assert result['imported']==0 and any('complete source prototype' in x['reason'] for x in result['refused'])
            controls.append({'control':label,'refused':len(result['refused'])})
        else:assert result['imported']==1 and not result['refused']
    driver=driver.replace('extern void reset_state(void);',r'''
extern void reset_state(void);
struct node { uint64_t value; struct node *next; };
extern uint64_t record_oracle(struct node *),record_export(struct node *);
''').replace('digest^=actual.a+actual.b;',r'''
struct node original={random,0}, transformed={random,0};
original.next=&original;transformed.next=&transformed;
uint64_t pointer_expected=record_oracle(&original),pointer_actual=record_export(&transformed);
if(pointer_expected!=pointer_actual || original.value!=transformed.value || transformed.next!=&transformed)return 4;
digest^=actual.a+actual.b+pointer_actual;
''')
    (w/'driver.c').write_text(driver)
    run('complete-native-link',['clang-18','-O2','-static',w/'driver.c',w/'external.c',w/'merged.bc',w/'record-provider-merged.bc','-o',w/'native-merge-family'])
    run('complete-host-diagnostic',[w/'native-merge-family'])
    (w/'controls.json').write_text(json.dumps(controls,indent=2)+'\n')
    print(f'exports=7 controls={len(controls)} host_diagnostic_only=1')
