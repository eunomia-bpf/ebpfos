// SPDX-License-Identifier: GPL-2.0-only
// Conditional private initializer inventory; this does not grant an alias.
#include "../componentizer/native_set/native_public_data.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
using namespace ebpfos::native_set;
static json::Object address(const Constant *value) {
 auto *global=dyn_cast_or_null<GlobalVariable>(value);
 if(!global)return {};
 auto *source=nativeDataSource(*const_cast<GlobalVariable *>(global));
 return json::Object{{"variable",global->getName().str()},
  {"declaration",global->isDeclaration()},{"external",global->hasExternalLinkage()},
  {"interposable",global->isInterposable()},{"constant",global->isConstant()},
  {"c_name",source?source->getName().str():""}};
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
 rows.push_back(json::Object{{"source_kind",kind(a)},{"original_kind",kind(b)},
  {"source_address",address(a)},{"original_address",address(b)}});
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
