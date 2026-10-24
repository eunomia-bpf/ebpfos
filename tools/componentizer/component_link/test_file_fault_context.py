"""The actual cold classifier accepts resolved x86 calls and retained far IDs."""
import argparse,csv,json,subprocess
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
 root=Path(__file__).resolve().parents[3]
 source=(root/'kernel/kernel/ebpfos/file_views.c').read_text()
 predicate=source[source.index('bool ebpfos_file_view_fault_call('):source.index('static const struct btf_kfunc_id_set file_fault_kfuncs')]
 harness=r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <linux/bpf.h>
static bool far_calls;
static struct {unsigned cnt;struct {unsigned id;}pairs[1];} file_fault_ids={1,{{123}}};
static bool bpf_jit_supports_far_kfunc_call(void){return far_calls;}
static int __bpf_call_base(void){return 0;}
static int bpf_ebpfos_file_view_revoke(void){return 1;}
static int other(void){return 2;}
'''+predicate+r'''
int main(void){
 int near=(intptr_t)bpf_ebpfos_file_view_revoke-(intptr_t)__bpf_call_base;
 struct bpf_insn i={.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_KFUNC_CALL,.imm=near};
 struct sample {const char *name;bool far;int imm,off,src,code;bool expected;} rows[]={
  {"resolved_core_address",false,near,0,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,true},
  {"unresolved_id_is_not_address",false,123,0,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,false},
  {"other_core_call",false,(intptr_t)other-(intptr_t)__bpf_call_base,0,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,false},
  {"module_offset",false,near,1,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,false},
  {"helper_encoding",false,near,0,0,BPF_JMP|BPF_CALL,false},
  {"non_call",false,near,0,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_EXIT,false},
  {"retained_far_id",true,123,0,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,true},
  {"other_far_id",true,124,0,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,false},
  {"far_address_is_not_id",true,near,0,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,false},
  {"far_module_offset",true,123,1,BPF_PSEUDO_KFUNC_CALL,BPF_JMP|BPF_CALL,false},
 };
 puts("case,accepted,expected");
 for(unsigned n=0;n<sizeof(rows)/sizeof(rows[0]);++n){
  far_calls=rows[n].far;i.imm=rows[n].imm;i.off=rows[n].off;i.src_reg=rows[n].src;i.code=rows[n].code;
  bool yes=ebpfos_file_view_fault_call(&i);printf("%s,%u,%u\n",rows[n].name,yes,rows[n].expected);
  if(yes!=rows[n].expected)return 1;
 }
 return 0;
}
'''
 code=out/'actual-predicate.c';code.write_text(harness)
 commands=[]
 for cmd in [['cc','-O0','-std=gnu11',code,'-o',out/'check'],[out/'check']]:
  q=subprocess.run(list(map(str,cmd)),capture_output=True,text=True)
  commands.append(dict(argv=list(map(str,cmd)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(out/'commands.json').write_text(json.dumps(commands))
  q.check_returncode()
 (out/'results.csv').write_text(q.stdout)
 print(json.dumps(dict(controls=len(list(csv.DictReader(q.stdout.splitlines()))),kvm_runs=0)))


if __name__=='__main__':main()
