#include "../componentizer/plan/koperation_emitter.h"

#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc,char **argv){
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseIRFile(argv[1],error,context);if(!module)return 1;
 module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 unsigned index=0;bool guest=llvm::StringRef(argv[3])=="guest";
 for(llvm::Function &f:*module){if(f.isDeclaration())continue;
  auto *scope=f.getSubprogram();f.deleteBody();f.setSubprogram(scope);
  f.removeFnAttr(llvm::Attribute::Memory);f.removeFnAttr(llvm::Attribute::NoSync);
  llvm::IRBuilder<> b(llvm::BasicBlock::Create(context,"entry",&f));
  unsigned id=32000+index;uint64_t payload=index==1?(uint64_t(id)<<8)|3:
    index==2?(uint64_t(id)<<24)|0xfedabc:id;
  if(guest)module->getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(
    llvm::MDNode::get(context,{llvm::MDString::get(context,"tzcnt64"),
      llvm::ConstantAsMetadata::get(b.getInt32(id))}));
  llvm::SmallVector<llvm::Value *> args;if(guest)args.push_back(b.getInt64(256));
  auto *value=koperation_data::emitKoperation(b,id,payload,args,64);
  b.CreateRet(b.CreateAdd(value,b.getInt64(32000)));++index;
 }
 std::error_code ec;llvm::raw_fd_ostream output(argv[2],ec);if(ec)return 1;
 module->print(output,nullptr);return 0;
}
