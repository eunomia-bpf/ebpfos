// SPDX-License-Identifier: GPL-2.0-only
// Package compiler-selected resident bodies as one ordinary libbpf object.
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "../../../runtime/link/entry_bpf.h"
#include "private_subprograms.h"
#include "returning_warnings.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/LegacyPassManager.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/IPO/AlwaysInliner.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <linux/bpf.h>
#include <map>
#include <set>
using namespace llvm;
static json::Value read(const char *path) {
  auto bytes = MemoryBuffer::getFile(path);
  if (!bytes) report_fatal_error("cannot read native component input");
  auto value = json::parse((*bytes)->getBuffer());
  if (!value) report_fatal_error("invalid native component JSON");
  return std::move(*value);
}
static std::string text(const json::Object &object, StringRef key) {
  auto value = object.getString(key);
  if (!value || value->empty()) report_fatal_error("missing native component name");
  return value->str();
}
// Skip a private frame when its first two comparisons prove the call
// returns without effects. The unsigned comparison excludes
// negative differences, which may require a corrective write.
static void guardPrivateReturn(Function &f) {
  using namespace PatternMatch;
  if (!f.hasLocalLinkage() || f.isDeclaration() || f.isVarArg() || !f.hasOneUse()) return;
  auto *call=dyn_cast<CallInst>(*f.user_begin());
  if (!call || call->getCalledFunction()!=&f || !call->use_empty() ||
      call->getFunctionType()!=f.getFunctionType() ||
      call->hasOperandBundles() || call->isConvergent() || call->isMustTailCall() ||
      !call->getFunction()->getSection().starts_with("component/")) return;
  ICmpInst::Predicate op;
  auto &entry=f.getEntryBlock();
  auto *sign=dyn_cast<BranchInst>(entry.getTerminator());
  Value *delta;
  if (!sign || !sign->isConditional() ||
      !match(sign->getCondition(),m_ICmp(op,m_Value(delta),m_Zero())) ||
      op!=ICmpInst::ICMP_SLT) return;
  auto *range=sign->getSuccessor(1);
  auto *small=dyn_cast<BranchInst>(range->getTerminator());
  ConstantInt *limit;
  if (!small || !small->isConditional() || range->sizeWithoutDebug()!=2 ||
      small->getPrevNonDebugInstruction()!=small->getCondition() ||
      !match(small->getCondition(),m_ICmp(op,m_Specific(delta),m_ConstantInt(limit))) ||
      op!=ICmpInst::ICMP_ULT || limit->isNegative()) return;
  auto *exit=small->getSuccessor(0);
  if (!isa<ReturnInst>(exit->getFirstNonPHIOrDbg())) return;
  for (auto &i:entry.instructionsWithoutDebug()) {
    if (&i==delta || &i==sign || isa<GetElementPtrInst,ICmpInst>(i)) continue;
    if (auto *read=dyn_cast<LoadInst>(&i)) {
      if (!read->isSimple()) return;
    } else if (i.mayHaveSideEffects() || i.mayReadOrWriteMemory() ||
               !isSafeToSpeculativelyExecute(&i)) return;
  }

  Value *lhs,*rhs;
  if (!match(delta,m_Sub(m_Value(lhs),m_Value(rhs)))) return;
  auto *now=dyn_cast<Argument>(lhs);
  auto *load=dyn_cast<LoadInst>(rhs);
  if (!now || !load || load->getParent()!=&entry ||
      !now->hasAttribute(Attribute::NoUndef)) return;
  const auto &dl=f.getParent()->getDataLayout();
  unsigned bits=dl.getIndexTypeSizeInBits(load->getPointerOperandType());
  APInt inner(bits,0), outer(bits,0);
  auto *arg=dyn_cast<Argument>(
      load->getPointerOperand()->stripAndAccumulateInBoundsConstantOffsets(dl,inner));
  if (!arg || !arg->hasAttribute(Attribute::NoUndef) || arg->hasPointeeInMemoryValueAttr() ||
      call->isPassPointeeByValueArgument(arg->getArgNo()) ||
      arg->getType()!=load->getPointerOperandType()) return;
  auto *block=call->getParent(), *pred=block->getSinglePredecessor();
  // At a join there is no dominating field test to reuse. Read only the
  // direct constant-offset field at the original call, after either arm.
  // The callee retains its own checks and all of its writes.
  if (block->hasNPredecessorsOrMore(2) && block->getFirstNonPHIOrDbg()==call) {
    auto *field=dyn_cast<GetElementPtrInst>(load->getPointerOperand());
    if (!field || !field->hasAllConstantIndices() || field->getPointerOperand()!=arg) return;
    IRBuilder<> b(call);
    auto *address=field->clone();
    address->setOperand(0,call->getArgOperand(arg->getArgNo()));
    b.Insert(address);
    auto *prior=b.CreateAlignedLoad(load->getType(),address,load->getAlign());
    auto *diff=b.CreateSub(call->getArgOperand(now->getArgNo()),prior);
    auto *run=b.CreateICmpUGE(diff,limit);
    call->setTailCall(false);
    call->moveBefore(SplitBlockAndInsertIfThen(run,call,false));
    return;
  }

  // When the caller already checks for zero, extend its guard instead.
  BasicBlock *join;
  if (!pred || block->sizeWithoutDebug()!=2 ||
      !match(block->getTerminator(),m_UnconditionalBr(join)) || !join->phis().empty()) return;
  auto *guard=dyn_cast<BranchInst>(pred->getTerminator());
  if (!guard || !guard->isConditional() || guard->getSuccessor(1)!=block ||
      guard->getSuccessor(0)!=join) return;
  Value *value;
  if (!match(guard->getCondition(),m_ICmp(op,m_Value(value),m_Zero())) ||
      op!=ICmpInst::ICMP_EQ) return;
  auto *seen=dyn_cast<LoadInst>(value);
  if (!seen || !seen->isSimple() || seen->getParent()!=pred ||
      seen->getNextNonDebugInstruction()!=guard->getCondition() ||
      guard->getPrevNonDebugInstruction()!=guard->getCondition()) return;

  if (load->getType()!=seen->getType() ||
      load->getPointerOperandType()!=seen->getPointerOperandType()) return;
  auto *base=call->getArgOperand(arg->getArgNo())
                 ->stripAndAccumulateInBoundsConstantOffsets(dl,inner);
  if (seen->getPointerOperand()->stripAndAccumulateInBoundsConstantOffsets(dl,outer)!=base ||
      inner!=outer) return;
  IRBuilder<> b(guard);
  auto *diff=b.CreateSub(call->getArgOperand(now->getArgNo()),seen);
  auto *skip=b.CreateICmpULT(diff,limit);
  guard->setCondition(b.CreateSelect(guard->getCondition(),b.getTrue(),skip));
  guard->setMetadata(LLVMContext::MD_prof,nullptr);
}

// A private wrapper may guard some work and then forward its arguments.
// Keep the writes in their original owner, but let the caller skip that
// frame entirely on the direct path. Move the test, never repeat its load.
static void splitGuardedForwarder(Function &wrapper) {
  if (!wrapper.hasLocalLinkage() || !wrapper.hasOneUse() || wrapper.size()!=3 ||
      !wrapper.getReturnType()->isVoidTy() || wrapper.isVarArg()) return;
  auto *call=dyn_cast<CallInst>(*wrapper.user_begin());
  if (!call || call->getCalledFunction()!=&wrapper || call->isMustTailCall() ||
      call->hasOperandBundles() || call->isConvergent() ||
      !call->getFunction()->getSection().starts_with("component/"))
    return;
  auto &entry=wrapper.getEntryBlock();
  auto *guard=dyn_cast<BranchInst>(entry.getTerminator());
  if (!guard || !guard->isConditional()) return;
  auto *join=guard->getSuccessor(0), *work=guard->getSuccessor(1);
  if (!isa<ReturnInst>(join->getTerminator())) std::swap(join,work);
  auto *ret=dyn_cast<ReturnInst>(join->getTerminator());
  auto *forward=dyn_cast<CallInst>(join->getFirstNonPHIOrDbg());
  if (!ret || !forward || join->sizeWithoutDebug()!=2 || !forward->use_empty() ||
      !forward->isTailCall() || forward->isMustTailCall() || forward->hasOperandBundles() ||
      forward->isConvergent() || forward->isUsedByMetadata() ||
      !forward->getCalledFunction() || !forward->getCalledFunction()->hasLocalLinkage() ||
      forward->arg_size()!=wrapper.arg_size() || work->getSingleSuccessor()!=join ||
      work->getSinglePredecessor()!=&entry) return;
  for (auto &arg:wrapper.args())
    if (forward->getArgOperand(arg.getArgNo())!=&arg || !arg.hasAttribute(Attribute::NoUndef) ||
        arg.hasPointeeInMemoryValueAttr() || call->isPassPointeeByValueArgument(arg.getArgNo())) return;

  auto *cmp=dyn_cast<ICmpInst>(guard->getCondition());
  if (!cmp || !cmp->hasOneUse() || cmp->isUsedByMetadata() || !isa<ConstantInt>(cmp->getOperand(1))) return;
  auto *load=dyn_cast<LoadInst>(cmp->getOperand(0));
  if (!load || !load->isSimple() || !load->hasOneUse() || load->isUsedByMetadata()) return;
  auto *field=dyn_cast<GetElementPtrInst>(load->getPointerOperand());
  if (!field || !field->hasAllConstantIndices() || !isa<Argument>(field->getPointerOperand()) ||
      field->getParent()!=&entry || load->getParent()!=&entry || cmp->getParent()!=&entry ||
      entry.sizeWithoutDebug()!=4 || isa<PHINode>(work->front())) return;

  auto *base=cast<Argument>(field->getPointerOperand());
  auto *address=field->clone();
  address->setOperand(0,call->getArgOperand(base->getArgNo()));
  address->setDebugLoc(call->getDebugLoc());
  address->insertBefore(call);
  load->setOperand(0,address);
  auto moveToCaller=[&](Instruction *inst) {
    inst->setDebugLoc(call->getDebugLoc());
    inst->moveBefore(call);
  };
  moveToCaller(load);
  moveToCaller(cmp);
  if (guard->getSuccessor(0)==join) cmp->setPredicate(cmp->getInversePredicate());
  BranchInst::Create(work,guard);
  guard->eraseFromParent();
  for (unsigned i=0;i<call->arg_size();++i) forward->setArgOperand(i,call->getArgOperand(i));
  forward->setTailCall(false);
  moveToCaller(forward);
  call->setTailCall(false);
  call->moveBefore(SplitBlockAndInsertIfThen(cmp,forward,false));
}

// Each C varargs call already supplies a complete physical operand list.
// Keep that list in its native import's BTF instead of asking a fixed BPF
// call descriptor to represent an ellipsis. The native relocation target,
// operand values, extension attributes and original function stay unchanged.
static void specializeVariadicImports(Module &module) {
  SmallVector<CallBase *,16> calls;
  for(Function &function:module)for(BasicBlock &block:function)for(Instruction &instruction:block)
    if(auto *call=dyn_cast<CallBase>(&instruction))
      if(auto *callee=call->getCalledFunction();callee && callee->isDeclaration() &&
          !callee->isIntrinsic() && callee->isVarArg())calls.push_back(call);
  DIBuilder debug(module,true);
  for(CallBase *call:calls) {
    Function *callee=call->getCalledFunction();
    component_link::describePrivateSubprogram(*callee,true);
    auto *scope=callee->getSubprogram();
    if(!scope || !scope->getType())continue;
    auto source=scope->getType()->getTypeArray();
    SmallVector<Type *,16> parameters;SmallVector<Metadata *,16> descriptions;
    descriptions.push_back(source.size()?source[0]:nullptr);
    bool represented=true;
    for(unsigned index=0;index<call->arg_size();++index) {
      Type *type=call->getArgOperand(index)->getType();parameters.push_back(type);
      if(index<callee->arg_size() && index+1<source.size())descriptions.push_back(source[index+1]);
      else if(type->isPointerTy())descriptions.push_back(debug.createPointerType(nullptr,64));
      else if(type->isIntegerTy())descriptions.push_back(debug.createBasicType(
          "__component_vararg_bits",type->getIntegerBitWidth(),dwarf::DW_ATE_unsigned));
      else {represented=false;break;}
    }
    if(!represented)continue;
    auto *physical=FunctionType::get(callee->getReturnType(),parameters,false);
    std::string target=ebpfos::nativeImportTarget(*callee).str();
    std::string name=ebpfos::nativeImportName(module,target,physical);
    auto *entry=module.getFunction(name);
    if(!entry) {
      entry=Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
      entry->copyAttributesFrom(callee);entry->setCallingConv(callee->getCallingConv());
      entry->setSection(".ksyms");entry->setDSOLocal(false);
      auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
      entry->setSubprogram(debug.createFunction(scope->getScope(),name,name,scope->getFile(),
          scope->getLine(),signature,scope->getScopeLine(),scope->getFlags(),DISubprogram::SPFlagZero));
      ebpfos::renameNativeImport(*entry,name,target);
    }
    call->setCalledFunction(entry);
  }
  debug.finalize();
}
static bool operationsMaps(Module &module, const json::Object &component,
 DIBuilder &debug, DIFile *file, DIType *integer, bool prefixed) {
  auto &context=module.getContext();auto *pointer=PointerType::getUnqual(context);
  // A standard BTF map definition is sufficient: the loader obtains the real
  // operations layout from the native VAR, never from this placeholder.
  auto *mapType = StructType::create(context,{pointer,pointer,pointer,pointer},"component_operations_map");
  SmallVector<Metadata *,4> fields;
  unsigned fieldIndex = 0;
  for (auto [name,value] : {std::pair<const char *,unsigned>{"type",BPF_MAP_TYPE_OPERATIONS},
                           {"key_size",4},{"value_size",1},{"max_entries",1}}) {
    auto *array = debug.createArrayType(uint64_t(value)*32,32,integer,
      debug.getOrCreateArray({debug.getOrCreateSubrange(0,value)}));
    auto *member = debug.createMemberType(file,name,file,1,64,64,64*fieldIndex++,DINode::FlagZero,
      debug.createPointerType(array,64));fields.push_back(member);
  }
  auto *mapDebug = debug.createStructType(file,"component_operations_map",file,1,256,64,
    DINode::FlagZero,nullptr,debug.getOrCreateArray(fields));
  std::set<std::string> markers;
  for (auto key : {"operations_tables","bindings"})
  if (auto *tables = component.getArray(key)) for (auto &value : *tables) {
    auto *table = value.getAsObject();if (!table) return false;
    auto path = table->getString("path");
    if (StringRef(key)=="operations_tables" && (!path || !path->empty())) {
      errs() << "nested operations table needs native BTF support\n";return false;
    }
    auto symbol = table->getString("symbol");
    if (!symbol) symbol = table->getString("table");
    auto marker = table->getString("marker");
    std::string name = marker ? marker->str() : symbol ? symbol->str() : "";
    if (name.empty() || !markers.insert(name).second) continue;
    if (prefixed) {
      auto *existing=module.getNamedGlobal(name);
      if(existing&&existing->getSection()==".maps")continue;
      name="__ops_"+name;
    }
    if(module.getNamedGlobal(name)){errs()<<"duplicate operations marker\n";return false;}
    auto *global = new GlobalVariable(module,mapType,false,GlobalValue::ExternalLinkage,
      ConstantAggregateZero::get(mapType),name);
    global->setSection(".maps");global->setAlignment(Align(8));
    global->addDebugInfo(debug.createGlobalVariableExpression(file,name,name,file,1,mapDebug,false));
  }
  return true;
}
static int packageIR(const char *catalog, const char *input, const char *output) {
  auto value = read(catalog);auto *component = value.getAsObject();if (!component) return 2;
  std::set<std::string> members, entries;
  for (auto key : {"members","entry_points"}) {
    auto *names = component->getArray(key);if (!names) return 2;
    for (auto &name : *names) {auto n = name.getAsString();if (!n) return 2;
      members.insert(n->str());if (StringRef(key)=="entry_points") entries.insert(n->str());}
  }
  LLVMContext context;SMDiagnostic diagnostic;auto module = parseIRFile(input,diagnostic,context);
  if (!module) {diagnostic.print("component",errs());return 2;}
  if (!StringRef(module->getTargetTriple()).starts_with("bpf")) {errs()<<"BPF IR required\n";return 2;}
  // Instruction lowering can introduce private always-inline definitions.
  // Fold them into their callers before cutting other component bodies;
  // they are source operations, not imports or extra calls at each site.
  std::set<std::string> inlineMembers;
  for (const auto &name : members) {
    auto *function=module->getFunction(name);
    if (!entries.count(name) && function && !function->isDeclaration() &&
        function->hasFnAttribute(Attribute::AlwaysInline)) inlineMembers.insert(name);
  }
  legacy::PassManager inlineOperations;
  inlineOperations.add(createAlwaysInlinerLegacyPass());
  inlineOperations.run(*module);
  // These private bodies have already become instructions in their holders.
  // Keeping an unused external copy can compile an invalid standalone use of
  // an always-inline helper (for example a constant-only allocation helper).
  // Entries and address-observed bodies still reach the backend normally.
  std::set<std::string> inlinedMembers;
  bool erased;
  do {
    erased=false;
    for (const auto &name : inlineMembers) {
      auto *function=module->getFunction(name);
      // LLVM may already have erased a local body after inlining its uses.
      if (!function) {inlinedMembers.insert(name);continue;}
      if (function->isDeclaration() || !function->use_empty()) continue;
      inlinedMembers.insert(name);function->eraseFromParent();erased=true;
    }
  } while (erased);
  std::map<std::string,Function *> roots;
  std::set<std::string> nativeEntries;
  SmallVector<Function *,16> remove;
  for (auto &function : *module) {
    std::string sectionName=function.getSection().str();
    StringRef section = sectionName;bool native = section.consume_front("component.native/");
    if (native) section = section.split('/').first;
    else {
      const char *source=rt_component_source(sectionName.c_str());
      if (!source) continue;
      section=source;
    }
    if (!members.count(section.str())) {
      // Another component's ABI root is not a program in this object.
      function.deleteBody();function.setSection("");continue;
    }
    if (entries.count(section.str())) {
      if (!roots.emplace(section.str(),&function).second) return 2;
      if (native) nativeEntries.insert(section.str());
    } else if (native) {
      errs()<<"package native internal members from their source receipt\n";return 2;
    } else if (!members.count(function.getName().str()) && function.use_empty()) remove.push_back(&function);
    else function.setSection(".text");
  }
  for (auto *function : remove) function->eraseFromParent();
  if (roots.size()!=entries.size()) {errs()<<"one existing ABI entry program required per entry point\n";return 2;}
  // Keep other components behind their existing imported declarations. Their
  // bodies must not be emitted as unrelated resident subprograms.
  std::set<Function *> programs;
  for (auto &[name,function] : roots) programs.insert(function);
  // Lowering adds subprograms after component discovery, including globals
  // with independently described scalar arguments. Keep every reachable
  // definition in the compiler product through final packaging.
  std::set<Function *> resident = programs;
  for (auto &name : members)
    if (auto *function = module->getFunction(name); function && !function->isDeclaration())
      resident.insert(function);
  SmallVector<Function *, 16> pending(resident.begin(), resident.end());
  SmallPtrSet<Value *, 32> visited;
  while (!pending.empty()) {
    Function *caller = pending.pop_back_val();
    SmallVector<Value *, 32> operands;
    for (auto &block : *caller) for (auto &instruction : block)
      for (auto &operand : instruction.operands()) operands.push_back(operand.get());
    while (!operands.empty()) {
      Value *value = operands.pop_back_val();
      if (!visited.insert(value).second) continue;
      if (auto *callee = dyn_cast<Function>(value->stripPointerCastsAndAliases())) {
        if (!callee->isDeclaration() && resident.insert(callee).second)
          pending.push_back(callee);
      } else if (auto *constant = dyn_cast<Constant>(value)) {
        for (auto &operand : constant->operands()) operands.push_back(operand.get());
      }
    }
  }
  // Earlier compiler inlining can erase a member before this packager sees
  // it. Resolve its actual caller chain to a body retained in this object.
  std::set<std::string> holders = inlinedMembers;
  for (Function *function : resident) holders.insert(function->getName().str());
  if (auto *calls = module->getNamedMetadata("ebpfos.inlined.calls")) {
    bool added;
    do {
      added = false;
      for (MDNode *call : calls->operands()) {
        if (call->getNumOperands() != 2) continue;
        auto *member = dyn_cast<MDString>(call->getOperand(0));
        auto *caller = dyn_cast<MDString>(call->getOperand(1));
        if (member && caller && holders.count(caller->getString().str()))
          added |= holders.insert(member->getString().str()).second;
      }
    } while (added);
    for (const auto &name : members) {
      auto *function = module->getFunction(name);
      if (!entries.count(name) && holders.count(name) &&
          (!function || function->isDeclaration())) inlinedMembers.insert(name);
    }
  }
  for (auto &name : members) {
    if (nativeEntries.count(name) || inlinedMembers.count(name)) continue;
    auto *function = module->getFunction(name);
    if (!function || function->isDeclaration()) {errs()<<"missing member body: "<<name<<"\n";return 2;}
    if (!entries.count(name) || roots[name] != function) function->setSection(".text");
    function->setLinkage(GlobalValue::ExternalLinkage);
    function->removeFnAttr(Attribute::AlwaysInline);function->addFnAttr(Attribute::NoInline);
    if (auto *s = function->getSubprogram();s && s->isLocalToUnit()) {
      auto flags = DISubprogram::DISPFlags(s->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit);
      auto *replacement = DISubprogram::getDistinct(context,s->getScope(),s->getName(),s->getLinkageName(),
        s->getFile(),s->getLine(),s->getType(),s->getScopeLine(),s->getContainingType(),s->getVirtualIndex(),
        s->getThisAdjustment(),s->getFlags(),flags,s->getUnit(),s->getTemplateParams(),s->getDeclaration(),
        s->getRetainedNodes(),s->getThrownTypes(),s->getAnnotations(),s->getTargetFuncName());
      ebpfos::rebaseDebugSubprogram(*function,replacement);
    }
  }
  for (auto &function : *module) if (!function.isDeclaration() &&
      !resident.count(&function)) {
    function.deleteBody();function.setSection("");
    function.setLinkage(GlobalValue::ExternalLinkage);
  }
  for (auto &function : *module) splitGuardedForwarder(function);
  for (auto &function : *module) guardPrivateReturn(function);
  specializeVariadicImports(*module);
  // Retained lowered units can still carry ordinary native declarations.
  // Describe their existing boundary just as Source extraction does, so
  // LLVM emits the extern DATASEC records consumed by libbpf.
  for (auto &function : *module) if (function.isDeclaration() && !function.isIntrinsic()) {
    function.setSection(".ksyms");function.setDSOLocal(false);
    function.setVisibility(GlobalValue::DefaultVisibility);
    if (!function.hasExternalWeakLinkage()) function.setLinkage(GlobalValue::ExternalLinkage);
    component_link::describePrivateSubprogram(function, true);
    // A genuine source declaration can retain its C basename after LLVM
    // gives the actual native import a private suffix. BTF must describe
    // the emitted ELF symbol while retaining the existing native-name tag.
    ebpfos::renameNativeImport(function, function.getName(), ebpfos::nativeImportTarget(function));
  }
  for (auto *function : resident) {
    if (!function->hasLocalLinkage()) continue;
    if (function->hasPrivateLinkage()) function->setLinkage(GlobalValue::InternalLinkage);
    ebpfos::normalizeDebugLinkage(*function);
    component_link::describePrivateSubprogram(*function);
  }
  {
    std::map<std::string,SmallVector<std::string,4>> tags;
    std::set<std::pair<std::string,std::string>> seen;
    // Retain each load root's exact source callable even when the original
    // field is NULL and supplies no resident native symbol to look up.
    for(auto &[name,root]:roots) {
      if(nativeEntries.count(name))continue;
      auto *scope=root->getSubprogram();if(!scope)continue;
      tags[root->getName().str()].push_back("component.entry/"+name);
    }
    for(auto key:{"entry_bindings","callable_bindings"})
    if(auto *bindings=component->getArray(key))for(auto &value:*bindings) {
      auto *binding=value.getAsObject();if(!binding)return 2;
      auto name=text(*binding,"function"),target=text(*binding,"target");
      if(!entries.count(name)){errs()<<"target binding is not an entry\n";return 2;}
      if(name==target||nativeEntries.count(name)||!seen.emplace(name,target).second)continue;
      tags[name].push_back("component.target/"+target);
    }
    for(auto &[name,added]:tags) {
      auto *function=module->getFunction(name);auto *scope=function?function->getSubprogram():nullptr;
      if(!scope){errs()<<"entry binding needs source BTF\n";return 2;}
      ebpfos::declareDebugTags(*function,"btf_decl_tag",added);
    }
  }
  if ((component->getArray("operations_tables") && !component->getArray("operations_tables")->empty()) ||
      (component->getArray("bindings") && !component->getArray("bindings")->empty())) {
    DIBuilder debug(*module);auto *file=debug.createFile("component-operations",".");
    debug.createCompileUnit(dwarf::DW_LANG_C11,file,"LLVM component packager",false,"",0);
    auto *integer=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
    if(!operationsMaps(*module,*component,debug,file,integer,true))return 2;
    debug.finalize();
  }
  // Clang replaces unobserved scalar operands with poison. Independently
  // checked global subprograms still require a scalar at their ABI entry;
  // choose zero only when the defined callee never observes that formal.
  for(auto &function:*module)for(auto &block:function)for(auto &instruction:block)
    if(auto *call=dyn_cast<CallBase>(&instruction))if(auto *callee=call->getCalledFunction();callee&&!callee->isDeclaration())
      for(unsigned i=0;i<call->arg_size()&&i<callee->arg_size();++i) {
        auto *value=call->getArgOperand(i);
        if(value->getType()->isIntegerTy()&&callee->getArg(i)->use_empty()&&
            (isa<PoisonValue>(value)||isa<UndefValue>(value)))
          call->setArgOperand(i,ConstantInt::get(value->getType(),0));
      }
  
  std::error_code error;raw_fd_ostream file(output,error);if (error) return 2;
  WriteBitcodeToFile(*module,file);return 0;
}
int main(int argc, char **argv) {
  if (argc == 5 && StringRef(argv[1])=="--warning-sites")
    return component_link::warnings::lower(argv[2],argv[3],argv[4]);
  if (argc == 5 && StringRef(argv[1])=="--ir") return packageIR(argv[2],argv[3],argv[4]);
  if (argc != 4 || StringRef(argv[1]).starts_with("--")) {
    errs() << "native-component COMPONENT_JSON VERSIONS_JSON OUTPUT_BC\n"
              "native-component --ir COMPONENT_JSON INPUT_BC OUTPUT_BC\n"
              "native-component --warning-sites INPUT_BC SITES_TSV OUTPUT_BC\n";
    return 2;
  }
  auto componentValue = read(argv[1]), versionsValue = read(argv[2]);
  auto *component = componentValue.getAsObject(), *versions = versionsValue.getAsObject();
  if (!component || !versions) return 2;
  auto moduleName = text(*versions,"module");
  auto *generations = versions->getArray("versions");
  if (!generations || generations->size() != 1) {errs() << "one component generation required\n";return 2;}
  auto *generation = (*generations)[0].getAsObject();
  auto *entries = generation ? generation->getArray("entries") : nullptr;
  if (!entries) return 2;
  std::map<std::string,std::string> targets;
  for (auto &value : *entries) {
    auto *entry = value.getAsObject();if (!entry) return 2;
    if (!targets.emplace(text(*entry,"source"),text(*entry,"target")).second) {
      errs() << "duplicate native source member\n";return 2;
    }
  }
  std::set<std::string> members, entryPoints;
  for (auto key : {"members","entry_points"}) {
    auto *names = component->getArray(key);if (!names) return 2;
    for (auto &name : *names) {auto value = name.getAsString();if (!value) return 2;members.insert(value->str());
      if (StringRef(key) == "entry_points") entryPoints.insert(value->str());}
  }
  std::set<std::string> supplied;for (auto &[name,target] : targets) supplied.insert(name);
  if (members.empty() || entryPoints.empty() || supplied != members) {errs() << "incomplete native component member set\n";return 2;}
  LLVMContext context;Module module("native component",context);
  module.setTargetTriple("bpfel");module.setDataLayout("e-m:e-p:64:64-i64:64-n32:64-S128");
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  DIBuilder debug(module);auto *file = debug.createFile("native-component",".");
  debug.createCompileUnit(dwarf::DW_LANG_C11,file,"LLVM native component packager",false,"",0);
  auto *integer = debug.createBasicType("int",32,dwarf::DW_ATE_signed);
  auto *pointer = PointerType::getUnqual(context);
  auto *signature = FunctionType::get(Type::getInt32Ty(context),{pointer},false);
  unsigned index = 0;
  SmallVector<Metadata *,8> nativeMembers;
  for (auto &[name,target] : targets) if (!entryPoints.count(name))
    nativeMembers.push_back(MDNode::get(context,{MDString::get(context,"btf_decl_tag"),
      MDString::get(context,"component.native.member/"+name+"/"+moduleName+":"+target)}));
  for (auto &[name,target] : targets) {
    if (!entryPoints.count(name)) continue;
    auto *function = Function::Create(signature,GlobalValue::ExternalLinkage,"member"+std::to_string(index++),module);
    function->setSection("component.native/"+name+"/"+moduleName+":"+target);
    // Native libbpf loads zero instructions. This ELF root is a descriptor,
    // never an adapter to, or substitute for, the source-built native body.
    auto *contextType = debug.createPointerType(nullptr,64);
    auto *scope = debug.createFunction(file,function->getName(),function->getName(),file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({integer,contextType})),
      1,DINode::FlagZero,DISubprogram::SPFlagDefinition,nullptr,nullptr,nullptr,
      debug.getOrCreateArray(nativeMembers));
    nativeMembers.clear();
    function->setSubprogram(scope);
    debug.createParameterVariable(scope,"ctx",1,file,1,contextType,true);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    builder.SetCurrentDebugLocation(DILocation::get(context,1,1,scope));
    builder.CreateRet(builder.getInt32(0));
  }
  if (!operationsMaps(module,*component,debug,file,integer,false)) return 2;
  auto *license = ConstantDataArray::getString(context,"GPL");
  auto *global = new GlobalVariable(module,license->getType(),false,GlobalValue::ExternalLinkage,license,"LICENSE");
  global->setSection("license");debug.finalize();
  
  std::error_code error;raw_fd_ostream output(argv[3],error);if (error) return 2;
  WriteBitcodeToFile(module,output);
}
