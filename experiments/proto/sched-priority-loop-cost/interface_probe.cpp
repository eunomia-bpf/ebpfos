// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=3)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto *b=btf__parse(argv[2],nullptr);if(libbpf_get_error(b))return 4;
 outs()<<"function,retained_IR_present,native_FUNC_BTF_ID\n";for(auto name:{"balance_stop","sched_get_rd","cpupri_find","entity_lag","update_protect_slice"})outs()<<name<<','<<(m->getFunction(name)!=nullptr)<<','<<btf__find_by_name_kind(b,name,BTF_KIND_FUNC)<<'\n';btf__free(b);return 0;
}
