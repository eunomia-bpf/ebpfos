// SPDX-License-Identifier: GPL-2.0-only
// Emit finite, returning implementations without replacing the source ABI.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "../idioms/returning_call_steps.h"
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Root("function", cl::Required), Output("out", cl::Required);
static cl::opt<unsigned> Quantum("quantum", cl::init(1));
static cl::list<std::string> Callees("callee", cl::ZeroOrMore,
    cl::desc("Source callee whose calls also use returning steps (repeatable)"));

static void describe(Function &step, Function &source, const ebpfos::returning_steps::Plan &plan) {
  Module &module = *step.getParent();
  DIBuilder debug(module, true);
  auto *old = source.getSubprogram();
  auto *file = old ? old->getFile() : debug.createFile("returning_steps", ".");
  auto *unit = old ? old->getUnit() : debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM returning steps", false, "", 0);
  auto *word = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
  auto *pointer = debug.createPointerType(nullptr, 64);
  SmallVector<Metadata *, 64> members;
  for (unsigned i = 0; i < plan.fields.size(); ++i) {
    Type *type = plan.fields[i];
    DIType *field = type->isPointerTy() ? static_cast<DIType *>(pointer) :
        static_cast<DIType *>(debug.createBasicType("saved integer", type->getIntegerBitWidth(), dwarf::DW_ATE_unsigned));
    members.push_back(debug.createMemberType(file, ("slot" + Twine(i)).str(), file, 1,
        type->isPointerTy() ? 64 : type->getIntegerBitWidth(), 64, i * 64, DINode::FlagZero, field));
  }
  auto *state = debug.createStructType(file, (source.getName() + ".continuation").str(), file, 1,
      plan.slots * 64, 64, DINode::FlagZero, nullptr, debug.getOrCreateArray(members));
  SmallVector<Metadata *, 8> types{word};
  auto sourceTypes = old && old->getType() ? old->getType()->getTypeArray() : DITypeRefArray();
  for (unsigned i = 0; i < source.arg_size(); ++i) {
    Type *type = source.getArg(i)->getType();
    types.push_back(sourceTypes.size() == source.arg_size() + 1 ? sourceTypes[i + 1] :
        type->isPointerTy() ? static_cast<DIType *>(pointer) :
        static_cast<DIType *>(debug.createBasicType("argument integer", type->getIntegerBitWidth(), dwarf::DW_ATE_unsigned)));
  }
  types.push_back(debug.createPointerType(state, 64));
  auto *scope = debug.createFunction(file, step.getName(), step.getName(), file, 1,
      debug.createSubroutineType(debug.getOrCreateTypeArray(types)), 1,
      DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
  scope->replaceUnit(unit); step.setSubprogram(scope);
  SmallVector<Metadata *, 8> variables;
  for (unsigned i = 0; i < step.arg_size(); ++i) {
    auto *argument = step.getArg(i);
    DILocalVariable *original = nullptr;
    SmallVector<Metadata *, 8> annotations;
    auto inspect = [&](DILocalVariable *variable) {
      if (i < source.arg_size() && variable->getScope() == old &&
          variable->getArg() == i + 1 && variable->getType() == types[i + 1]) {
        if (!original) original = variable;
        if (auto *array = variable->getAnnotations().get())
          for (const MDOperand &operand : array->operands())
            if (!llvm::is_contained(annotations, operand.get())) annotations.push_back(operand.get());
      }
    };
    if (old) for (DINode *node : old->getRetainedNodes())
      if (auto *variable = dyn_cast<DILocalVariable>(node)) inspect(variable);
    for (Instruction &inst : instructions(source))
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&inst)) inspect(value->getVariable());
    if (original) argument->setName(original->getName());
    else if (!argument->hasName()) argument->setName("argument" + Twine(i));
    // Appending the record leaves source parameter indices unchanged. Retain
    // their checked nullability/address contracts, including compiler-created
    // formal variables whose source local no longer describes the ABI.
    auto *variable = debug.createParameterVariable(scope, argument->getName(), i + 1, file, 1,
        cast<DIType>(types[i + 1]), true, DINode::FlagZero,
        debug.getOrCreateArray(annotations));
    variables.push_back(variable);
    debug.insertDbgValueIntrinsic(argument, variable, debug.createExpression(),
        DILocation::get(module.getContext(), 1, 1, scope), &*step.getEntryBlock().getFirstInsertionPt());
  }
  debug.finalizeSubprogram(scope);
  debug.finalize();
  scope->replaceRetainedNodes(debug.getOrCreateArray(variables));
  for (Instruction &inst : instructions(step)) inst.setDebugLoc(DILocation::get(module.getContext(), 1, 1, scope));
}

static ebpfos::returning_steps::Child emit(Function *source,
    const DenseMap<Function *, ebpfos::returning_steps::Child> &children, bool groupRoot) {
  Module *module = source->getParent();
  LLVMContext &context = module->getContext();
  if (source->isDeclaration() || source->isVarArg() || source->arg_size() > 4 ||
      (!source->getReturnType()->isVoidTy() && (!source->getReturnType()->isIntegerTy() || source->getReturnType()->getIntegerBitWidth() > 64))) {
    report_fatal_error("unsupported_source_interface");
  }
  for (Argument &argument : source->args())
    if (!argument.getType()->isPointerTy() &&
        (!argument.getType()->isIntegerTy() || argument.getType()->getIntegerBitWidth() > 64))
      report_fatal_error("unsupported_argument_type");
  for (unsigned i = 0; i < source->arg_size(); ++i)
    for (auto kind : {Attribute::ByVal, Attribute::InAlloca, Attribute::Preallocated})
      if (source->hasParamAttribute(i, kind)) report_fatal_error("call_owned_argument_storage");
  if (module->getFunction((source->getName() + ".step").str()))
    report_fatal_error("returning_implementation_already_exists");
  SmallVector<Type *, 8> parameters;
  for (Argument &argument : source->args()) parameters.push_back(argument.getType());
  parameters.push_back(PointerType::getUnqual(context));
  auto *step = Function::Create(FunctionType::get(Type::getInt64Ty(context), parameters, false),
      GlobalValue::ExternalLinkage, source->getName() + ".step", *module);
  ValueToValueMapTy map;
  for (unsigned i = 0; i < source->arg_size(); ++i) {
    map[source->getArg(i)] = step->getArg(i);
    step->getArg(i)->setName(source->getArg(i)->getName());
  }
  step->getArg(source->arg_size())->setName("continuation");
  SmallVector<ReturnInst *, 8> returns;
  CloneFunctionInto(step, source, map, CloneFunctionChangeType::LocalChangesOnly, returns);
  // Source return attributes/debug and memory promises do not describe a
  // status-returning implementation that also writes a continuation record.
  step->setAttributes(AttributeList());
  for (unsigned i = 0; i < source->arg_size(); ++i) {
    step->addParamAttrs(i, AttrBuilder(context, source->getAttributes().getParamAttrs(i)));
    // A source argument can now survive a physical return in the private
    // record. The whole source call did not capture it, but a step does.
    step->removeParamAttr(i, Attribute::NoCapture);
  }
  step->setCallingConv(CallingConv::C);
  for (ReturnInst *ret : returns) {
    IRBuilder<> builder(ret);
    Value *result = ret->getReturnValue() ? builder.CreateZExtOrTrunc(ret->getReturnValue(), builder.getInt64Ty()) : builder.getInt64(0);
    builder.CreateRet(result); ret->eraseFromParent();
  }
  auto &record = *step->getArg(source->arg_size());
  auto calls = ebpfos::returning_steps::lowerCalls(*step, record, children);
  if (!calls.error.empty()) report_fatal_error(StringRef(calls.error));
  auto plan = ebpfos::returning_steps::cut(*step, record);
  if (!plan) report_fatal_error(StringRef(plan.error));
  unsigned ownSlots = plan.slots;
  ebpfos::returning_steps::finishCalls(*step, record, plan, calls);
  for (auto &frame : calls.frames) {
    outs() << "call_frame," << source->getName() << ',' << frame.source->getName()
           << ',' << ownSlots * 8 << ',' << frame.child.plan.slots * 8
           << ',' << frame.resumePhase << '\n';
    ownSlots += frame.child.plan.slots;
  }
  describe(*step, *source, plan);
  Function *selected = step;
  if (groupRoot && Quantum > 1) {
    auto *group = Function::Create(step->getFunctionType(), GlobalValue::ExternalLinkage,
        source->getName() + ".group", *module);
    for (unsigned i = 0; i < source->arg_size(); ++i) {
      group->addParamAttrs(i, AttrBuilder(context, source->getAttributes().getParamAttrs(i)));
      group->removeParamAttr(i, Attribute::NoCapture);
    }
    IRBuilder<> builder(BasicBlock::Create(context, "entry", group));
    SmallVector<Value *, 8> arguments;
    for (Argument &argument : group->args()) arguments.push_back(&argument);
    for (unsigned i = 0; i < Quantum; ++i) {
      Value *status = builder.CreateCall(step, arguments);
      if (i + 1 == Quantum) { builder.CreateRet(status); break; }
      auto *complete = BasicBlock::Create(context, "complete", group);
      auto *next = BasicBlock::Create(context, "next", group);
      builder.CreateCondBr(builder.CreateICmpNE(status, builder.getInt64(0)), complete, next);
      builder.SetInsertPoint(complete); builder.CreateRet(status); builder.SetInsertPoint(next);
    }
    group->addFnAttr(Attribute::NoInline); describe(*group, *source, plan); selected = group;
  }
  SmallVector<Metadata *, 64> fieldTypes;
  for (Type *type : plan.fields) fieldTypes.push_back(ConstantAsMetadata::get(UndefValue::get(type)));
  auto *description = MDNode::get(context, {
      MDString::get(context, source->getName()),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), plan.slots)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), plan.loops + 1)),
      MDNode::get(context, fieldTypes)});
  step->setMetadata("ebpfos.returning-steps", description);
  selected->setMetadata("ebpfos.returning-steps", description);
  outs() << "source,step,record_bytes,source_loops,cuts,quantum\n" << source->getName() << ','
         << selected->getName() << ',' << plan.slots * 8 << ',' << plan.loops << ',' << plan.cuts << ',' << (groupRoot ? Quantum : 1) << '\n';
  outs() << "source_null_checks," << source->getName() << ',' << plan.sourceChecks << '\n';
  outs() << "relative_cursors," << source->getName() << ',' << plan.relativeCursors << '\n';
  outs() << "prefix_locals," << source->getName() << ',' << plan.prefixLocals << '\n';
  return {step, plan};
}

// Close contracts only over the emitted private call graph, never over the
// partial set of original Linux callers. Every future BPF caller must satisfy
// the same L1 contract. These tags supply no LLVM optimization assumption.
static void describeCallContracts(Module &module) {
  auto &context = module.getContext();
  for (Function &function : module) {
    if (!function.getMetadata("ebpfos.returning-steps") || !function.getSubprogram()) continue;
    SmallPtrSet<CallBase *, 8> calls;
    bool closed = !function.use_empty();
    for (Use &use : function.uses()) {
      auto *call = dyn_cast<CallBase>(use.getUser());
      if (!call || !call->isCallee(&use) || call->getCalledFunction() != &function ||
          call->getFunctionType() != function.getFunctionType()) { closed = false; break; }
      calls.insert(call);
    }
    SmallVector<Metadata *, 8> inferred;
    SmallVector<unsigned, 8> oldFacts;
    if (auto *old = function.getMetadata("ebpfos.returning.inferred-nonnull"))
      for (const MDOperand &operand : old->operands())
        oldFacts.push_back(cast<ConstantInt>(cast<ConstantAsMetadata>(operand.get())->getValue())->getZExtValue());
    DenseMap<DILocalVariable *, DILocalVariable *> variables;
    auto remap = [&](DILocalVariable *variable) {
      if (variable->getScope() != function.getSubprogram() || !variable->getArg()) return variable;
      unsigned index = variable->getArg() - 1;
      if (!function.getArg(index)->getType()->isPointerTy()) return variable;
      auto found = variables.find(variable);
      if (found != variables.end()) return found->second;
      SmallVector<Metadata *, 8> annotations;
      bool sourceContract = false;
      if (auto *array = variable->getAnnotations().get()) for (const MDOperand &operand : array->operands()) {
        auto *tuple = dyn_cast<MDNode>(operand.get());
        auto *kind = tuple && tuple->getNumOperands() == 2 ? dyn_cast<MDString>(tuple->getOperand(0)) : nullptr;
        auto *value = kind ? dyn_cast<MDString>(tuple->getOperand(1)) : nullptr;
        bool nonnull = kind && value && kind->getString() == "btf_decl_tag" && value->getString() == "arg:nonnull";
        if (nonnull && llvm::is_contained(oldFacts, index)) continue;
        sourceContract |= nonnull; annotations.push_back(operand.get());
      }
      bool all = closed;
      for (CallBase *call : calls) {
        bool known = false;
        if (auto *facts = call->getMetadata("ebpfos.returning.nonnull-arguments"))
          for (const MDOperand &operand : facts->operands())
            known |= cast<ConstantInt>(cast<ConstantAsMetadata>(operand.get())->getValue())->equalsInt(index);
        all &= known;
      }
      if (all && !sourceContract) {
        annotations.push_back(MDNode::get(context, {MDString::get(context, "btf_decl_tag"), MDString::get(context, "arg:nonnull")}));
        inferred.push_back(ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), index)));
        outs() << "step_nonnull," << function.getName() << ',' << index << ',' << calls.size() << '\n';
      }
      auto *updated = DILocalVariable::get(context, variable->getScope(), variable->getName(),
          variable->getFile(), variable->getLine(), variable->getType(), variable->getArg(),
          variable->getFlags(), variable->getAlignInBits(), MDNode::get(context, annotations));
      variables[variable] = updated; return updated;
    };
    SmallVector<Metadata *, 8> retained;
    for (DINode *node : function.getSubprogram()->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
    for (Instruction &inst : instructions(function)) {
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&inst)) value->setVariable(remap(value->getVariable()));
      for (DPValue &value : inst.getDbgValueRange()) value.setVariable(remap(value.getVariable()));
    }
    function.getSubprogram()->replaceRetainedNodes(MDNode::get(context, retained));
    function.setMetadata("ebpfos.returning.inferred-nonnull", inferred.empty() ? nullptr : MDNode::get(context, inferred));
  }
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  if (!Quantum || Quantum > 16) { errs() << "quantum must be 1..16\n"; return 2; }
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(argv[0], errs()); return 2; }
  SmallPtrSet<Function *, 8> requested, active;
  for (StringRef name : Callees) {
    Function *callee = module->getFunction(name);
    if (!callee || callee->isDeclaration()) { errs() << "missing_source_callee\n"; return 2; }
    requested.insert(callee);
  }
  Function *root = module->getFunction(Root);
  if (!root || root->isDeclaration()) { errs() << "missing_source_function\n"; return 2; }
  requested.insert(root);
  DenseMap<Function *, ebpfos::returning_steps::Child> children;
  std::function<void(Function *)> visit = [&](Function *source) {
    if (children.count(source)) return;
    if (Function *existing = module->getFunction((source->getName() + ".step").str())) {
      auto *description = existing->getMetadata("ebpfos.returning-steps");
      if (!description || description->getNumOperands() != 4 ||
          cast<MDString>(description->getOperand(0))->getString() != source->getName() ||
          existing->arg_size() != source->arg_size() + 1 ||
          !existing->getReturnType()->isIntegerTy(64))
        report_fatal_error("unsupported_existing_returning_interface");
      ebpfos::returning_steps::Plan plan;
      plan.slots = cast<ConstantInt>(cast<ConstantAsMetadata>(description->getOperand(1))->getValue())->getZExtValue();
      plan.loops = cast<ConstantInt>(cast<ConstantAsMetadata>(description->getOperand(2))->getValue())->getZExtValue() - 1;
      for (const MDOperand &operand : cast<MDNode>(description->getOperand(3))->operands())
        plan.fields.push_back(cast<ConstantAsMetadata>(operand.get())->getValue()->getType());
      if (plan.fields.size() != plan.slots ||
          !existing->getArg(source->arg_size())->getType()->isPointerTy())
        report_fatal_error("unsupported_existing_record_layout");
      for (unsigned i = 0; i < source->arg_size(); ++i)
        if (existing->getArg(i)->getType() != source->getArg(i)->getType())
          report_fatal_error("unsupported_existing_argument_type");
      children[source] = {existing, plan}; return;
    }
    if (!active.insert(source).second) report_fatal_error("recursive_suspended_calls");
    for (Instruction &inst : instructions(source))
      if (auto *call = dyn_cast<CallBase>(&inst))
        if (auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts()); requested.contains(callee))
          visit(callee);
    children[source] = emit(source, children, source == root);
    active.erase(source);
  };
  visit(root);
  describeCallContracts(*module);
  if (verifyModule(*module, &errs())) return 4;
  std::error_code code; raw_fd_ostream out(Output, code);
  if (code) { errs() << code.message() << '\n'; return 4; }
  WriteBitcodeToFile(*module, out);
}
