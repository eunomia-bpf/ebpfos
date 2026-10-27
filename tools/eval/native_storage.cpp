// SPDX-License-Identifier: GPL-2.0-only
// Host diagnostic for native source storage; this grants no binding permission.
#include "../componentizer/native_set/native_public_data.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>

using namespace llvm;
using namespace ebpfos::native_set;

static std::string spelling(const Constant *value) {
 std::string result;raw_string_ostream stream(result);
 if(value)value->printAsOperand(stream,true);
 return result;
}
static json::Object functionSource(const Constant *value) {
 auto *function=dyn_cast_or_null<Function>(value);
 auto *scope=function?function->getSubprogram():nullptr;
 auto file=[](const DIFile *value) {
  return json::Object{{"directory",value?value->getDirectory().str():""},
   {"filename",value?value->getFilename().str():""}};
 };
 if(!function)return {};
 return json::Object{{"ir_name",function->getName().str()},
  {"calling_convention",function->getCallingConv()},
  {"local_linkage",function->hasLocalLinkage()},
  {"c_name",scope?scope->getName().str():""},
  {"line",scope?scope->getLine():0},
  {"file",file(scope?scope->getFile():nullptr)},
  {"unit",file(scope&&scope->getUnit()?scope->getUnit()->getFile():nullptr)}};
}
static json::Object dataSource(const Constant *value) {
 auto *global=dyn_cast_or_null<GlobalVariable>(value);
 if(!global)return {};
 return json::Object{{"constant",global->isConstant()},
  {"global_unnamed_address",global->hasGlobalUnnamedAddr()},
  {"initializer",global->hasInitializer()?spelling(global->getInitializer()):""}};
}
static void leaves(const Constant *left,const Constant *right,std::string path,json::Array &rows,
 const GlobalVariable &sourceObject,const GlobalVariable &originalObject,
 uint64_t sourceOffset=0,uint64_t originalOffset=0) {
 if(sameNativePublicConstant(left,right,sourceObject,originalObject,sourceOffset,originalOffset))return;
 unsigned count=0;
 if(left&&right&&left->getType()->getTypeID()==right->getType()->getTypeID()) {
  if(auto *a=dyn_cast<ArrayType>(left->getType())) {
   auto *b=cast<ArrayType>(right->getType());
   if(a->getNumElements()==b->getNumElements())count=a->getNumElements();
  }else if(auto *a=dyn_cast<StructType>(left->getType())) {
   auto *b=cast<StructType>(right->getType());
   if(a->getNumElements()==b->getNumElements())count=a->getNumElements();
  }
 }
 if(count) {
  for(unsigned i=0;i<count;++i) {
   auto a=nativeInitializerElementOffset(*left,i,sourceObject.getParent()->getDataLayout());
   auto b=nativeInitializerElementOffset(*right,i,originalObject.getParent()->getDataLayout());
   if(!a || !b)return;
   leaves(left->getAggregateElement(i),right->getAggregateElement(i),path+"."+std::to_string(i),rows,
    sourceObject,originalObject,sourceOffset+*a,originalOffset+*b);
  }
  return;
 }
 auto kind=[](const Constant *value) {
  if(!value)return "missing";
  if(isa<ConstantPointerNull>(value))return "null_pointer";
  if(isa<Function>(value))return "function_address";
  if(isa<GlobalAlias>(value))return "alias_address";
  if(isa<GlobalVariable>(value))return "data_address";
  if(isa<ConstantExpr>(value))return "constant_expression";
  if(isa<ConstantInt>(value))return "integer";
  return "other";
 };
 rows.push_back(json::Object{{"path",path},{"source_kind",kind(left)},
  {"native_kind",kind(right)},{"source",spelling(left)},{"native",spelling(right)},
  {"source_data",dataSource(left)},{"native_data",dataSource(right)},
  {"mergeable_bytes_equal",sameNativeMergeableBytes(left,right)},
  {"source_offset",sourceOffset},{"native_offset",originalOffset},
  {"padding_undef_equal",sameNativePublicPaddingByte(left,right,sourceObject,originalObject,sourceOffset,originalOffset)},
  {"source_function",functionSource(left)},{"native_function",functionSource(right)}});
}
int main(int argc,char **argv) {
 if(argc!=4){errs()<<"native-storage SOURCE_IR NATIVE_IR REPORT\n";return 2;}
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),native=parseIRFile(argv[2],error,context);
 if(!source||!native){error.print(argv[0],errs());return 1;}
 json::Array rows;
 for(auto &global:source->globals()) {
  if(!nativePublicData(global))continue;
  auto *original=native->getGlobalVariable(global.getName());
  if(!original||original->isDeclaration()) {
   rows.push_back(json::Object{{"variable",global.getName().str()},
    {"readonly",global.isConstant()},{"native_present",false},{"accepted",false},
    {"initializer_refusals",json::Array{}}});continue;
  }
  std::set<std::pair<DIType *,DIType *>> seen;
  auto *a=nativeDataSource(global),*b=nativeDataSource(*original);
  bool type=a&&b&&component_link::sameSourceType(a->getType(),b->getType(),seen,true,true);
  json::Array failures;
  if(global.isConstant())leaves(global.getInitializer(),original->getInitializer(),"",failures,global,*original);
  rows.push_back(json::Object{{"variable",global.getName().str()},
   {"native_present",true},
   {"readonly",global.isConstant()},{"native_public",nativePublicData(*original)},
   {"data_layout",source->getDataLayoutStr()==native->getDataLayoutStr()},
   {"constness",global.isConstant()==original->isConstant()},
   {"alignment",global.getAlign()==original->getAlign()},
   {"section",global.getSection()==original->getSection()},
   {"physical_storage",sameObjectStorage(global.getValueType(),original->getValueType(),source->getDataLayout())},
   {"source_type",type},{"accepted",sameNativePublicData(global,*original)},
   {"initializer_refusals",std::move(failures)}});
 }
 std::error_code ec;raw_fd_ostream out(argv[3],ec,sys::fs::OF_Text);
 if(ec){errs()<<ec.message()<<"\n";return 1;}
 out<<formatv("{0:2}\n",json::Value(std::move(rows)));
}
