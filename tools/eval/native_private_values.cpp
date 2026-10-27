// SPDX-License-Identifier: GPL-2.0-only
// Conditional private initializer inventory; this does not grant an alias.
#include "../componentizer/native_set/native_public_data.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/IR/Operator.h>
using namespace llvm;
using namespace ebpfos::native_set;
static json::Object address(const Constant *value) {
 auto *global=dyn_cast_or_null<GlobalVariable>(value);
 if(!global)return {};
 auto *source=nativeDataSource(*const_cast<GlobalVariable *>(global));
 json::Object row{{"variable",global->getName().str()},
  {"declaration",global->isDeclaration()},{"external",global->hasExternalLinkage()},
  {"interposable",global->isInterposable()},{"constant",global->isConstant()},
  {"global_unnamed_address",global->hasGlobalUnnamedAddr()},
  {"alignment",global->getAlign()?global->getAlign()->value():0},
  {"section",global->getSection().str()},
  {"c_name",source?source->getName().str():""}};
 if(global->hasInitializer())if(auto *bytes=dyn_cast<ConstantDataArray>(global->getInitializer()))
  if(bytes->getElementType()->isIntegerTy(8)&&bytes->getNumElements()<=256)
   row["bytes"]=bytes->getRawDataValues().str();
 return row;
}
static json::Object expression(const Constant *value,const DataLayout &layout) {
 auto *op=dyn_cast_or_null<ConstantExpr>(value);if(!op)return {};
 json::Object row{{"opcode",op->getOpcodeName()},
  {"result_integer_bits",op->getType()->isIntegerTy()?op->getType()->getIntegerBitWidth():0},
  {"base",address(dyn_cast<Constant>(op->getOperand(0)))}};
 if(auto *function=dyn_cast<Function>(op->getOperand(0)))row["function"]=function->getName().str();
 auto *pointer=dyn_cast<PointerType>(op->getOperand(0)->getType());
 row["pointer_bits"]=pointer?layout.getPointerSizeInBits(pointer->getAddressSpace()):0;
 if(auto *gep=dyn_cast<GEPOperator>(op)) {
  json::Array indices;
  for(auto &index:gep->indices()) {
   auto *integer=dyn_cast<ConstantInt>(index.get());SmallString<40> text;
   if(integer)integer->getValue().toString(text,10,true);
   indices.push_back(json::Object{{"bits",integer?integer->getBitWidth():0},{"value",text.str().str()}});
  }
  APInt offset(layout.getIndexTypeSizeInBits(gep->getType()),0);SmallString<40> text;
  if(gep->accumulateConstantOffset(layout,offset))offset.toString(text,10,true);
  row["indices"]=std::move(indices);row["offset"]=text.str().str();row["inbounds"]=gep->isInBounds();
 }
 return row;
}
static void refusals(const Constant *a,const Constant *b,const GlobalVariable &source,
 const GlobalVariable &original,json::Array &rows,uint64_t left=0,uint64_t right=0) {
 if(sameNativePublicConstant(a,b,source,original,left,right))return;
 uint64_t count=0;
 if(a&&b) {
  if(auto *x=dyn_cast<ArrayType>(a->getType())) {
   auto *y=dyn_cast<ArrayType>(b->getType());
   if(y&&x->getNumElements()==y->getNumElements())count=x->getNumElements();
  }else if(auto *x=dyn_cast<StructType>(a->getType())) {
   auto *y=dyn_cast<StructType>(b->getType());
   if(y&&x->getNumElements()==y->getNumElements())count=x->getNumElements();
  }
 }
 if(count) {
  for(uint64_t i=0;i<count;++i) {
   auto x=nativeInitializerElementOffset(*a,i,source.getParent()->getDataLayout());
   auto y=nativeInitializerElementOffset(*b,i,original.getParent()->getDataLayout());
   if(!x||!y)return;
   refusals(a->getAggregateElement(i),b->getAggregateElement(i),source,original,rows,left+*x,right+*y);
  }
  return;
 }
 auto kind=[](const Constant *v) {
  if(!v)return "missing";
  if(isa<GlobalVariable>(v))return "data_address";
  if(isa<Function>(v))return "function_address";
  if(isa<ConstantExpr>(v))return "constant_expression";
  if(isa<GlobalAlias>(v))return "alias_address";
  if(isa<UndefValue>(v))return "undefined";
  return "other";
 };
 json::Object row{{"source_kind",kind(a)},{"original_kind",kind(b)},
  {"source_offset",left},{"original_offset",right},
  {"source_address",address(a)},{"original_address",address(b)}};
 if(isa_and_nonnull<ConstantExpr>(a)||isa_and_nonnull<ConstantExpr>(b)) {
  row["source_expression"]=expression(a,source.getParent()->getDataLayout());
  row["original_expression"]=expression(b,original.getParent()->getDataLayout());
  auto *x=dyn_cast_or_null<ConstantExpr>(a),*y=dyn_cast_or_null<ConstantExpr>(b);
  row["base_matches"]=x&&y&&sameNativePublicConstant(dyn_cast<Constant>(x->getOperand(0)),
   dyn_cast<Constant>(y->getOperand(0)),source,original);
 }
 rows.push_back(std::move(row));
}
int main(int argc,char **argv) {
 bool addresses=argc==5&&StringRef(argv[4])=="--addresses";
 if(argc!=4&&!addresses){errs()<<"native-private-values SOURCE_IR ORIGINAL_IR REPORT [--addresses]\n";return 2;}
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),original=parseIRFile(argv[2],error,context);
 if(!source||!original){error.print(argv[0],errs());return 1;}
 json::Array rows;
 for(auto &global:source->globals()) {
  auto storage=nativeDataStorage(global);
  if(!nativeDataSource(global)||(!storage&&!(addresses&&nativePublicData(global))))continue;
  auto *bound=original->getGlobalVariable(global.getName(),true);
  // A genuine source export can become the allocation's retained IR name.
  // Follow the same typed alias as the native binder; never shorten names.
  if(!bound) {
   std::string name="__ebpfos_native_import_"+global.getName().str();
   auto *alias=original->getNamedAlias(name);
   auto *candidate=alias?nativeDataAlias(*alias):original->getGlobalVariable(name);
   auto *description=candidate?nativeDataSource(*candidate):nullptr;
   if(description && description->getName()==global.getName())bound=candidate;
  }
  bool present=bound&&bound->hasInitializer();
  bool oldValue=present&&global.hasInitializer()&&sameNativeConstant(global.getInitializer(),bound->getInitializer());
  bool candidate=present&&global.hasInitializer()&&sameNativePublicConstant(global.getInitializer(),bound->getInitializer(),global,*bound);
  json::Object row{{"variable",global.getName().str()},
   {"local",global.hasLocalLinkage()},{"readonly",global.isConstant()},
   {"original_present",present},{"old_value",oldValue},{"candidate_value",candidate}};
  if(addresses) {
   json::Array leaves;
   if(global.isConstant())refusals(global.hasInitializer()?global.getInitializer():nullptr,present?bound->getInitializer():nullptr,
    global,present?*bound:global,leaves);
   row["private_storage"]=bool(storage);row["initializer_refusals"]=std::move(leaves);
  }
  rows.push_back(std::move(row));
 }
 std::error_code ec;raw_fd_ostream out(argv[3],ec,sys::fs::OF_Text);
 if(ec){errs()<<ec.message()<<"\n";return 1;}
 out<<formatv("{0:2}\n",json::Value(std::move(rows)));
}
