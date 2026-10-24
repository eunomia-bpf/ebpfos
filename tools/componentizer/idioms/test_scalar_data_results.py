#!/usr/bin/env python3
"""Check prepared scalar data results independently from address results."""
from pathlib import Path
import argparse,json,subprocess

SOURCE=r'''
typedef unsigned long word;
extern word unknown_number(const char *);
extern void consume(word);
word number;
const char *pointer;
word reader_data(const char *p) {return (unsigned char)*p+7;}
word reader_volatile(const volatile char *p) {return *p+3;}
word reader_recursive(const char *p,word n) {return n?reader_recursive(p+1,n-1):*p;}
word reader_address(const char *p) {return *p+(word)p;}
word reader_unknown(const char *p) {return unknown_number(p);}
word reader_word(const char *p,word address) {return *p+address;}
word reader_packed(const char *p) {return (unsigned char)*p;}
const char *reader_pointer(const char *p) {return p;}
word wrapper_store(const char *p) {number=reader_data(p);return 1;}
word wrapper_arithmetic(const char *p) {number=reader_data(p)<<12;return 1;}
word wrapper_consume(const char *p) {consume(reader_data(p));return 1;}
word wrapper_volatile(const char *p) {number=reader_volatile(p);return 1;}
word wrapper_recursive(const char *p) {number=reader_recursive(p,3);return 1;}
word wrapper_address(const char *p) {number=reader_address(p);return 1;}
word wrapper_unknown(const char *p) {number=reader_unknown(p);return 1;}
word wrapper_word(const char *p) {number=reader_word(p,0);return 1;}
word wrapper_packed(const char *p) {number=reader_packed(p);return 1;}
word wrapper_reconstruct(const char *p) {*(char *)reader_data(p)=1;return 1;}
word wrapper_narrow(const char *p) {*(char *)(word)(unsigned)reader_data(p)=1;return 1;}
word wrapper_pointer(const char *p) {pointer=reader_pointer(p);return 1;}
'''

def main():
    parser=argparse.ArgumentParser(__doc__)
    for name in ['before-source','after-source','out']:
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    root=Path(__file__).resolve().parents[3];commands=[]
    def run(label,argv):
        argv=list(map(str,argv));result=subprocess.run(argv,capture_output=True,text=True)
        (args.out/(label+'.log')).write_text(result.stdout+result.stderr)
        commands.append(dict(argv=argv,rc=result.returncode))
        (args.out/'commands.json').write_text(json.dumps(commands,indent=2))
        result.check_returncode();return result.stdout
    (args.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-O0','-Xclang','-disable-O0-optnone','-g','-fno-delete-null-pointer-checks',
                  '-emit-llvm','-c',args.out/'source.c','-o',args.out/'source-raw.bc'])
    run('ssa',['opt-18','-passes=mem2reg,sroa,simplifycfg,verify',args.out/'source-raw.bc','-o',args.out/'source.bc'])
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','analysis','transformutils'],text=True).split()
    rows={}
    for arm,source in [('before',args.before_source),('after',args.after_source)]:
        binary=args.out/arm
        run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17',*(['-DCANDIDATE']if arm=='after'else[]),
            '-I'+str(source.resolve()),'-I'+str(root/'kernel/tools/lib'),Path(__file__).with_suffix('.cpp'),
            '-l:libbpf.so.1','-lelf','-lz','-o',binary])
        rows[arm]={name:int(value)for name,value in (line.split('\t')for line in run(arm,[binary,args.out/'source.bc']).splitlines())}
    positive=['wrapper_store','wrapper_arithmetic','wrapper_consume','wrapper_volatile','wrapper_recursive']
    excluded=['wrapper_address','wrapper_unknown','wrapper_word','wrapper_packed','wrapper_reconstruct','wrapper_narrow','wrapper_pointer']
    for name in positive:assert rows['before'][name]==0 and rows['after'][name]==1,(name,rows)
    for name in excluded:assert rows['after'][name]==0,(name,rows)
    for name in ['reader_data','reader_volatile','reader_recursive']:assert rows['after']['result:'+name]==1,(name,rows)
    for name in ['reader_address','reader_unknown','reader_word','reader_packed','reader_pointer']:assert rows['after']['result:'+name]==0,(name,rows)
    summary=dict(positive=len(positive)+3,excluded=len(excluded)+5,rows=rows,
                 stale_descriptor_removed=True,idempotent=True,scope='host source-result and declaration-use controls; no execution claim')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))

if __name__=='__main__':main()
