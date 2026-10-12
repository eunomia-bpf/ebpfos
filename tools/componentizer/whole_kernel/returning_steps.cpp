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
#include "../idioms/returning_loop_steps.h"
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required), Root("function", cl::Required), Output("out", cl::Required);
static cl::opt<unsigned> Quantum("quantum", cl::init(1));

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

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  if (!Quantum || Quantum > 16) { errs() << "quantum must be 1..16\n"; return 2; }
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(argv[0], errs()); return 2; }
  Function *source = module->getFunction(Root);
  if (!source || source->isDeclaration() || source->isVarArg() || source->arg_size() > 4 ||
      (!source->getReturnType()->isVoidTy() && (!source->getReturnType()->isIntegerTy() || source->getReturnType()->getIntegerBitWidth() > 64))) {
    errs() << "unsupported_source_interface\n"; return 2;
  }
  for (Argument &argument : source->args())
    if (!argument.getType()->isPointerTy() && !argument.getType()->isIntegerTy()) return 2;
  for (unsigned i = 0; i < source->arg_size(); ++i)
    for (auto kind : {Attribute::ByVal, Attribute::InAlloca, Attribute::Preallocated})
      if (source->hasParamAttribute(i, kind)) { errs() << "call_owned_argument_storage\n"; return 2; }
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
  auto plan = ebpfos::returning_steps::cut(*step, *step->getArg(source->arg_size()));
  if (!plan) { errs() << plan.error << '\n'; return 3; }
  describe(*step, *source, plan);
  Function *selected = step;
  if (Quantum > 1) {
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
  selected->setMetadata("ebpfos.returning-steps", MDNode::get(context, {
      MDString::get(context, source->getName()),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), plan.slots)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), plan.loops + 1))}));
  if (verifyModule(*module, &errs())) return 4;
  std::error_code code; raw_fd_ostream out(Output, code);
  if (code) { errs() << code.message() << '\n'; return 4; }
  WriteBitcodeToFile(*module, out);
  outs() << "source,step,record_bytes,source_loops,cuts,quantum\n" << source->getName() << ','
         << selected->getName() << ',' << plan.slots * 8 << ',' << plan.loops << ',' << plan.cuts << ',' << Quantum << '\n';
}
