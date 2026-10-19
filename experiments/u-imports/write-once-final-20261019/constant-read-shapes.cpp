// Nonmutating source lookup matching. Compile against each frozen header set.
#ifndef EBPFOS_TABLE_SOURCE
#define EBPFOS_TABLE_SOURCE "../../../tools/componentizer/idioms/constant_table_loads.cpp"
#endif
#include EBPFOS_TABLE_SOURCE
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char**argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m){d.print(argv[0],errs());return 1;}
 json::Array rows;unsigned slot=0,matched=0;
 for(auto&f:*m)for(auto&i:instructions(f))if(auto*l=dyn_cast<LoadInst>(&i)) {
  auto*g=dyn_cast<GlobalVariable>(getUnderlyingObject(l->getPointerOperand()));
  if(!g||!g->isConstant()||ebpfos::isProgramStorage(*g))continue;
  bool match=bool(table(*l,m->getDataLayout()));if(!match)match=bool(storageTable(*l,m->getDataLayout()));if(!match)match=bool(fieldTable(*l));
  ++slot;matched+=match;rows.push_back(json::Object{{"slot",slot},{"function",f.getName().str()},{"global",g->getName().str()},{"matched",match}});
 }
 outs()<<json::Value(json::Object{{"constant_loads",slot},{"matches",matched},{"loads",std::move(rows)},{"transformed",0}})<<'\n';
}
