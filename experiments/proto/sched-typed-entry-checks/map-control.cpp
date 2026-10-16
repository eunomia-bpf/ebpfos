// SPDX-License-Identifier: GPL-2.0-only
// Give the same checked interface a private object of the same nominal layout.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;
 auto *f=m->getFunction(argv[2]);auto *entry=m->getFunction("__wk_load_test");if(!f||!entry||!f->arg_size())return 4;
 auto *scope=f->getSubprogram();auto *pointer=dyn_cast<DIDerivedType>(scope->getType()->getTypeArray()[1]);if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type)return 5;
 DIType *record=pointer->getBaseType();while(auto *alias=dyn_cast<DIDerivedType>(record)){if(alias->getTag()!=dwarf::DW_TAG_const_type&&alias->getTag()!=dwarf::DW_TAG_typedef)return 6;record=alias->getBaseType();}
 if(!isa<DICompositeType>(record)||!record->getSizeInBits()||record->getSizeInBits()%8)return 7;
 auto *type=ArrayType::get(Type::getInt8Ty(c),record->getSizeInBits()/8);
 auto *g=new GlobalVariable(*m,type,false,GlobalValue::ExternalLinkage,ConstantAggregateZero::get(type),"__proto_bad_object");g->setSection(".bss.negative");g->setAlignment(Align(8));
 DIBuilder debug(*m,true);g->addDebugInfo(debug.createGlobalVariableExpression(scope->getUnit(),g->getName(),g->getName(),scope->getFile(),1,record,false,true));debug.finalize();
 unsigned changed=0;for(auto &i:instructions(entry))if(auto *call=dyn_cast<CallInst>(&i))if(call->getCalledFunction()==f){call->setArgOperand(0,g);changed++;}
 if(changed!=1||verifyModule(*m,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 9;WriteBitcodeToFile(*m,out);
}
