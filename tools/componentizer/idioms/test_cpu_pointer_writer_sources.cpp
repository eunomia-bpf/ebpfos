// SPDX-License-Identifier: GPL-2.0-only
// Source-analysis controls retain the real Linux slot and initializer closure.
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cstring>
using namespace llvm;
int main(int argc,char **argv) {
    if(argc!=4)return 2;
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 3;
    auto *slot=module->getNamedGlobal("current_task");if(!slot)return 4;
    StringRef mode=argv[2];unsigned changed=0;
    for(auto &f:*module)for(auto &instruction:instructions(f)) {
        auto *call=dyn_cast<CallInst>(&instruction);
        auto *assembly=call?dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
        if(!assembly||call->arg_size()!=1||call->getArgOperand(0)!=slot||!call->getType()->isIntegerTy(64))continue;
        std::string text="movq %gs:${1:a}, $0";
        if(mode=="spacing")text="\tmovq\t%gs:${1:a}, $0\n";
        else if(mode=="fs")text="movq %fs:${1:a}, $0";
        else if(mode=="plain")text="movq ${1:a}, $0";
        else if(mode=="narrow")text="movl %gs:${1:a}, ${0:k}";
        else if(mode=="extra")text+="\nxorq $0,$0";
        else if(mode=="offset")text="movq %gs:8+${1:a}, $0";
        else if(mode=="lea")text="leaq %gs:${1:a}, $0";
        std::string constraints="=r,i,~{dirflag},~{fpsr},~{flags}";
        if(mode=="memory_clobber")constraints+=",~{memory}";
        if(mode=="unknown_clobber")constraints+=",~{rax}";
        if(mode=="uninitialized")slot->setInitializer(nullptr);
        if(mode=="shifted_operand")call->setArgOperand(0,ConstantExpr::getGetElementPtr(
            Type::getInt8Ty(context),slot,ConstantInt::get(Type::getInt64Ty(context),8)));
        call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),text,constraints,mode=="volatile"));
        ++changed;
    }
    if(!changed||verifyModule(*module,&errs()))return 5;
    std::error_code error;raw_fd_ostream output(argv[3],error,sys::fs::OF_None);
    if(error)return 6;WriteBitcodeToFile(*module,output);return 0;
}
