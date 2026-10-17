// SPDX-License-Identifier: GPL-2.0-only
// Retarget an original operations-table store through an owner's typed lens.
#include "../debug_linkage.h"
#include "ops_publication.h"
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Linker/Linker.h>
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/IPO/StripSymbols.h>
using namespace llvm;
static cl::opt<std::string> input("input",cl::Required), projection("projection",cl::Required);
static cl::opt<std::string> sourceName("function"), tableName("table");
static cl::opt<std::string> lensName("lens",cl::Required), outputName("name",cl::Required);
static cl::opt<std::string> output("out",cl::Required), report("report",cl::Required);
static unsigned count(Function &f) {unsigned n=0;for(auto &i:instructions(f))if(!isa<DbgInfoIntrinsic>(i))++n;return n;}
static DICompositeType *recordType(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type))type=derived->getBaseType();
 return dyn_cast_or_null<DICompositeType>(type);
}
static bool fromArgument(Value *value, Function *function) {
 if(auto *argument=dyn_cast<Argument>(value))return argument->getParent()==function;
 if(auto *gep=dyn_cast<GetElementPtrInst>(value))return fromArgument(gep->getPointerOperand(),function);
 if(auto *cast=dyn_cast<BitCastInst>(value))return fromArgument(cast->getOperand(0),function);
 if(auto *load=dyn_cast<LoadInst>(value))return fromArgument(load->getPointerOperand(),function);
 return false;
}
int main(int argc,char **argv) {
 cl::ParseCommandLineOptions(argc,argv);LLVMContext context;SMDiagnostic diagnostic;
 auto fail=[](const Twine &message){errs()<<"ops-constructor: "<<message<<'\n';return 1;};
 auto module=parseIRFile(input,diagnostic,context), owner=parseIRFile(projection,diagnostic,context);
 if(!module||!owner){diagnostic.print(argv[0],errs());return 1;}
 if(verifyModule(*module,&errs())||verifyModule(*owner,&errs()))return fail("invalid input module");
 ops_publication::Choice publication;std::string publicationError;
 if(!ops_publication::select(*module,sourceName,tableName,publication,publicationError))return fail(publicationError);
 bool inferredFunction=sourceName.empty(),inferredTable=tableName.empty();
 auto *root=publication.root;auto *table=publication.table;
 sourceName=root->getName().str();tableName=table->getName().str();
 auto *lens=owner->getFunction(lensName);
 if(!root||root->isDeclaration()||root->isVarArg()||module->getNamedValue(outputName))return fail("missing constructor or conflicting output");
 if(!table||!table->isConstant()||!table->hasDefinitiveInitializer()||!isa<StructType>(table->getValueType()))return fail("table must be a constant record definition");
 if(!lens||lens->isDeclaration()||lens->arg_size()!=root->arg_size()||lens->isVarArg()||
    !lens->getReturnType()->isPointerTy()||lens->size()!=1)return fail("lens must be a straight-line pointer projection");
 if(module->getDataLayout()!=owner->getDataLayout()||module->getTargetTriple()!=owner->getTargetTriple())return fail("projection target ABI differs");
 for(unsigned i=0;i<root->arg_size();++i)
  if(root->getArg(i)->getType()!=lens->getArg(i)->getType()||!root->getArg(i)->getType()->isPointerTy())return fail("projection parameters differ");
 for(auto &f:*owner)if(!f.isDeclaration()&&&f!=lens)return fail("projection module contains another definition");
 for(auto &i:instructions(*lens)) {
  if(isa<DbgInfoIntrinsic>(i)||isa<GetElementPtrInst>(i)||isa<BitCastInst>(i)||isa<ReturnInst>(i))continue;
  auto *load=dyn_cast<LoadInst>(&i);
  if(load&&!load->isVolatile()&&!load->isAtomic()&&load->getType()->isPointerTy())continue;
  return fail("projection has effects or unsupported instructions");
 }
 auto *returned=dyn_cast<ReturnInst>(lens->getEntryBlock().getTerminator());
 auto *record=returned?dyn_cast_or_null<GetElementPtrInst>(returned->getReturnValue()):nullptr;
 if(!record||!isa<StructType>(record->getResultElementType()))return fail("projection must return an address of a record field");
 if(!fromArgument(record,lens))return fail("projection must derive from constructor arguments");
 // A shared LLVMContext renames identified IR structs while parsing another
 // module. Source debug identities survive that renaming. Opaque pointers
 // alone cannot distinguish two equally sized but unrelated record types.
 SmallVector<DIGlobalVariableExpression *,2> globals;table->getDebugInfo(globals);
 auto *scope=lens->getSubprogram();
 auto *declared=scope&&scope->getType()->getTypeArray().size()?
  recordType(dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[0])):nullptr;
 if(globals.size()!=1||!declared)return fail("source record declarations are required");
 auto *original=recordType(globals[0]->getVariable()->getType());
 if(!original||original->getName().empty()||original->getName()!=declared->getName()||
    original->getSizeInBits()!=declared->getSizeInBits())return fail("projection record differs from table");
 SmallVector<StoreInst *,4> stores;
 unsigned before=count(*root),blocks=root->size();json::Array calls;
 for(auto &i:instructions(*root)) {
  if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction())
   if(!callee->isIntrinsic())calls.push_back(callee->getName());
  auto *store=dyn_cast<StoreInst>(&i);
  if(!store||store->getValueOperand()->stripPointerCastsAndAliases()!=table)continue;
  if(store->isVolatile()||store->isAtomic())return fail("atomic/volatile table publication is unsupported");
  if(!isa<Argument>(getUnderlyingObject(store->getPointerOperand())))return fail("table store is not into a constructor argument");
  stores.push_back(store);
 }
 if(stores.empty())return fail("no direct operations store into an argument");
 for(auto &f:*module)if(!f.isDeclaration()&&&f!=root)return fail("source must be one extracted definition");
 if(!module->getModuleInlineAsm().empty()||!owner->getModuleInlineAsm().empty())return fail("module assembly requires its normal closure compiler");
 if(Linker::linkModules(*module,std::move(owner)))return fail("projection link failed");
 lens=module->getFunction(lensName);
 returned=cast<ReturnInst>(lens->getEntryBlock().getTerminator());record=cast<GetElementPtrInst>(returned->getReturnValue());
 if(record->getResultElementType()!=table->getValueType())return fail("linked projection record layout differs");
 root->setName(outputName);root->setLinkage(GlobalValue::ExternalLinkage);root->setVisibility(GlobalValue::DefaultVisibility);
 ebpfos::normalizeDebugLinkage(*root);
 root->setMemoryEffects(root->getMemoryEffects()|lens->getMemoryEffects());
 for(auto &argument:root->args()){argument.removeAttr(Attribute::WriteOnly);argument.removeAttr(Attribute::ReadNone);}
 unsigned added=0;
 for(auto *store:stores) {
  IRBuilder<> builder(store);SmallVector<Value *,8> args;
  for(auto &argument:root->args())args.push_back(&argument);
  auto *call=builder.CreateCall(lens,args);store->setOperand(0,call);
  unsigned previous=count(*root);InlineFunctionInfo info;
  auto result=InlineFunction(*call,info);
  if(!result.isSuccess())return fail("projection could not be inlined");
  added+=count(*root)-previous+1;
 }
 if(!lens->use_empty())return fail("projection escaped construction");lens->eraseFromParent();
 // The original table remains defined by the retained image. Never emit a
 // second object with the same identity or import its fault implementations.
 table->setInitializer(nullptr);table->setLinkage(GlobalValue::ExternalLinkage);
 if(auto *units=module->getNamedMetadata("llvm.dbg.cu"))for(auto *operand:units->operands())
  if(auto *unit=dyn_cast<DICompileUnit>(operand)){
   unit->replaceEnumTypes(nullptr);unit->replaceRetainedTypes(nullptr);
   unit->replaceGlobalVariables(nullptr);unit->replaceImportedEntities(nullptr);
  }
 ModuleAnalysisManager analyses;StripDeadDebugInfoPass().run(*module,analyses);
 if(verifyModule(*module,&errs()))return fail("lowered module is invalid");
 std::error_code error;raw_fd_ostream bitcode(output,error);if(error)return fail(error.message());
 WriteBitcodeToFile(*module,bitcode);bitcode.close();if(bitcode.has_error())return fail("bitcode write failed");
 raw_fd_ostream facts(report,error);if(error)return fail(error.message());
 facts<<formatv("{0:2}\n",json::Value(json::Object{{"source",sourceName.getValue()},{"output",outputName.getValue()},
  {"original_table",tableName.getValue()},{"projection",lensName.getValue()},{"replaced_stores",int64_t(stores.size())},
  {"source_instructions",before},{"result_instructions",count(*root)},{"projection_instructions",added},
  {"source_blocks",blocks},{"result_blocks",root->size()},{"original_calls",std::move(calls)},
  {"inferred_constructor",inferredFunction},{"inferred_table",inferredTable},{"publication",std::move(publication.stores)}}));
 facts.close();return facts.has_error()?fail("report write failed"):0;
}
