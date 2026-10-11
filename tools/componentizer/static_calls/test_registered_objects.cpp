// SPDX-License-Identifier: GPL-2.0-only
#include "registered_objects.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module)return 2;
  auto observe=[&](StringRef name,ebpfos::RegisteredObjectTables &tables,unsigned count,bool complete) {
    unsigned seen=0;
    for(auto &block:*module->getFunction(name))for(auto &instruction:block)
      if(auto *load=dyn_cast<LoadInst>(&instruction))if(load->getType()->isPointerTy()) {
        auto values=tables.values(load);
        if(!count) {if(values)return false;}
        else {
          if(!values || values->objects.size()!=count || values->complete!=complete)return false;
          std::set<std::string> names;
          for(auto *value:values->objects) {
            auto *object=dyn_cast<GlobalVariable>(value->stripPointerCastsAndAliases());
            if(!object)return false;
            names.insert(object->getName().str());
          }
          if(count==2 && names!=std::set<std::string>{"alpha","beta"})return false;
          if(count==1 && names!=std::set<std::string>{"alpha"})return false;
        }
        ++seen;
      }
    return seen>0;
  };
  ebpfos::RegisteredObjectTables tables(*module,argv[2]);
  if(tables.tables.size()!=1 || !observe("probe",tables,2,true) ||
     !observe("first",tables,1,true) || !observe("unchecked",tables,0,false))return 1;
  // A symbol reference in module assembly is not an LLVM global use.
  module->appendModuleInlineAsm(".text\nwrite_registration:\nmovabsq $beta, %rax\nmovq %rax, entry_a(%rip)\nret\n");
  ebpfos::RegisteredObjectTables assemblyTable(*module,argv[2]);
  if(!observe("first",assemblyTable,1,false)) {
    errs()<<"Module assembly writer incorrectly closed registration storage\n";return 1;
  }
  module->setModuleInlineAsm("");
  auto *first=module->getFunction("first");LoadInst *read=nullptr;
  for(auto &block:*first)for(auto &instruction:block)if(auto *load=dyn_cast<LoadInst>(&instruction))read=load;
  read->setVolatile(true);ebpfos::RegisteredObjectTables volatileTable(*module,argv[2]);
  if(!observe("first",volatileTable,0,false) || !observe("probe",volatileTable,2,false))return 1;
  read->setVolatile(false);
  IRBuilder<> build(context);
  auto *writer=Function::Create(FunctionType::get(build.getVoidTy(),false),GlobalValue::InternalLinkage,"write_table",*module);
  build.SetInsertPoint(BasicBlock::Create(context,"entry",writer));
  auto *write=build.CreateStore(module->getNamedGlobal("alpha"),module->getNamedGlobal("boundary"));build.CreateRetVoid();
  ebpfos::RegisteredObjectTables mutableTable(*module,argv[2]);
  if(!observe("probe",mutableTable,2,false))return 1;
  write->eraseFromParent();
  // An ordinary address consumer retains the escape obligation.
  auto *consumer=Function::Create(FunctionType::get(build.getVoidTy(),{build.getPtrTy()},false),GlobalValue::ExternalLinkage,"consume_address",*module);
  build.SetInsertPoint(writer->getEntryBlock().getTerminator());
  auto *call=build.CreateCall(consumer,{module->getNamedGlobal("boundary")});
  ebpfos::RegisteredObjectTables escapedTable(*module,argv[2]);
  if(!observe("probe",escapedTable,2,false))return 1;
  call->eraseFromParent();
  auto *assembly=InlineAsm::get(FunctionType::get(build.getVoidTy(),{build.getPtrTy()},false),
    "movq $0, entry_a(%rip)","r,~{memory}",true);
  auto *assemblyWrite=build.CreateCall(assembly,{module->getNamedGlobal("beta")});
  ebpfos::RegisteredObjectTables symbolicInlineTable(*module,argv[2]);
  if(!observe("first",symbolicInlineTable,1,false))return 1;
  assemblyWrite->eraseFromParent();
  auto *slot=module->getNamedGlobal("entry_b");auto *initializer=slot->getInitializer();slot->setInitializer(nullptr);
  ebpfos::RegisteredObjectTables missingTable(*module,argv[2]);
  if(!observe("probe",missingTable,0,false))return 1;
  slot->setInitializer(initializer);
  for(auto &block:*module->getFunction("probe"))for(auto &instruction:block)
    if(auto *step=dyn_cast<GetElementPtrInst>(&instruction);step && isa<PHINode>(step->getPointerOperand())) {
      auto *index=step->getOperand(1);step->setOperand(1,build.getInt64(2));
      ebpfos::RegisteredObjectTables wrongStride(*module,argv[2]);
      if(!observe("probe",wrongStride,0,false))return 1;
      step->setOperand(1,index);
    }
  if(verifyModule(*module,&errs()))return 1;
  auto lazy=getLazyIRFileModule(argv[1],diagnostic,context,true);if(!lazy)return 2;
  if(auto error=lazy->materializeMetadata()){consumeError(std::move(error));return 2;}
  if(auto error=lazy->getFunction("probe")->materialize()){consumeError(std::move(error));return 2;}
  ebpfos::RegisteredObjectTables unreadTable(*lazy,argv[2]);
  for(auto &block:*lazy->getFunction("probe"))for(auto &instruction:block)
    if(auto *load=dyn_cast<LoadInst>(&instruction);load && load->getType()->isPointerTy()) {
      auto values=unreadTable.values(load);if(!values || values->complete)return 1;
    }
  outs()<<"Linker object registrations: exact source slots and guarded cursors retained; unchecked, volatile, mutable, escaped, missing, assembly and changed-stride inputs remain uncertain: pass\n";
}
