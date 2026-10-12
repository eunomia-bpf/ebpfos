// SPDX-License-Identifier: GPL-2.0-only
// Test fixture: reuse the actual emitted GS producer from the selected Linux
// body. No field rights or pointer assumptions are manufactured here.
#include "../../tools/componentizer/plan/koperation_result.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
using namespace llvm;
int main(int argc,char **argv) {
    if(argc!=5)return 2;
    LLVMContext context;SMDiagnostic diagnostic;
    auto fixture=parseIRFile(argv[1],diagnostic,context);
    auto original=parseIRFile(argv[2],diagnostic,context);
    if(!fixture||!original)return 3;
    unsigned id=std::strtoul(argv[3],nullptr,10);CallInst *producer=nullptr,*source=nullptr;
    for(auto &f:*original)for(auto &b:f)for(auto &i:b)
        if(ebpfos::koperationFunction(i)==id) {
            auto *call=dyn_cast<CallInst>(&i);
            if(call&&call->arg_empty()&&call->getType()->isIntegerTy(64))producer=call;
        }
    for(auto &f:*fixture)for(auto &b:f)for(auto &i:b)
        if(auto *call=dyn_cast<CallInst>(&i))
            if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand()))
                if(assembly->getAsmString()=="movq %gs:$1,$0") {
                    if(source)return 4;source=call;
                }
    if(!producer||!source||source->getType()!=producer->getType())return 5;
    auto *replacement=cast<CallInst>(producer->clone());
    replacement->setDebugLoc(source->getDebugLoc());replacement->insertBefore(source);
    source->replaceAllUsesWith(replacement);source->eraseFromParent();
    if(auto *global=fixture->getNamedGlobal("current_task")) {
        if(!global->use_empty())return 6;global->eraseFromParent();
    }
    if(verifyModule(*fixture,&errs()))return 7;
    std::error_code error;raw_fd_ostream output(argv[4],error,sys::fs::OF_None);
    if(error)return 8;WriteBitcodeToFile(*fixture,output);return 0;
}
