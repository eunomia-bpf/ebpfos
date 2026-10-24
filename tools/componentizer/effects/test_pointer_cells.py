#!/usr/bin/env python3
"""Source pointer-cell identity survives indexed paths and whole-word reads."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

OPAQUE = '''struct opaque;
typedef struct opaque *row[5];
struct rows {row first[3],second[3];};
struct output {struct opaque *value;};
int entry(struct rows *s,struct output *out,unsigned i,unsigned j){out->value=s->first[i][j];return 1;}
'''
MATRIX = OPAQUE.replace('struct opaque;', 'struct opaque {unsigned long value,other;};').replace(
    'typedef struct opaque *row[5];\nstruct rows {row first[3],second[3];};',
    'struct rows {struct opaque *first[3][5],*second[3][5];};')
ATOMIC = '''struct node {unsigned long value,other;};
struct owner {struct node *link,*other;};
int entry(struct owner *p,unsigned long x){struct node *n=__atomic_load_n(&p->link,2);n->value=x&7;return 1;}
'''
ASSEMBLY = '''struct node {unsigned long value,other;};
struct node *current __attribute__((section(".data..percpu")));
__attribute__((noinline)) static struct node *get(void){unsigned long bits;
asm("movq %%gs:%c1,%0":"=r"(bits):"i"(&current));return (struct node *)bits;}
int entry(unsigned long x){get()->value=x&7;return 1;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader','before-reader','host','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    commands,rows,reports = [],[],{}

    def run(label,argv,data=None):
        argv=list(map(str,argv));p=subprocess.run(argv,input=data,capture_output=True,text=True)
        commands.append(dict(label=label,argv=argv,rc=p.returncode,stdout=p.stdout,stderr=p.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        p.check_returncode();return p.stdout

    cases=[
        ('opaque','opaque',OPAQUE,True,True),
        ('opaque-return','opaque',OPAQUE.replace('return 1','return 7'),True,True),
        ('opaque-location','opaque','\n/* moved */\n'+OPAQUE,True,True),
        ('opaque-row','opaque',OPAQUE.replace('first[i][j]','first[i+1][j]'),False,True),
        ('opaque-column','opaque',OPAQUE.replace('first[i][j]','first[i][j+1]'),False,True),
        ('opaque-indices','opaque',OPAQUE.replace('first[i][j]','first[j][i]'),False,True),
        ('opaque-field','opaque',OPAQUE.replace('s->first','s->second'),False,True),
        ('opaque-dimensions','opaque',OPAQUE.replace('row[5]','row[6]'),False,True),
        ('opaque-outside','opaque',OPAQUE.replace('first[i][j]','first[3][j]'),False,False),
        ('opaque-negative','opaque',OPAQUE.replace('first[i][j]','first[i][-1]'),False,False),
        ('opaque-dereference','opaque',OPAQUE.replace('struct opaque;', 'struct opaque;struct concrete {unsigned long value;};').replace('return 1;', '((struct concrete *)out->value)->value=1;return 1;'),False,False),
        ('matrix','matrix',MATRIX,True,True),
        ('matrix-column','matrix',MATRIX.replace('first[i][j]','first[i][j+1]'),False,True),
        ('matrix-row','matrix',MATRIX.replace('first[i][j]','first[i+1][j]'),False,True),
        ('matrix-dimensions','matrix',MATRIX.replace('[3][5]','[3][6]'),False,True),
        ('matrix-unused-layout','matrix',MATRIX.replace('value,other','value,renamed'),False,True),
        ('atomic','atomic',ATOMIC,True,True),
        ('atomic-return','atomic',ATOMIC.replace('return 1','return 7'),True,True),
        ('atomic-location','atomic','\n/* moved */\n'+ATOMIC,True,True),
        ('atomic-narrow','atomic',ATOMIC.replace('x&7','x&3'),True,True),
        ('atomic-wide','atomic',ATOMIC.replace('x&7','x&15'),False,True),
        ('atomic-other-cell','atomic',ATOMIC.replace('&p->link','&p->other'),False,True),
        ('atomic-order','atomic',ATOMIC.replace('&p->link,2','&p->link,0'),False,True),
        ('atomic-other-field','atomic',ATOMIC.replace('n->value=','n->other='),False,True),
        ('atomic-partial','atomic',ATOMIC.replace('__atomic_load_n(&p->link,2)','(struct node *)(unsigned long)__atomic_load_n((unsigned *)&p->link,2)'),False,False),
        ('atomic-integer-cell','atomic',ATOMIC.replace('struct node *link,*other;', 'unsigned long link;struct node *other;').replace('__atomic_load_n(&p->link,2)','(struct node *)__atomic_load_n(&p->link,2)'),False,False),
        ('atomic-adjusted','atomic',ATOMIC.replace('__atomic_load_n(&p->link,2)','(struct node *)((unsigned long)__atomic_load_n(&p->link,2)^8UL)'),False,False),
        ('atomic-annotated-cell','atomic',ATOMIC.replace('struct node *link,*other;', 'struct node *link __attribute__((btf_decl_tag("contract")));struct node *other;'),False,False),
        ('assembly','assembly',ASSEMBLY,True,True),
        ('assembly-return','assembly',ASSEMBLY.replace('return 1','return 7'),True,True),
        ('assembly-location','assembly','\n/* moved */\n'+ASSEMBLY,True,True),
        ('assembly-other-field','assembly',ASSEMBLY.replace('get()->value','get()->other'),False,True),
        ('assembly-other-symbol','assembly',ASSEMBLY.replace('current','other_current'),False,True),
        ('assembly-clobber','assembly',ASSEMBLY.replace(':"i"(&current)', ':"i"(&current):"memory"'),False,True),
        ('assembly-integer-cell','assembly',ASSEMBLY.replace('struct node *current','unsigned long current'),False,False),
        ('assembly-wrong-domain','assembly',ASSEMBLY.replace('.data..percpu','.data'),False,False),
        ('assembly-other-segment','assembly',ASSEMBLY.replace('%%gs','%%fs'),False,False),
        ('assembly-result-adjusted','assembly',ASSEMBLY.replace('movq %%gs:%c1,%0','movq %%gs:%c1,%0;addq $1,%0'),False,False),
        ('assembly-partial','assembly',ASSEMBLY.replace('unsigned long bits','unsigned bits').replace('movq %%gs:%c1,%0','movl %%gs:%c1,%0').replace('(struct node *)bits','(struct node *)(unsigned long)bits'),False,False),
        ('assembly-offset','assembly',ASSEMBLY.replace('%%gs:%c1','%%gs:%c1+8'),False,False),
    ]
    for name,family,source,allowed,complete in cases:
        work=out/name;work.mkdir(exist_ok=True);c=work/'source.c';c.write_text(source)
        run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',c,'-o',work/'frontend.bc'])
        run(name+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',work/'frontend.bc','-o',work/'source.bc'])
        for phase,reader in [('before',args.before_reader),('after',args.reader)]:
            run(name+'-'+phase,[reader.resolve(),'--input',work/'source.bc','--function','entry','--shared-state','--output',work/(phase+'.json')])
        old=json.loads((work/'before.json').read_text());effect=json.loads((work/'after.json').read_text())
        run(name+'-diagnostics',[args.reader.resolve(),'--input',work/'source.bc','--function','entry','--shared-state','--output',work/'observed.json','--memory-diagnostics',work/'memory.json'])
        assert effect==json.loads((work/'observed.json').read_text()),(name,'diagnostics changed effects')
        assert old['definitions']==effect['definitions'],(name,'source graph changed')
        reports.setdefault(family,effect);result=compare(reports[family],effect)
        host=json.loads(run(name+'-host',[args.host.resolve()],json.dumps(dict(old=reports[family],new=effect))))
        own=compare(effect,effect);self_host=json.loads(run(name+'-self-host',[args.host.resolve()],json.dumps(dict(old=effect,new=effect))))
        assert effect['complete']==own['allowed']==self_host['allowed']==complete,(name,effect['unresolved'])
        assert result['allowed']==host['allowed']==allowed,(name,result,host)
        rows.append(dict(case=name,before_complete=int(old['complete']),complete=int(complete),allowed=int(allowed),self_allowed=int(complete),reason=result['reason'],kvm_runs=0))
    with (out/'controls.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows),kvm_runs=0)))


if __name__=='__main__':main()
