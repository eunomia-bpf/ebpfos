// SPDX-License-Identifier: GPL-2.0-only
// Closed private caller paths to actual syscall roots. Native staged code only.
#include "../native_import_names.h"
#include "unit_types.h"
#include "../native_set/native_entry_convention.h"
#include "../native_set/native_data.h"
#include "../plan/asm_module_symbols.h"
#include "../effects/source_effects_core.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/FunctionComparator.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
#include <map>
#include <set>
using namespace llvm;
using Names=std::set<std::string>;
static Names names(const char *file) {
 std::ifstream input(file);
 auto result=ebpfos::readNameList(input);
 if(!input.eof()||result.empty())throw std::runtime_error("empty or unreadable name list");return result;
}
struct Route {
 Names members,roots,failures;
};
static bool refersTo(const Value *value,const Function *function) {
 SmallVector<const Value *,8> pending{value};SmallPtrSet<const Value *,8> seen;
 while(!pending.empty()) {
  auto *next=pending.pop_back_val();if(next==function)return true;
  if(!seen.insert(next).second)continue;
  if(auto *constant=dyn_cast<Constant>(next);constant&&!isa<GlobalValue>(constant))
   for(auto &operand:constant->operands())pending.push_back(operand);
 }
 return false;
}
static Route route(const Function &start,const Names &boundaries,const asm_lifter::ModuleSymbols &assembly) {
 Route result;SmallVector<const Function *,16> pending{&start};
 while(!pending.empty()) {
  auto *function=pending.pop_back_val();auto name=function->getName().str();
  if(!result.members.insert(name).second)continue;
  if(boundaries.count(name)){result.roots.insert(name);continue;}
  if(!function->hasLocalLinkage()){result.failures.insert("open_external_callers");continue;}
  if(function->isDeclaration())result.failures.insert("missing_source_body");
  bool called=false;SmallVector<const User *,16> uses;SmallPtrSet<const User *,16> seen;
  for(auto *use:function->users())uses.push_back(use);
  while(!uses.empty()) {
   auto *use=uses.pop_back_val();if(!seen.insert(use).second)continue;
   if(auto *call=dyn_cast<CallBase>(use)) {
    if(call->getCalledOperand()->stripPointerCasts()!=function||call->hasOperandBundles())result.failures.insert("address_or_bundle_use");
    else {called=true;pending.push_back(call->getFunction());}
    for(auto &argument:call->args())if(refersTo(argument,function))result.failures.insert("address_escape");
   }else if(auto *global=dyn_cast<GlobalVariable>(use)) {
    if(global->getName()!="llvm.compiler.used"&&global->getName()!="llvm.used")result.failures.insert("address_escape");
   }else if(isa<Constant>(use))for(auto *next:use->users())uses.push_back(next);
   else if(!isa<DbgInfoIntrinsic>(use))result.failures.insert("address_escape");
  }
  if(!called)result.failures.insert("no_closed_caller");
 }
 if(assembly.parseFailed)result.failures.insert("unaccounted_module_assembly");
 for(auto &name:result.members)if(assembly.references.count(name)&&!boundaries.count(name))result.failures.insert("assembly_caller");
 if(result.roots.empty())result.failures.insert("no_syscall_root");return result;
}
static json::Array array(const Names &names) {json::Array result;for(auto &name:names)result.push_back(name);return result;}
static void receipt(const char *path,json::Object object) {
 std::error_code error;raw_fd_ostream output(path,error);if(error)throw std::runtime_error(error.message());output<<json::Value(std::move(object))<<'\n';
}
static bool sameType(Type *a,Type *b) {std::set<std::pair<Type *,Type *>> seen;return component_link::sameUnitType(a,b,seen);}
static bool sameABI(const Function &a,const Function &b) {
 if(a.getCallingConv()!=b.getCallingConv()||!sameType(a.getFunctionType(),b.getFunctionType()))return false;
 for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg}) {
  if(a.hasRetAttribute(kind)!=b.hasRetAttribute(kind))return false;
  for(unsigned i=0;i<a.arg_size();++i)if(a.hasParamAttribute(i,kind)!=b.hasParamAttribute(i,kind))return false;
 }
 return true;
}
static Function *copy(Function &function,Module &target,ValueToValueMapTy &globals,StringRef name) {
 auto *result=Function::Create(function.getFunctionType(),GlobalValue::ExternalLinkage,name,target);
 result->copyAttributesFrom(&function);result->setLinkage(GlobalValue::ExternalLinkage);
 ValueToValueMapTy values;for(auto entry:globals)values[entry.first]=entry.second;
 auto argument=result->arg_begin();for(auto &original:function.args())values[&original]=&*argument++;
 SmallVector<ReturnInst *,8> returns;CloneFunctionInto(result,&function,values,CloneFunctionChangeType::DifferentModule,returns);return result;
}
static void compareSource(Module &old,Module &next,const Names &changes) {
 if(old.getTargetTriple()!=next.getTargetTriple()||old.getDataLayoutStr()!=next.getDataLayoutStr()||old.getPICLevel()!=next.getPICLevel()||old.getPIELevel()!=next.getPIELevel()||old.getCodeModel()!=next.getCodeModel()||old.getModuleInlineAsm()!=next.getModuleInlineAsm()||old.size()!=next.size()||old.global_size()!=next.global_size())throw std::runtime_error("source module shape changed");
 ValueToValueMapTy map;
 for(auto &global:next.globals()) {
  auto *original=old.getGlobalVariable(global.getName(),true);
  if(!original||!sameType(global.getValueType(),original->getValueType())||global.getLinkage()!=original->getLinkage()||global.isConstant()!=original->isConstant()||global.getAlign()!=original->getAlign()||global.getSection()!=original->getSection()||global.getThreadLocalMode()!=original->getThreadLocalMode())throw std::runtime_error("source storage changed");
  auto *a=ebpfos::native_set::nativeDataSource(global),*b=ebpfos::native_set::nativeDataSource(*original);
  std::set<std::pair<DIType *,DIType *>> seen;
  if(bool(a)!=bool(b)||(a&&!component_link::sameSourceType(a->getType(),b->getType(),seen)))throw std::runtime_error("source storage type changed");
  map[&global]=original;
 }
 for(auto &function:next) {
  auto *original=old.getFunction(function.getName());
  if(!original||!sameType(function.getFunctionType(),original->getFunctionType())||function.getCallingConv()!=original->getCallingConv()||function.getAttributes()!=original->getAttributes()||!component_link::sameUnitSourceTypes(function,*original))throw std::runtime_error("source function type changed");map[&function]=original;
 }
 for(auto &alias:next.aliases()){auto *original=old.getNamedAlias(alias.getName());if(!original||alias.getLinkage()!=original->getLinkage()||ebpfos::effects::source::codeConstant(alias.getAliasee())!=ebpfos::effects::source::codeConstant(original->getAliasee()))throw std::runtime_error("source alias changed");map[&alias]=original;}
 for(auto &global:next.globals()) {
  auto *original=old.getGlobalVariable(global.getName(),true);
  if(global.hasInitializer()!=original->hasInitializer() ||
     (global.hasInitializer()&&ebpfos::effects::source::codeConstant(global.getInitializer())!=ebpfos::effects::source::codeConstant(original->getInitializer())))throw std::runtime_error("source initializer changed");
 }
 // Both temporary copies reference the same original globals and callees.
 // No comparison copy is emitted as code or sent to a verifier.
 GlobalNumberState numbers;
 for(auto &function:next)if(!function.isDeclaration()&&!changes.count(function.getName().str())) {
  ValueToValueMapTy identity;auto *original=old.getFunction(function.getName());
  auto *left=copy(*original,old,identity,"comparison.old");auto *right=copy(function,old,map,"comparison.new");
  stripDebugInfo(*left);stripDebugInfo(*right);bool equal=FunctionComparator(left,right,&numbers).compare()==0;
  left->eraseFromParent();right->eraseFromParent();if(!equal)throw std::runtime_error("undeclared changed body: "+function.getName().str());
 }
}
static void optimize(Module &module) {
 LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager calls;ModuleAnalysisManager modules;PassBuilder builder;
 builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(calls);builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);builder.crossRegisterProxies(loops,functions,calls,modules);
 auto pipeline=builder.buildPerModuleDefaultPipeline(OptimizationLevel::O2);pipeline.run(module,modules);
}
static bool forwarder(Function &function,const Names &members) {
 if(function.size()!=1)return false;
 CallInst *call=nullptr;ReturnInst *returned=nullptr;
 for(auto &instruction:function.getEntryBlock()) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(auto *value=dyn_cast<CallInst>(&instruction)) {
   if(call||!value->getCalledFunction()||!members.count(value->getCalledFunction()->getName().str())||value->hasOperandBundles())return false;call=value;
  }else if(auto *value=dyn_cast<ReturnInst>(&instruction))returned=value;
  else if(auto *load=dyn_cast<LoadInst>(&instruction)){if(load->isVolatile()||load->isAtomic())return false;}
  else if(!isa<GetElementPtrInst>(instruction)&&!isa<CastInst>(instruction)&&!isa<BinaryOperator>(instruction))return false;
 }
 return call&&returned&&returned->getReturnValue()==call;
}
int main(int argc,char **argv)try {
 LLVMContext context;SMDiagnostic diagnostic;
 if(argc==5&&StringRef(argv[1])=="--inspect") {
  auto module=parseIRFile(argv[2],diagnostic,context);if(!module)throw std::runtime_error("source unavailable");auto roots=names(argv[3]);auto assembly=asm_lifter::readModuleSymbols(module->getModuleInlineAsm());json::Array rows;std::map<std::string,unsigned> failures;unsigned prepared=0;
  for(auto &function:*module)if(!function.isDeclaration()) {
   auto plan=route(function,roots,assembly);if(plan.failures.empty())++prepared;
   else for(auto &reason:plan.failures)++failures[reason];
   rows.push_back(json::Object{{"function",function.getName().str()},{"members",array(plan.members)},{"roots",array(plan.roots)},{"refusals",array(plan.failures)},{"prepared",plan.failures.empty()}});
  }
  json::Object counts;for(auto &[name,count]:failures)counts[name]=count;
  receipt(argv[4],json::Object{{"functions",std::move(rows)},{"prepared",prepared},{"failure_classes",std::move(counts)},{"scope","private direct caller paths only; source contracts, final code routing and kernel syscall-slot checks still required"}});return 0;
 }
 if(argc!=9){errs()<<"task-routes REFERENCE.bc OLD_SOURCE.bc NEW_SOURCE.bc CHANGES ROOTS PREFIX OUTPUT.bc REPORT.json\n"
  "task-routes --inspect SOURCE.bc ROOTS REPORT.json\n";return 2;}
 auto reference=parseIRFile(argv[1],diagnostic,context),old=parseIRFile(argv[2],diagnostic,context),next=parseIRFile(argv[3],diagnostic,context);
 if(!reference||!old||!next)throw std::runtime_error("source unavailable");auto changes=names(argv[4]),boundaries=names(argv[5]);auto assembly=asm_lifter::readModuleSymbols(old->getModuleInlineAsm());Names members,roots;
 for(auto &name:changes) {
  auto *function=old->getFunction(name);if(!function||function->isDeclaration())throw std::runtime_error("missing changed definition");
  auto plan=route(*function,boundaries,assembly);if(!plan.failures.empty())throw std::runtime_error("private caller path refused: "+*plan.failures.begin());members.insert(plan.members.begin(),plan.members.end());roots.insert(plan.roots.begin(),plan.roots.end());
 }
 compareSource(*old,*next,changes);
 Names originalCalls,typedCalls,originalData,typedData;
 for(auto &function:*next)if(!members.count(function.getName().str())&&!function.isIntrinsic()) {
  auto *original=reference->getFunction(function.getName());if(!original)continue;
  originalCalls.insert(function.getName().str());
  if(sameABI(function,*original)&&component_link::sameUnitSourceTypes(function,*original))typedCalls.insert(function.getName().str());
  // Bind before O2 can copy an unchanged body into a task implementation.
  function.deleteBody();function.setLinkage(GlobalValue::ExternalLinkage);function.setSubprogram(nullptr);
 }
 for(auto &global:next->globals())if(auto *original=reference->getGlobalVariable(global.getName(),true)) {
  originalData.insert(global.getName().str());
  auto *a=ebpfos::native_set::nativeDataSource(global),*b=ebpfos::native_set::nativeDataSource(*original);
  std::set<std::pair<DIType *,DIType *>> seen;
  if(bool(a)==bool(b)&&(!a||component_link::sameSourceType(a->getType(),b->getType(),seen)))typedData.insert(global.getName().str());
 }
 for(auto &global:next->globals())if(!global.getName().starts_with("llvm.")&&global.hasInitializer()&&
      (!global.isConstant()||reference->getGlobalVariable(global.getName(),true))) {
  // An original mutable object must not become a new constant after its
  // writer was turned into an import above. No storage is created here.
  global.setInitializer(nullptr);global.setLinkage(GlobalValue::ExternalLinkage);global.clearMetadata();
 }
 for(auto &function:*next)for(auto &block:function)for(auto &instruction:block)
  if(auto *call=dyn_cast<CallBase>(&instruction)) {
   auto *callee=call->getCalledFunction();
   if((!callee&&!call->isInlineAsm())||(callee&&originalCalls.count(callee->getName().str())))call->addFnAttr(Attribute::NoInline);
  }
 SmallVector<GlobalValue *,8> retain;
 for(auto &name:changes) {
  auto *function=next->getFunction(name);function->removeFnAttr(Attribute::AlwaysInline);function->addFnAttr(Attribute::NoInline);function->setLinkage(GlobalValue::ExternalLinkage);retain.push_back(function);
 }
 for(auto &name:roots)retain.push_back(next->getFunction(name));appendToCompilerUsed(*next,retain);optimize(*next);
 ValueToValueMapTy imports;Names emitted;json::Array functions;
 for(auto &name:members)if(auto *function=next->getFunction(name);function&&!function->isDeclaration()) {
  if(!changes.count(name)&&!forwarder(*function,members))throw std::runtime_error("routing caller is not a read-only forwarder: "+name);
  auto target=std::string(argv[6])+"_"+name;if(reference->getNamedValue(target))throw std::runtime_error("target name collision");
  auto *version=Function::Create(function->getFunctionType(),GlobalValue::ExternalLinkage,target,*reference);version->copyAttributesFrom(function);version->setLinkage(GlobalValue::ExternalLinkage);imports[function]=version;emitted.insert(name);
 }
 SmallVector<Value *,32> queue;SmallPtrSet<Value *,32> seen;
 for(auto &name:emitted)for(auto &block:*next->getFunction(name))for(auto &instruction:block)for(auto &operand:instruction.operands())queue.push_back(operand);
 while(!queue.empty()) {
  auto *value=queue.pop_back_val();if(!seen.insert(value).second)continue;
  if(auto *global=dyn_cast<GlobalValue>(value)) {
   if(isa<GlobalAlias>(global)||isa<GlobalIFunc>(global))throw std::runtime_error("unsupported native alias import");
   if(imports.count(global))continue;auto *original=reference->getNamedValue(global->getName());
   if(!original||!sameType(global->getValueType(),original->getValueType()))throw std::runtime_error("unavailable original import: "+global->getName().str());
   if(isa<GlobalVariable>(global)&&originalData.count(global->getName().str())&&!typedData.count(global->getName().str()))throw std::runtime_error("original storage type differs: "+global->getName().str());
   if(auto *function=dyn_cast<Function>(global)) {
    auto *target=dyn_cast<Function>(original);
    if(!target||function->getCallingConv()!=target->getCallingConv()||
       (originalCalls.count(function->getName().str())?!typedCalls.count(function->getName().str()):!component_link::sameUnitSourceTypes(*function,*target)))throw std::runtime_error("original call ABI differs: "+global->getName().str());
   }
   imports[global]=original;
  }else if(auto *constant=dyn_cast<Constant>(value))for(auto &operand:constant->operands())queue.push_back(operand);
 }
 for(auto &name:emitted) {
  auto *source=next->getFunction(name);auto *version=cast<Function>(imports[source]);ValueToValueMapTy values;for(auto entry:imports)values[entry.first]=entry.second;
  auto argument=version->arg_begin();for(auto &parameter:source->args())values[&parameter]=&*argument++;
  SmallVector<ReturnInst *,8> returns;CloneFunctionInto(version,source,values,CloneFunctionChangeType::DifferentModule,returns);
  if(auto *scope=version->getSubprogram()){scope->replaceOperandWith(2,MDString::get(context,version->getName()));scope->replaceLinkageName(MDString::get(context,version->getName()));}
  if(roots.count(name)&&version->getCallingConv()!=CallingConv::C)throw std::runtime_error("syscall root is not C ABI");
  if(changes.count(name)&&!version->hasFnAttribute(Attribute::NoInline))throw std::runtime_error("changed definition lost boundary");
  json::Array callees;
  for(auto &block:*version)for(auto &instruction:block)if(auto *call=dyn_cast<CallBase>(&instruction)) {
   if(call->isInlineAsm())throw std::runtime_error("inline assembly in a routed body");
   if(auto *callee=call->getCalledFunction()) {
    if(call->getCallingConv()!=callee->getCallingConv()||!sameType(call->getFunctionType(),callee->getFunctionType()))throw std::runtime_error("routed call ABI differs");
    switch(callee->getIntrinsicID()) {
    case Intrinsic::returnaddress:case Intrinsic::frameaddress:case Intrinsic::addressofreturnaddress:
    case Intrinsic::localaddress:case Intrinsic::stacksave:case Intrinsic::stackrestore:
     throw std::runtime_error("stack-sensitive routed body");
    default:break;
    }
    if(!callee->isIntrinsic()) {
     callees.push_back(callee->getName().str());
     // Retain the original global entry even during the kernel's final LTO.
     // This is an optimizer attribute; no instruction or check is inserted.
     bool local=false;for(auto &member:emitted)if(imports[next->getFunction(member)]==callee)local=true;
     if(!local)call->addFnAttr(Attribute::NoInline);
    }
   }
  }
  appendToCompilerUsed(*reference,{version});functions.push_back(json::Object{{"source",name},{"target",version->getName().str()},{"root",roots.count(name)!=0},{"changed",changes.count(name)!=0},{"callees",std::move(callees)},{"forwarder",changes.count(name)==0}});
 }
 if(verifyModule(*reference,&errs()))throw std::runtime_error("invalid native task route");
 std::error_code error;raw_fd_ostream output(argv[7],error);if(error)throw std::runtime_error(error.message());WriteBitcodeToFile(*reference,output);
 receipt(argv[8],json::Object{{"changes",array(changes)},{"members",array(members)},{"roots",array(roots)},{"emitted",array(emitted)},{"functions",std::move(functions)},
  {"scope","native caller-path compilation from declared source changes; existing source effect contracts still required; no publication or verifier claim"}});return 0;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
