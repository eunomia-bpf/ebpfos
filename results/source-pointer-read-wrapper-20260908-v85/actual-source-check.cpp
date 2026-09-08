#define main existing_main
#include "ebpfos_pointer_provenance_pass.cpp"
#undef main
int main(int argc,char **argv) {
 LLVMContextRef c=LLVMContextCreate(); LLVMMemoryBufferRef b=nullptr; LLVMModuleRef m=nullptr; char *e=nullptr;
 if(LLVMCreateMemoryBufferWithContentsOfFile(argv[1],&b,&e)||LLVMParseIRInContext(c,b,&m,&e)) return 2;
 unsigned calls=0,global_calls=0; std::vector<LLVMValueRef> roots;
 for(auto f=LLVMGetFirstFunction(m);f;f=LLVMGetNextFunction(f))
  for(auto bb=LLVMGetFirstBasicBlock(f);bb;bb=LLVMGetNextBasicBlock(bb))
   for(auto i=LLVMGetFirstInstruction(bb);i;i=LLVMGetNextInstruction(i)) {
    if(!LLVMIsACallInst(i)||LLVMGetNumArgOperands(i)!=1||LLVMGetTypeKind(LLVMTypeOf(i))!=12) continue;
    auto arg=LLVMGetArgOperand(i,0);
    if(!source_pointer_storage::exact_pointer_read(i,arg,LLVMTypeOf(i))) continue;
    ++calls; if(LLVMIsAGlobalVariable(arg)) {++global_calls; source_pointer_storage::add(roots,arg);}
   }
 std::cout << "exact_read_calls="<<calls<<" global_slot_calls="<<global_calls<<" unique_global_slots="<<roots.size()<<"\n";
 for(auto r:roots) std::cout<<name(r)<<"\n";
 std::cout<<"storage_loads_materialized="<<lower_source_pointer_storage(c,m)<<"\n";
}
