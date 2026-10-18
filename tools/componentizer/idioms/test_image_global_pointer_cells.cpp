// SPDX-License-Identifier: GPL-2.0-only
#include "image_global_pointer_cells.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ValueSymbolTable.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
struct Case {
 const char *name,*initializer,*body;
 bool expected;
 const char *reason;
 const char *linkage="internal";
 bool complete=false;
 int assemblyProof=-1;
 const char *moduleAssembly="";
 bool dismissUnknown=false;
 const char *triple="";
};
int main() {
 std::vector<Case> cases={
  {"immutable","ptr @first","",true,"all_stored_object_addresses_nonzero"},
  {"two_targets","ptr @first","store ptr @second,ptr @cell",true,"all_stored_object_addresses_nonzero"},
  {"subobject","ptr getelementptr (%pair,ptr @first,i64 0,i32 1)","",true,"all_stored_object_addresses_nonzero"},
  {"negative_cancellation","ptr @first","%p=getelementptr i8,ptr @first,i64 8\n%q=getelementptr i8,ptr %p,i64 -8\nstore ptr %q,ptr @cell",true,"all_stored_object_addresses_nonzero"},
  {"selected_targets","ptr @first","%p=select i1 %condition,ptr @first,ptr @second\nstore ptr %p,ptr @cell",true,"all_stored_object_addresses_nonzero"},
  {"phase_payload_null","ptr @construction","",true,"all_stored_object_addresses_nonzero"},
  {"null_initializer","ptr null","store ptr @first,ptr @cell",false,"unproved_stored_address"},
  {"null_store","ptr @first","store ptr null,ptr @cell",false,"unproved_stored_address"},
  {"conditional_null","ptr @first","%p=select i1 %condition,ptr @first,ptr null\nstore ptr %p,ptr @cell",false,"unproved_stored_address"},
  {"unknown_value","ptr @first","store ptr %argument,ptr @cell",false,"unproved_stored_address"},
  {"numeric_value","ptr @first","store ptr inttoptr (i64 17 to ptr),ptr @cell",false,"unproved_stored_address"},
  {"undefined_value","ptr undef","",false,"unproved_stored_address"},
  {"poison_value","ptr poison","",false,"unproved_stored_address"},
  {"weak_target","ptr @weak","",false,"unproved_stored_address"},
  {"external_target","ptr @external","",false,"unproved_stored_address"},
  {"available_target","ptr @available","",false,"unproved_stored_address"},
  {"one_past","ptr getelementptr (%pair,ptr @first,i64 1)","",false,"unproved_stored_address"},
  {"negative_target","ptr getelementptr (i8,ptr @first,i64 -1)","",false,"unproved_stored_address"},
  {"wrapped_stride","ptr getelementptr (i64,ptr @second,i64 2305843009213693952)","",false,"unproved_stored_address"},
  {"public","ptr @first","",false,"open_storage","dso_local",true},
  {"hidden_partial_image","ptr @first","",false,"open_storage","hidden"},
  {"hidden_complete_image","ptr @first","",true,"all_stored_object_addresses_nonzero","hidden",true},
  {"weak_cell","ptr @first","",false,"open_storage","weak"},
  {"available_cell","ptr @first","",false,"open_storage","available_externally hidden",true},
  {"escaped","ptr @first","store ptr @cell,ptr @escaped",false,"escaped_or_nonordinary_access"},
  {"address_observed","ptr @first","%bits=ptrtoint ptr @cell to i64",false,"escaped_or_nonordinary_access"},
  {"partial","ptr @first","store i32 0,ptr @cell",false,"escaped_or_nonordinary_access"},
  {"integer_cell_store","ptr @first","store i64 0,ptr @cell",false,"escaped_or_nonordinary_access"},
  {"volatile_read","ptr @first","%v=load volatile ptr,ptr @cell",false,"escaped_or_nonordinary_access"},
  {"atomic_read","ptr @first","%v=load atomic ptr,ptr @cell seq_cst,align 8",false,"escaped_or_nonordinary_access"},
  {"volatile_store","ptr @first","store volatile ptr @second,ptr @cell",false,"escaped_or_nonordinary_access"},
  {"atomic_store","ptr @first","store atomic ptr @second,ptr @cell seq_cst,align 8",false,"escaped_or_nonordinary_access"},
  {"precise_disjoint","ptr @first","store i64 0,ptr @second",true,"all_stored_object_addresses_nonzero"},
  {"bounded_bulk","ptr @first","call void @llvm.memset.p0.i64(ptr @first,i8 0,i64 16,i1 false)",true,"all_stored_object_addresses_nonzero"},
  {"unknown_bulk","ptr @first","call void @llvm.memset.p0.i64(ptr @first,i8 0,i64 %count,i1 false)",false,"unresolved_writer"},
  {"overflow_bulk","ptr @first","call void @llvm.memset.p0.i64(ptr @first,i8 0,i64 18446744073709551615,i1 false)",false,"unresolved_writer"},
  {"out_of_object_write","ptr @first","%p=getelementptr i8,ptr @second,i64 8\nstore i64 0,ptr %p",false,"unresolved_writer"},
  {"wrapped_store","ptr @first","%p=getelementptr i64,ptr @second,i64 2305843009213693952\nstore i64 0,ptr %p",false,"unresolved_writer"},
  {"unknown_store","ptr @first","store ptr null,ptr %argument",false,"unresolved_writer"},
  {"absolute_store","ptr @first","store i64 0,ptr inttoptr (i64 4096 to ptr)",false,"unresolved_writer"},
  {"absolute_not_waived","ptr @first","store i64 0,ptr inttoptr (i64 4096 to ptr)",false,"unresolved_writer","internal",false,-1,"",true},
  {"external_readnone","ptr @first","call void @opaque(ptr @first)",false,"unresolved_writer"},
  {"external_readonly","ptr @first","call void @observe(ptr @first)",false,"unresolved_writer"},
  {"external_not_waived","ptr @first","call void @opaque(ptr @first)",false,"unresolved_writer","internal",false,-1,"",true},
  {"indirect_readnone","ptr @first","call void %function(ptr @first) memory(none)",false,"unresolved_writer"},
  {"known_intrinsic","ptr @first","%n=call i64 @llvm.ctpop.i64(i64 %count)",true,"all_stored_object_addresses_nonzero"},
  {"defined_callee","ptr @first","call void @write_other()",true,"all_stored_object_addresses_nonzero"},
  {"fixed_alias","ptr @first","call void @fixed_alias()",true,"all_stored_object_addresses_nonzero"},
  {"fixed_alias_chain","ptr @first","call void @fixed_chain()",true,"all_stored_object_addresses_nonzero"},
  {"weak_odr_alias","ptr @first","call void @weak_odr_alias()",true,"all_stored_object_addresses_nonzero"},
  {"weak_alias","ptr @first","call void @weak_alias()",false,"unresolved_writer"},
  {"weak_alias_memory_none","ptr @first","call void @weak_alias() memory(none)",false,"unresolved_writer"},
  {"weak_alias_memory_read","ptr @first","call void @weak_alias() memory(read)",false,"unresolved_writer"},
  {"empty_barrier","ptr @first","call void asm sideeffect \"\",\"~{memory}\"()",true,"all_stored_object_addresses_nonzero"},
  {"empty_operand_escape","ptr @first","call void asm sideeffect \"\",\"r\"(ptr @cell)",false,"escaped_or_nonordinary_access"},
  {"machine_without_clobber","ptr @first","call void asm sideeffect \"nop\",\"\"() memory(none)",false,"open_machine_effect"},
  {"unrelated_machine_proof","ptr @first","call void asm sideeffect \"nop\",\"\"() memory(none)",true,"all_stored_object_addresses_nonzero","internal",false,0},
  {"literal_module_reference","ptr @first","",false,"open_machine_effect","internal",false,1,"module asm \".quad cell\""},
  {"unresolved_module_effect","ptr @first","",false,"open_machine_effect","internal",false,-1,"module asm \".byte 255\""},
  {"unrelated_volatile_read","ptr @first","%other=load volatile i64,ptr @second",true,"all_stored_object_addresses_nonzero"},
  {"unrelated_atomic_read","ptr @first","%other=load atomic i64,ptr @second seq_cst,align 8",true,"all_stored_object_addresses_nonzero"},
  {"fence_only","ptr @first","fence seq_cst",true,"all_stored_object_addresses_nonzero"},
  {"decoded_x86_register","ptr @first","call void asm sideeffect \"movq %rax,%rbx\",\"~{memory}\"()",true,"all_stored_object_addresses_nonzero","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"decoded_x86_read","ptr @first","call void asm sideeffect \"movq (%rax),%rbx\",\"~{memory}\"()",true,"all_stored_object_addresses_nonzero","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"symbolic_x86_read","ptr @first","call void asm sideeffect \"movq cell(%rip),%rax\",\"~{rax},~{memory}\"()",true,"all_stored_object_addresses_nonzero","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"symbolic_x86_store","ptr @first","call void asm sideeffect \"movq %rax,cell(%rip)\",\"\"() memory(none)",false,"open_machine_effect","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"symbolic_other_store","ptr @first","call void asm sideeffect \"movq %rax,second(%rip)\",\"\"() memory(none)",false,"open_machine_effect","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"symbolic_operand_escape","ptr @first","call void asm sideeffect \"movq cell(%rip),%rax\",\"r,~{rax},~{memory}\"(ptr @cell)",false,"escaped_or_nonordinary_access","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"decoded_x86_store","ptr @first","call void asm sideeffect \"movq %rbx,(%rax)\",\"\"() memory(none)",false,"open_machine_effect","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"decoded_x86_call","ptr @first","call void asm sideeffect \"callq writer\",\"\"() memory(none)",false,"open_machine_effect","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"decoded_x86_escape","ptr @first","call void asm sideeffect \"\",\"r\"(ptr @cell)",false,"escaped_or_nonordinary_access","internal",false,-1,"",false,"x86_64-pc-linux-gnu"},
  {"empty_unknown_bundle","ptr @first","call void asm sideeffect \"\",\"\"() [ \"unknown.writer\"(ptr @second) ]",false,"open_machine_effect"},
 };
 unsigned failures=0;
 for(const auto &test:cases) {
  std::string source="target triple=\"";source+=test.triple;source+="\"\n";
  source+="target datalayout=\"e-m:e-p:64:64-i64:64-n8:16:32:64-S128\"\n%pair=type {ptr,ptr}\n"
   "@first=internal global %pair zeroinitializer\n@second=internal global i64 0\n@construction=internal global %pair zeroinitializer\n"
   "@weak=weak global i64 0\n@external=external global i64\n@available=available_externally global i64 0\n"
   "@escaped=internal global ptr null\n@cell=";
  source+=test.linkage;source+=" global ";source+=test.initializer;source+="\n";
  source+=test.moduleAssembly;source+="\ndeclare void @opaque(ptr) memory(none)\ndeclare void @observe(ptr) memory(read)\n"
   "declare void @llvm.memset.p0.i64(ptr,i8,i64,i1)\ndeclare i64 @llvm.ctpop.i64(i64)\n"
   "define internal void @write_other(){store i64 7,ptr @second\nret void}\n"
   "@fixed_alias=alias void(),ptr @write_other\n"
   "@fixed_chain=alias void(),ptr @fixed_alias\n"
   "@weak_odr_alias=weak_odr alias void(),ptr @write_other\n"
   "@weak_alias=weak alias void(),ptr @write_other\n"
   "define void @probe(ptr %argument,ptr %function,i1 %condition,i64 %count){\n";
  source+=test.body;source+="\n%read=load ptr,ptr @cell\nret void\n}\n";
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseAssemblyString(source,diagnostic,context);
  if(!module || verifyModule(*module,&errs())){if(!module)diagnostic.print("cells",errs());return 2;}
  std::string before,after;raw_string_ostream original(before),current(after);module->print(original,nullptr);original.flush();
  ebpfos::ImageGlobalCellOptions options;options.completeImage=test.complete;
  if(test.assemblyProof>=0)options.assemblyOpen=[&](const GlobalVariable &){return test.assemblyProof!=0;};
  if(test.dismissUnknown)options.mayModify=[](const Instruction &,const GlobalVariable &){return false;};
  auto result=ebpfos::collectImageGlobalPointerCells(*module,options);
  const ebpfos::ImageGlobalPointerCell *cell=nullptr;
  for(const auto &fact:result.cells)if(fact.cell->getName()=="cell")cell=&fact;
  module->print(current,nullptr);current.flush();
  auto *read=cast<LoadInst>(module->getFunction("probe")->getValueSymbolTable()->lookup("read"));
  bool pass=cell && cell->inferred==test.expected && cell->reason==test.reason &&
      ebpfos::globalCellNonnullAt(*read,result)==test.expected && before==after;
  outs()<<test.name<<","<<(cell&&cell->inferred)<<","<<(cell?cell->reason:"missing")<<","<<pass<<"\n";failures+=!pass;
 }
 // Consume the cell fact through the same argument inference used by the
 // compiler. All writers determine both loads, independent of local ordering;
 // a later NULL writer invalidates and removes the prior inferred contract.
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseAssemblyString(R"(
 target datalayout="e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
 @first=internal global i64 0
 @second=internal global i64 0
 @cell=internal global ptr @first
 define internal i64 @reader(ptr %value) {
   %word=load i64,ptr %value
   ret i64 %word
 }
 define void @caller() {
   %before=load ptr,ptr @cell
   %old=call i64 @reader(ptr %before)
   store ptr @second,ptr @cell
   %after=load ptr,ptr @cell
   %new=call i64 @reader(ptr %after)
   ret void
 }
 )",diagnostic,context);
 if(!module || verifyModule(*module,&errs())){if(!module)diagnostic.print("cells",errs());return 2;}
 auto *reader=module->getFunction("reader"),*caller=module->getFunction("caller");
 auto *before=cast<LoadInst>(caller->getValueSymbolTable()->lookup("before"));
 auto *after=cast<LoadInst>(caller->getValueSymbolTable()->lookup("after"));
 auto facts=ebpfos::collectImageGlobalPointerCells(*module);
 ebpfos::ImageNonnullOptions options;
 options.nonnullGlobalLoad=[&](const LoadInst &load){return ebpfos::globalCellNonnullAt(load,facts);};
 unsigned integrated=0;
 auto check=[&](StringRef name,bool pass){
   outs()<<name<<",0,integration,"<<pass<<"\n";failures+=!pass;++integrated;
 };
 auto executable=[&](){
   std::string result;raw_string_ostream out(result);
   for(Function &function:*module)for(Instruction &instruction:instructions(function))instruction.print(out);
   return result;
 };
 auto original=executable();
 ebpfos::inferImageNonnullArguments(*module,options);
 check("all_writers_before",ebpfos::globalCellNonnullAt(*before,facts));
 check("all_writers_after",ebpfos::globalCellNonnullAt(*after,facts));
 check("cell_reader_inferred",reader->getAttributes().hasParamAttr(0,ebpfos::InferredNonnullAttribute));
 check("no_optimizer_nonnull_initial",!reader->getArg(0)->hasAttribute(Attribute::NonNull));
 check("source_instructions_unchanged",original==executable());
 for(Instruction &instruction:instructions(caller))if(auto *store=dyn_cast<StoreInst>(&instruction))
   store->setOperand(0,ConstantPointerNull::get(cast<PointerType>(store->getValueOperand()->getType())));
 facts=ebpfos::collectImageGlobalPointerCells(*module);
 ebpfos::inferImageNonnullArguments(*module,options);
 check("null_writer_before",!ebpfos::globalCellNonnullAt(*before,facts));
 check("null_writer_after",!ebpfos::globalCellNonnullAt(*after,facts));
 check("old_reader_fact_removed",!reader->getAttributes().hasParamAttr(0,ebpfos::InferredNonnullAttribute));
 check("no_optimizer_nonnull_reanalysis",!reader->getArg(0)->hasAttribute(Attribute::NonNull));
 outs()<<"cases="<<cases.size()<<" integrated="<<integrated<<" failures="<<failures<<" read_promotions=0\n";return failures?1:0;
}
