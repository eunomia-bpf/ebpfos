// SPDX-License-Identifier: GPL-2.0-only
// Test-only separation/reassembly of original bodies and their type metadata.
#include "writable_scalar_arguments.h"
#include "writable_source_record_arguments.h"
#include "image_nonnull_arguments.h"
#include "../component_link/unit_types.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
static bool save(Module &module,const char *path) {
  if(verifyModule(module,&errs()))return false;
  std::error_code error;raw_fd_ostream stream(path,error);
  if(error)return false;
  WriteBitcodeToFile(module,stream);return true;
}
int main(int argc,char **argv) {
  if(argc==2 && StringRef(argv[1])=="source-layout") {
    LLVMContext context;Module module("source-layout",context);DIBuilder debug(module);
    auto *file=debug.createFile("source-layout.c",".");
    auto *base=debug.createBasicType("word",64,dwarf::DW_ATE_signed);
    auto type=[&](APInt bits,bool isUnsigned) {
      auto *value=DIEnumerator::get(context,bits,isUnsigned,"VALUE");
      return debug.createEnumerationType(nullptr,"status",file,1,64,64,
          debug.getOrCreateArray({value}),base);
    };
    auto equal=[&](APInt left,APInt right,bool isUnsigned) {
      std::set<std::pair<DIType *,DIType *>> seen;
      return component_link::sameSourceType(type(left,isUnsigned),type(right,isUnsigned),seen);
    };
    if(!equal(APInt(8,255),APInt(64,UINT64_MAX),false) ||
        !equal(APInt(8,255),APInt(64,255),true) ||
        equal(APInt(8,128),APInt(64,128),false) ||
        equal(APInt(8,255),APInt(64,UINT64_MAX),true))return 10;
    debug.finalize();outs()<<"SOURCE_LAYOUT_ENUM_WIDTHS_PASS signed and unsigned values preserved\n";
    return 0;
  }
  if(argc!=6)return 1;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[2],error,context);
  if(!module)return 2;
  auto *root=module->getFunction(argv[3]);
  if(!root || root->isDeclaration())return 3;
  if(StringRef(argv[1])=="split" || StringRef(argv[1])=="split-required") {
    bool required=StringRef(argv[1])=="split-required";
    if(required)ebpfos::retainRequiredMemoryArguments(*module);
    ebpfos::markScalarWriterContracts(*module);
    ebpfos::markRecordWriterContracts(*module);
    // Match an asm-bearing root whose own source graph has no descriptor.
    // Only its real callees' previously established requirements survive.
    for(Argument &argument:root->args()) {
      root->removeParamAttr(argument.getArgNo(),"ebpfos.scalar.writer.extent");
      root->removeParamAttr(argument.getArgNo(),"ebpfos.record.writer.extent");
      if(required)root->removeParamAttr(argument.getArgNo(),ebpfos::RequiredMemoryAttribute);
    }
    if(!save(*module,argv[4]))return 4;
    for(Function &function:*module) {
      if(&function==root || function.isDeclaration())continue;
      function.deleteBody();function.setSubprogram(nullptr);
      function.setLinkage(GlobalValue::ExternalLinkage);
      function.setComdat(nullptr);
    }
    return save(*module,argv[5])?0:5;
  }
  if(StringRef(argv[1])!="restore")return 6;
  auto unit=parseIRFile(argv[4],error,context);
  auto *body=unit ? unit->getFunction(argv[3]) : nullptr;
  if(!body || body->isDeclaration() ||
      !component_link::sameUnitSourceTypes(*root,*body))return 7;
  ValueToValueMapTy mapping;
  for(GlobalValue &global:unit->global_values()) {
    auto *original=module->getNamedValue(global.getName());
    if(!original || original->getType()!=global.getType())return 8;
    // Parsing two modules uniquifies identified record names. Their opaque
    // addresses still refer to the same original storage and byte layout.
    if(isa<Function>(global)) {
      if(original->getValueType()!=global.getValueType())return 8;
    } else if(module->getDataLayout().getTypeAllocSize(original->getValueType())!=
              unit->getDataLayout().getTypeAllocSize(global.getValueType()))return 8;
    mapping[&global]=original;
  }
  root->deleteBody();root->copyAttributesFrom(body);root->setSubprogram(nullptr);
  SmallVector<std::pair<unsigned,MDNode *>,4> metadata;
  body->getAllMetadata(metadata);
  for(auto [kind,node]:metadata)if(kind!=LLVMContext::MD_dbg)root->setMetadata(kind,node);
  auto dest=root->arg_begin();
  for(Argument &argument:body->args())mapping[&argument]=&*dest++;
  SmallVector<ReturnInst *,8> returns;
  CloneFunctionInto(root,body,mapping,CloneFunctionChangeType::DifferentModule,returns);
  return save(*module,argv[5])?0:9;
}
