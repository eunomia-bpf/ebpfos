// SPDX-License-Identifier: GPL-2.0-only
// Give retained original private C bodies unique linker/BTF names. No call,
// parameter, instruction or type is reconstructed; all owning-unit references
// follow the same LLVM Function value.
#include "../debug_linkage.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4){errs()<<"usage: namespace-private-bodies MEMBER NAME_MAP_TSV OUTPUT_BC\n";return 2;}
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  std::ifstream names(argv[2]);if(!names)return 1;std::string line;json::Array rows;
  while(std::getline(names,line)){
    if(line.empty())continue;auto split=StringRef(line).split('\t');
    if(split.second.empty() || split.second.contains('\t'))return 2;
    auto *body=module->getFunction(split.first);json::Object row{{"original",split.first.str()},{"native_symbol",split.second.str()}};
    auto *scope=body?body->getSubprogram():nullptr;
    bool supported=body && !body->isDeclaration() && body->hasLocalLinkage() && !body->isVarArg() &&
      body->getCallingConv()==CallingConv::C && body->arg_size()<=5 && scope && scope->getType() &&
      scope->getName()==split.first && scope->getType()->getTypeArray().size()==body->arg_size()+1 &&
      !body->hasFnAttribute(Attribute::Naked);
    auto word=[](Type*t){return t->isPointerTy()||(t->isIntegerTy()&&t->getIntegerBitWidth()<=64);};
    if(body){supported &= body->getReturnType()->isVoidTy()||word(body->getReturnType());for(Argument&a:body->args())supported &= word(a.getType());}
    if(!supported){row["status"]="refused";row["reason"]="no private original C body with a complete register prototype";}
    else{
      if(module->getNamedValue(split.second)){errs()<<"native export collision\n";return 1;}
      body->setName(split.second);body->setLinkage(GlobalValue::ExternalLinkage);body->setVisibility(GlobalValue::DefaultVisibility);
      auto *renamed=DISubprogram::getDistinct(context,scope->getScope(),split.second,split.second,
        scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getContainingType(),
        scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags(),
        scope->getSPFlags()&~DISubprogram::SPFlagLocalToUnit,scope->getUnit(),scope->getTemplateParams(),
        scope->getDeclaration(),nullptr,scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName());
      ebpfos::rebaseDebugSubprogram(*body,renamed);
      row["status"]="exported";row["arguments"]=body->arg_size();row["returns_pointer"]=body->getReturnType()->isPointerTy();
    }
    rows.push_back(std::move(row));
  }
  if(verifyModule(*module,&errs()))return 1;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 1;
  WriteBitcodeToFile(*module,out);outs()<<formatv("{0:2}\n",json::Value(std::move(rows)));
}
