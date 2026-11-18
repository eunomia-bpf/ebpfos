// SPDX-License-Identifier: GPL-2.0-only
#include "compiler_imports.h"
#include "call_witness.h"
#include "kernel_symbol_addresses.h"
#include "../btf/btf_debug_types.h"
#include "../whole_kernel/fixed_arity_calls.h"
#include "../component_link/unreachable_exits.h"
#include "../component_link/value_debug.h"
#include "../component_link/undefined_operand.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Verifier.h"
#include <fstream>
#include <iostream>
using namespace llvm;
using namespace ebpfos;
static void nativeVariadicRegisterABI() {
  // Five named inputs expose the R12 save; two expose the R3-R5 saves.
  // Declared 32-bit tails must retain their narrower source transport.
  for (unsigned named : {2U, 5U}) for (unsigned mode : {0U, 1U, 2U, 3U}) {
    LLVMContext context; Module module("variadic-register-abi", context);
    module.setTargetTriple(mode == 3 ? "x86_64-unknown-linux-gnu" : "bpfel");
    DIBuilder debug(module); auto *file = debug.createFile("varargs.c", "/");
    debug.createCompileUnit(dwarf::DW_LANG_C, file, "test", false, "", 0);
    auto *word = debug.createBasicType("unsigned long", 64, dwarf::DW_ATE_unsigned);
    SmallVector<Metadata *, 8> types(named + 1, word); types.push_back(nullptr);
    auto *logical = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
    auto *scope = debug.createFunction(file, "variadic", "variadic", file, 1,
        logical, 1, DINode::FlagZero, DISubprogram::SPFlagDefinition);
    auto *function = Function::Create(FunctionType::get(Type::getInt64Ty(context),
        SmallVector<Type *, 8>(named, Type::getInt64Ty(context)), true),
        GlobalValue::ExternalLinkage, "variadic", module);
    function->setSubprogram(scope);
    if (mode != 2) function->addFnAttr("bpf-native-varargs", "sysv-gpr");
    if (mode == 1) {
      function->addFnAttr("bpf-native-vararg-count", "1");
      function->addFnAttr("bpf-native-vararg-widths", "4");
    }
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    auto *list = builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(), 24));
    SmallVector<Type *, 1> overloads;
    if (Intrinsic::isOverloaded(Intrinsic::vastart)) overloads.push_back(builder.getPtrTy());
    builder.CreateCall(Intrinsic::getDeclaration(&module, Intrinsic::vastart, overloads), {list});
    builder.CreateRet(function->getArg(0));
    debug.finalize();
    assert(!verifyModule(module, &errs()));
    SmallVector<Instruction *, 8> body;
    for (Instruction &instruction : instructions(function)) body.push_back(&instruction);
    bool expected = mode < 2;
    assert(component_link::normalizeNativeVariadicRegisterABI(*function) == expected);
    assert(!component_link::normalizeNativeVariadicRegisterABI(*function));
    assert(function->arg_size() == named && function->isVarArg());
    unsigned index = 0;
    for (Instruction &instruction : instructions(function)) assert(body[index++] == &instruction);
    assert(index == body.size());
    auto physical = function->getSubprogram()->getType()->getTypeArray();
    assert(physical.size() == (expected ? (mode == 1 ? named + 3 : 8) : named + 2));
    if (expected) {
      assert(function->getMetadata("ebpfos.source.value-abi")->getOperand(0).get() == logical);
      assert(!physical[physical.size() - 1]);
      for (unsigned i = 0; i <= named; ++i) assert(physical[i] == types[i]);
      auto *tail = cast<DIBasicType>(physical[named + 1]);
      assert(tail->getEncoding() == dwarf::DW_ATE_unsigned);
      assert(tail->getSizeInBits() == (mode == 1 ? 32 : 64));
    }
    assert(!verifyModule(module, &errs()));
  }
  std::cout << "native_variadic_register_abi,1\n";
}
static void nativeSRetParameterABI() {
  for (unsigned mode : {0U, 1U, 2U, 3U}) {
    LLVMContext context; Module module("sret-parameter-abi", context);
    module.setTargetTriple("bpfel"); module.setDataLayout("e-p:64:64-i64:64-n32:64");
    DIBuilder debug(module); auto *file = debug.createFile("result.c", "/");
    debug.createCompileUnit(dwarf::DW_LANG_C, file, "test", false, "", 0);
    auto *word = debug.createBasicType("unsigned long", 64, dwarf::DW_ATE_unsigned);
    auto *integer = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
    auto *member = debug.createMemberType(file, "word", file, 1, 64, 64, 0,
        DINode::FlagZero, word);
    auto *record = debug.createStructType(file, "result", file, 1,
        mode == 3 ? 64 : 128, 64, DINode::FlagZero, nullptr,
        debug.getOrCreateArray({member}));
    auto *logical = debug.createSubroutineType(debug.getOrCreateTypeArray({record, integer}));
    auto *scope = debug.createFunction(file, "result", "result", file, 1,
        logical, 1, DINode::FlagZero, DISubprogram::SPFlagDefinition);
    auto *storage = StructType::get(context, {Type::getInt64Ty(context), Type::getInt64Ty(context)});
    auto *function = Function::Create(FunctionType::get(Type::getVoidTy(context),
        {PointerType::getUnqual(context), Type::getInt32Ty(context)}, false),
        GlobalValue::ExternalLinkage, "result", module);
    function->setSubprogram(scope);
    if (mode != 2) function->addParamAttr(0, Attribute::getWithStructRetType(context, storage));
    auto *parameter = debug.createParameterVariable(scope, "input", 1, file, 1, integer, true);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    builder.CreateStore(function->getArg(1), function->getArg(0));
    auto *end = builder.CreateRetVoid();
    debug.insertDbgValueIntrinsic(function->getArg(1), parameter, debug.createExpression(),
        DILocation::get(context, 1, 0, scope), end);
    debug.finalize();
    assert(!verifyModule(module, &errs()));
    SmallVector<Instruction *, 8> body;
    for (Instruction &instruction : instructions(function)) body.push_back(&instruction);
    if (mode == 1) assert(component_link::normalizeVoidResultABI(*function));
    bool expected = mode < 2;
    assert(component_link::normalizePrivateParameters(*function, nullptr, true) == expected);
    if (expected) {
      auto types = function->getSubprogram()->getType()->getTypeArray();
      assert(types.size() == 3 && !types[0] && types[2] == integer);
      auto *pointer = cast<DIDerivedType>(types[1]);
      assert(pointer->getTag() == dwarf::DW_TAG_pointer_type && pointer->getBaseType() == record);
      assert(function->getMetadata("ebpfos.source.value-abi")->getOperand(0).get() == logical);
      unsigned named = 0;
      for (auto *node : function->getSubprogram()->getRetainedNodes())
        if (auto *variable = dyn_cast<DILocalVariable>(node))
          if (variable->getArg() && !variable->getName().empty()) ++named;
      assert(named == 2);
      assert(!component_link::normalizePrivateParameters(*function, nullptr, true));
    }
    unsigned index = 0;
    for (Instruction &instruction : instructions(function)) assert(body[index++] == &instruction);
    assert(index == body.size() && !verifyModule(module, &errs()));
  }
  std::cout << "native_sret_parameter_abi,1\n";
}
static void promotedIncomingParameterABI() {
  for (unsigned mode : {0U, 1U, 2U, 3U, 4U, 5U, 6U, 7U, 8U, 9U,
                        10U, 11U, 12U, 13U, 14U, 15U, 16U, 17U, 18U,
                        19U, 20U, 21U, 22U, 23U, 24U, 25U}) {
    bool unknown = mode == 4;
    bool layoutOnly = mode == 0 || mode == 1 || mode >= 4;
    bool expected = layoutOnly && !unknown && mode != 6 && mode != 7 && mode != 8 && mode != 9 &&
        mode != 11 && mode != 12 && mode != 16 && mode != 17 &&
        mode != 21 && mode != 22 && mode != 23 && mode != 25;
    LLVMContext context; Module module("incoming-parameter-abi", context);
    module.setTargetTriple("x86_64-unknown-linux-gnu");
    module.setDataLayout("e-p:64:64-i64:64-n32:64");
    DIBuilder debug(module); auto *file = debug.createFile("incoming.c", "/");
    debug.createCompileUnit(dwarf::DW_LANG_C, file, "test", true, "", 0);
    auto *integer = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
    auto *wide = debug.createBasicType("unsigned long", 64, dwarf::DW_ATE_unsigned);
    auto *firstType = debug.createPointerType(integer, 64);
    auto *secondType = debug.createPointerType(wide, 64);
    auto *firstMember = debug.createMemberType(file, "first", file, 1, 64, 64, 0,
        DINode::FlagZero, firstType);
    auto *secondMember = debug.createMemberType(file, "second", file, 1, 64, 64, 64,
        DINode::FlagZero, secondType);
    SmallVector<Metadata *, 2> annotations;
    if (mode)
      annotations.push_back(MDTuple::get(context, {MDString::get(context, "btf_decl_tag"),
          MDString::get(context, mode == 3 ? "bpf:abi-align:3" : "bpf:abi-align:8")}));
    if (mode == 2)
      annotations.push_back(MDTuple::get(context, {MDString::get(context, "btf_decl_tag"),
          MDString::get(context, "__rcu")}));
    auto *record = DICompositeType::getDistinct(context, dwarf::DW_TAG_structure_type,
        "arguments", file, 1, file, nullptr, 128, 64, 0, DINode::FlagZero,
        debug.getOrCreateArray({firstMember, secondMember}), 0, nullptr, nullptr, "",
        nullptr, nullptr, nullptr, nullptr, nullptr, debug.getOrCreateArray(annotations));
    auto *recordPointer = debug.createPointerType(record, 64);
    auto *logical = debug.createSubroutineType(debug.getOrCreateTypeArray({integer, recordPointer, integer}));
    auto *rootScope = debug.createFunction(file, "promoted", "promoted", file, 1,
        logical, 1, DINode::FlagZero, DISubprogram::SPFlagDefinition);
    auto *ptr = PointerType::getUnqual(context); auto *i32 = Type::getInt32Ty(context);
    auto *root = Function::Create(FunctionType::get(i32, {ptr, ptr, i32}, false),
        GlobalValue::ExternalLinkage, "promoted", module);
    root->setSubprogram(rootScope);
    auto *sourceRecord = debug.createParameterVariable(rootScope, "object", 1, file, 1, recordPointer, true);
    auto *sourceScalar = debug.createParameterVariable(rootScope, "scalar", 2, file, 1, integer, true);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", root));
    auto *first = builder.CreateLoad(i32, root->getArg(0));
    auto *second = builder.CreateLoad(builder.getInt64Ty(), root->getArg(1));
    auto *sum = builder.CreateAdd(first, builder.CreateTrunc(second, i32));
    auto *end = builder.CreateRet(builder.CreateAdd(sum, root->getArg(2)));
    debug.insertDbgValueIntrinsic(UndefValue::get(ptr), sourceRecord, debug.createExpression(),
        DILocation::get(context, 1, 0, rootScope), end);
    debug.insertDbgValueIntrinsic(root->getArg(2), sourceScalar, debug.createExpression(),
        DILocation::get(context, 1, 0, rootScope), end);
    auto *callerScope = debug.createFunction(file, "caller", "caller", file, 2,
        logical, 2, DINode::FlagZero, DISubprogram::SPFlagDefinition);
    auto *caller = Function::Create(FunctionType::get(i32, {ptr, i32}, false),
        GlobalValue::ExternalLinkage, "caller", module);
    caller->setSubprogram(callerScope);
    auto *input = debug.createParameterVariable(callerScope, "object", 1, file, 2, recordPointer, true);
    builder.SetInsertPoint(BasicBlock::Create(context, "entry", caller));
    Value *object = caller->getArg(0);
    if (mode >= 10) {
      auto *provider = Function::Create(FunctionType::get(ptr, false), GlobalValue::ExternalLinkage,
          "object_provider", module);
      object = builder.CreateCall(provider);
      if (mode >= 19)
        cast<CallInst>(object)->addRetAttr(Attribute::getWithDereferenceableOrNullBytes(
            context, mode == 21 ? 8 : 16));
      cast<Instruction>(object)->setDebugLoc(DILocation::get(context, 2, 0, callerScope));
    }
    auto *a = builder.CreateLoad(ptr, object);
    auto *b = builder.CreateLoad(ptr, builder.CreateConstGEP1_64(builder.getInt8Ty(), object, 8));
    Value *actualFirst = unknown ? builder.CreateIntToPtr(caller->getArg(1), ptr) : a;
    Value *actualSecond = b;
    if (mode >= 5 && mode <= 9) {
      auto *providerType = FunctionType::get(ptr, false);
      if (mode == 8)
        actualSecond = builder.CreateCall(providerType,
            InlineAsm::get(providerType, "", "=r", true));
      else {
        auto *provider = Function::Create(providerType, GlobalValue::ExternalLinkage,
            "opaque_provider", module);
        actualSecond = builder.CreateCall(provider);
      }
      cast<Instruction>(actualSecond)->setDebugLoc(DILocation::get(context, 2, 0, callerScope));
      if (mode == 9) ebpfos::describeKoperation(*cast<CallInst>(actualSecond), 1);
    }
    auto *call = builder.CreateCall(root, {actualFirst, actualSecond, caller->getArg(1)});
    call->setDebugLoc(DILocation::get(context, 2, 0, callerScope));
    builder.CreateRet(call);
    debug.insertDbgValueIntrinsic(caller->getArg(0), input, debug.createExpression(),
        DILocation::get(context, 2, 0, callerScope), a);
    if (mode >= 5 && mode <= 9 && mode != 6) {
      auto *result = debug.createAutoVariable(callerScope, "second_value", file, 2, secondType);
      debug.insertDbgValueIntrinsic(actualSecond, result, debug.createExpression(),
          DILocation::get(context, 2, 0, callerScope), call);
      if (mode == 7) {
        auto *conflict = debug.createAutoVariable(callerScope, "conflicting_value", file, 2, firstType);
        debug.insertDbgValueIntrinsic(actualSecond, conflict, debug.createExpression(),
            DILocation::get(context, 2, 0, callerScope), call);
      }
    }
    if (mode >= 10 && mode < 24) {
      // An inline helper sees the address of the first pointer member,
      // while the caller retains the complete allocated record's C type.
      auto *viewType = mode == 14 ? recordPointer :
          debug.createPointerType(mode == 11 || mode == 16 || mode == 22 ? secondType : firstType, 64);
      auto *viewSignature = debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr, viewType}));
      bool sameActivation = mode == 12 || (mode >= 19 && mode <= 22);
      bool nested = (mode >= 15 && mode <= 18) || mode == 23;
      auto *viewScope = sameActivation ? callerScope : debug.createFunction(file, "inline_view", "",
          file, 3, viewSignature, 3, DINode::FlagZero, DISubprogram::SPFlagDefinition);
      auto *view = debug.createAutoVariable(viewScope, "member_view", file, 3, viewType);
      auto *where = DILocation::get(context, 2, 0, callerScope);
      auto *objectScope = callerScope;
      auto *objectLocation = where;
      if (nested) {
        objectScope = debug.createFunction(file, "outer_inline", "", file, 4,
            logical, 4, DINode::FlagZero, DISubprogram::SPFlagDefinition);
        objectLocation = DILocation::get(context, 4, 0, objectScope, where);
      }
      auto inlineView = [&] {
        auto *parent = nested && mode != 17 && mode != 23 ? objectLocation : where;
        auto *location = sameActivation ? where : DILocation::get(context, 3, 0, viewScope, parent);
        debug.insertDbgValueIntrinsic(object, view, debug.createExpression(), location, a);
      };
      bool aliasFirst = mode == 13 || mode == 18 || mode == 20;
      if (aliasFirst) inlineView();
      if (mode != 14) {
        auto *allocated = debug.createAutoVariable(objectScope, "allocated_object", file, 2, recordPointer);
        debug.insertDbgValueIntrinsic(object, allocated, debug.createExpression(), objectLocation, a);
      }
      if (!aliasFirst) inlineView();
    }
    if (mode >= 24) {
      auto *otherFirst = debug.createMemberType(file, "first", file, 1, 64, 64, 0,
          DINode::FlagZero, secondType);
      DIType *other = debug.createQualifiedType(dwarf::DW_TAG_const_type, record);
      if (mode == 25)
        other = debug.createStructType(file, "different", file, 1, 128, 64, DINode::FlagZero,
            nullptr, debug.getOrCreateArray({otherFirst, secondMember}));
      auto *plainView = debug.createMemberType(file, "plain", file, 1, 128, 64, 0,
          DINode::FlagZero, record);
      auto *otherView = debug.createMemberType(file, "other", file, 1, 128, 64, 0,
          DINode::FlagZero, other);
      auto *views = debug.createUnionType(file, "views", file, 1, 128, 64,
          DINode::FlagZero, debug.getOrCreateArray({plainView, otherView}));
      auto *allocated = debug.createAutoVariable(callerScope, "union_object", file, 2,
          debug.createPointerType(views, 64));
      debug.insertDbgValueIntrinsic(object, allocated, debug.createExpression(),
          DILocation::get(context, 2, 0, callerScope), a);
    }
    debug.finalize(); assert(!verifyModule(module, &errs()));
    SmallPtrSet<DIType *, 8> fields;
    assert((component_link::sourceFragmentField(record, 0, 64, fields) == firstType) == layoutOnly);
    SmallVector<Instruction *, 8> body;
    for (Instruction &instruction : instructions(root)) body.push_back(&instruction);
    component_link::PointerSourceDescriptions pointers(module);
    assert(component_link::normalizePrivateParameters(*root, &pointers, true) == expected);
    if (expected) {
      auto types = root->getSubprogram()->getType()->getTypeArray();
      assert(types.size() == 4 && types[1] == firstType && types[2] == secondType && types[3] == integer);
      assert(root->getMetadata("ebpfos.source.value-abi")->getOperand(0).get() == logical);
      assert(!component_link::normalizePrivateParameters(*root, &pointers, true));
    } else assert(root->getSubprogram()->getType() == logical);
    unsigned index = 0;
    for (Instruction &instruction : instructions(root)) assert(body[index++] == &instruction);
    assert(index == body.size() && call->getArgOperand(0) == actualFirst && call->getArgOperand(1) == actualSecond);
    assert(!verifyModule(module, &errs()));
  }
  std::cout << "promoted_incoming_parameter_abi,1\n";
}
static void undefinedPhiInputs() {
  LLVMContext context; Module module("undefined-phi-inputs", context);
  module.setTargetTriple("bpfel");
  IRBuilder<> builder(context);
  auto *function = Function::Create(FunctionType::get(builder.getInt32Ty(),
      {builder.getPtrTy(), builder.getInt32Ty(), builder.getInt1Ty()}, false),
      GlobalValue::ExternalLinkage, "merge", module);
  auto *entry = BasicBlock::Create(context, "entry", function);
  auto *left = BasicBlock::Create(context, "left", function);
  auto *right = BasicBlock::Create(context, "right", function);
  auto *merge = BasicBlock::Create(context, "merge", function);
  builder.SetInsertPoint(entry); builder.CreateCondBr(function->getArg(2), left, right);
  builder.SetInsertPoint(left); builder.CreateBr(merge);
  builder.SetInsertPoint(right); builder.CreateBr(merge);
  builder.SetInsertPoint(merge);
  auto *integer = builder.CreatePHI(builder.getInt32Ty(), 2);
  integer->addIncoming(UndefValue::get(builder.getInt32Ty()), left);
  integer->addIncoming(function->getArg(1), right);
  auto *pointer = builder.CreatePHI(builder.getPtrTy(), 2);
  pointer->addIncoming(UndefValue::get(builder.getPtrTy()), left);
  pointer->addIncoming(function->getArg(0), right);
  auto *poison = builder.CreatePHI(builder.getInt32Ty(), 2);
  poison->addIncoming(PoisonValue::get(builder.getInt32Ty()), left);
  poison->addIncoming(function->getArg(1), right);
  auto *wide = builder.CreatePHI(builder.getInt128Ty(), 2);
  wide->addIncoming(UndefValue::get(builder.getInt128Ty()), left);
  wide->addIncoming(ConstantInt::get(builder.getInt128Ty(), 1), right);
  builder.CreateRet(integer);
  assert(!verifyModule(module, &errs()));
  assert(component_link::materializeUndefinedPhiInputs(*function) == 2);
  assert(cast<ConstantInt>(integer->getIncomingValue(0))->isZero());
  assert(isa<ConstantPointerNull>(pointer->getIncomingValue(0)));
  assert(integer->getIncomingValue(1) == function->getArg(1));
  assert(pointer->getIncomingValue(1) == function->getArg(0));
  assert(isa<PoisonValue>(poison->getIncomingValue(0)));
  assert(isa<UndefValue>(wide->getIncomingValue(0)));
  assert(!component_link::materializeUndefinedPhiInputs(*function));
  assert(!verifyModule(module, &errs()));
  std::cout << "undefined_phi_inputs,1\n";
}
static void unreachablePointerReturn() {
  LLVMContext context;
  Module module("unreachable-pointer-return",context);
  IRBuilder<> builder(context);
  auto *forwarder=Function::Create(FunctionType::get(builder.getVoidTy(),false),
      GlobalValue::InternalLinkage,"forwarder",module);
  forwarder->addFnAttr(Attribute::NoReturn);
  builder.SetInsertPoint(BasicBlock::Create(context,"entry",forwarder));
  builder.CreateUnreachable();
  auto *operation=Function::Create(FunctionType::get(builder.getVoidTy(),false),
      GlobalValue::ExternalLinkage,"operation",module);
  operation->addFnAttr(Attribute::NoReturn);
  auto *root=Function::Create(FunctionType::get(builder.getPtrTy(),
      {builder.getInt32Ty(),builder.getPtrTy()},false),
      GlobalValue::ExternalLinkage,"pointer_result",module);
  auto *entry=BasicBlock::Create(context,"entry",root);
  auto *live=BasicBlock::Create(context,"live",root);
  auto *ordinary=BasicBlock::Create(context,"ordinary",root);
  auto *native=BasicBlock::Create(context,"native",root);
  auto *terminal=BasicBlock::Create(context,"terminal",root);
  builder.SetInsertPoint(entry);
  auto *choice=builder.CreateSwitch(root->getArg(0),live,3);
  choice->addCase(builder.getInt32(1),ordinary);
  choice->addCase(builder.getInt32(2),terminal);
  choice->addCase(builder.getInt32(3),native);
  builder.SetInsertPoint(live);
  auto *retained=builder.CreateRet(root->getArg(1));
  builder.SetInsertPoint(ordinary);
  auto *call=builder.CreateCall(forwarder);
  builder.CreateUnreachable();
  auto *ordinaryNative=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
      GlobalValue::ExternalLinkage,"ordinary_native",module);
  ordinaryNative->addFnAttr(Attribute::NoReturn);
  auto *returningOperation=Function::Create(FunctionType::get(builder.getInt64Ty(),false),
      GlobalValue::ExternalLinkage,"returning_operation",module);
  builder.SetInsertPoint(native);
  auto *value=builder.CreateCall(returningOperation);
  value->addFnAttr(Attribute::get(context,"ebpfos.koperation.func","2"));
  auto *nativeCall=builder.CreateCall(ordinaryNative,{value});
  nativeCall->setDoesNotReturn();
  builder.CreateUnreachable();
  builder.SetInsertPoint(terminal);
  auto *stop=builder.CreateCall(operation);
  stop->addFnAttr(Attribute::get(context,"ebpfos.koperation.func","1"));
  builder.CreateUnreachable();
  assert(!verifyModule(module,&errs()));
  assert(component_link::materializeUnreachableExits(module)==3);
  assert(live->getTerminator()==retained && retained->getReturnValue()==root->getArg(1));
  auto *completed=dyn_cast<ReturnInst>(ordinary->getTerminator());
  assert(completed && isa<ConstantPointerNull>(completed->getReturnValue()));
  auto *nativeCompleted=dyn_cast<ReturnInst>(native->getTerminator());
  assert(nativeCompleted && isa<ConstantPointerNull>(nativeCompleted->getReturnValue()));
  assert(nativeCall->getCalledFunction()==ordinaryNative && !nativeCall->doesNotReturn());
  assert(nativeCall->getArgOperand(0)==value && !value->doesNotReturn());
  assert(isa<ReturnInst>(forwarder->getEntryBlock().getTerminator()));
  assert(!call->doesNotReturn() && stop->doesNotReturn());
  assert(isa<UnreachableInst>(terminal->getTerminator()));
  assert(!component_link::materializeUnreachableExits(module));
  assert(!verifyModule(module,&errs()));
  std::cout<<"unreachable_pointer_return,1\n";
}
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  nativeVariadicRegisterABI();
  nativeSRetParameterABI();
  promotedIncomingParameterABI();
  undefinedPhiInputs();
  unreachablePointerReturn();
  auto *native=btf__new_empty();
  btf__set_pointer_size(native,8);
  int word=btf__add_int(native,"unsigned long",8,0);
  int record=btf__add_struct(native,"cell",8);
  btf__add_field(native,"data",word,0,0);
  int pointer=btf__add_ptr(native,record);
  int proto=btf__add_func_proto(native,word);
  btf__add_func_param(native,"cell",pointer);
  btf__add_func(native,"stock",BTF_FUNC_GLOBAL,proto);
  unsigned size=0;const void *bytes=btf__raw_data(native,&size);
  std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(bytes),size);
  btf__free(native);setenv("EBPFOS_TYPE_BTF",argv[1],1);
  unsigned errors=0;
  for (bool source : {false,true}) {
    LLVMContext context;Module module("fixed-arity",context);
    module.setDataLayout("e-p:64:64-i64:64-n32:64");
    auto *word=Type::getInt64Ty(context);
    auto *ptr=PointerType::getUnqual(context);
    auto *target=Function::Create(FunctionType::get(word,{ptr},true),
        GlobalValue::ExternalLinkage,"variadic_target",module);
    target->setSection(".ksyms");
    if(source)component_link::describePrivateSubprogram(*target,true);
    auto *owner=Function::Create(FunctionType::get(word,{ptr},false),
        GlobalValue::ExternalLinkage,"caller",module);
    auto *personality=Function::Create(FunctionType::get(Type::getInt32Ty(context),true),
        GlobalValue::ExternalLinkage,"personality",module);
    owner->setPersonalityFn(personality);
    IRBuilder<> b(BasicBlock::Create(context,"entry",owner));
    auto *defined=Function::Create(FunctionType::get(word,{word},true),
        GlobalValue::InternalLinkage,"defined",module);
    IRBuilder<> body(BasicBlock::Create(context,"entry",defined));
    body.CreateRet(defined->getArg(0));
    auto *bodyCall=b.CreateCall(defined,{b.getInt64(5)});
    auto *one=b.CreateCall(target,{owner->getArg(0)});
    SmallVector<Value *,2> arguments{owner->getArg(0),b.getInt64(7)};
    SmallVector<Value *,1> payload{b.getInt32(3)};
    SmallVector<OperandBundleDef,1> bundles{OperandBundleDef("deopt",payload)};
    auto *two=b.CreateCall(target->getFunctionType(),target,arguments,bundles);
    auto *other=b.CreateCall(target,{owner->getArg(0),ConstantPointerNull::get(ptr)});
    auto *normal=BasicBlock::Create(context,"normal",owner);
    auto *unwind=BasicBlock::Create(context,"unwind",owner);
    auto *invoke=b.CreateInvoke(target,normal,unwind,
        {owner->getArg(0),b.getInt64(9),b.getInt32(1)});
    b.SetInsertPoint(normal);b.CreateRet(invoke);
    b.SetInsertPoint(unwind);
    auto *landing=b.CreateLandingPad(StructType::get(context,{ptr,b.getInt32Ty()}),0);
    landing->setCleanup(true);b.CreateResume(landing);
    auto before=owner->getInstructionCount();
    bool pass=fixedArityCalls(module)==4 && fixedArityCalls(module)==0 &&
        bodyCall->getCalledFunction()==defined && defined->isVarArg() &&
        owner->getInstructionCount()==before && two->getNumOperandBundles()==1 &&
        invoke->getNormalDest()==normal && invoke->getUnwindDest()==unwind;
    std::set<Function *> clones;
    SmallVector<CallBase *,4> calls{one,two,other,invoke};
    for(CallBase *call : calls) {
      auto *callee=call->getCalledFunction();clones.insert(callee);
      auto *scope=callee->getSubprogram();
      pass &= !callee->isVarArg() && callee->arg_size()==call->arg_size() &&
          nativeImportTarget(*callee)=="variadic_target" && scope && scope->getType() &&
          scope->getType()->getTypeArray().size()==call->arg_size()+1 &&
          scope->getName()==callee->getName();
      if(scope && scope->getType()) for(unsigned i=1;i<scope->getType()->getTypeArray().size();++i)
        pass &= scope->getType()->getTypeArray()[i]!=nullptr;
    }
    pass &= clones.size()==4 && !verifyModule(module,&errs());
    errors+=!pass;std::cout<<"fixed_arity_"<<source<<','<<pass<<'\n';
  }
  {
    LLVMContext context;
    auto *id=ConstantInt::get(Type::getInt32Ty(context),17);
    auto *proto=ConstantInt::get(Type::getInt32Ty(context),23);
    auto *zero=ConstantInt::get(Type::getInt32Ty(context),0);
    auto *wide=ConstantInt::get(context,APInt::getOneBitSet(128,100));
    auto *idMD=ConstantAsMetadata::get(id),*protoMD=ConstantAsMetadata::get(proto);
    auto *zeroMD=ConstantAsMetadata::get(zero),*wideMD=ConstantAsMetadata::get(wide);
    auto *wrong=MDString::get(context,"not-an-id");
    struct Case {const char *name;Metadata *left,*right;ConstantInt *native,*prototype;};
    for(const Case &item:{
        Case{"entry_ids_both",idMD,protoMD,id,proto},
        Case{"entry_ids_missing_native",nullptr,protoMD,nullptr,proto},
        Case{"entry_ids_wrong_native",wrong,protoMD,nullptr,proto},
        Case{"entry_ids_missing_proto",idMD,nullptr,id,nullptr},
        Case{"entry_ids_wrong_proto",idMD,wrong,id,nullptr},
        Case{"entry_ids_zero_and_wide",zeroMD,wideMD,zero,wide},
        Case{"entry_ids_wide_and_zero",wideMD,zeroMD,wide,zero}}) {
      auto *record=MDNode::get(context,{MDString::get(context,""),
          MDString::get(context,""),item.left,item.right});
      auto ids=nativeEntryIds(*record);
      bool pass=ids.first==item.native && ids.second==item.prototype;
      errors+=!pass;std::cout<<item.name<<','<<pass<<'\n';
    }
  }
  for(StringRef test:{"exact","flavored","wrong_section","definition","varargs",
      "wrong_convention","wrong_width","missing_debug","wrong_pointee",
      "missing_native","existing_record","inconsistent_call"}) {
    LLVMContext context;Module module(test,context);
    module.setDataLayout("e-p:64:64-i64:64-n32:64");module.setTargetTriple("bpf");
    ImageTypes image(argv[1],module.getDataLayout());DIBuilder debug(module);
    auto *file=debug.createFile("controls.c",".");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"compiler imports",false,"",0);
    DebugTypes types(image,debug,file,true);
    auto *physical=FunctionType::get(test=="wrong_width" ? Type::getInt32Ty(context):Type::getInt64Ty(context),
        {PointerType::getUnqual(context)},test=="varargs");
    StringRef name=test=="flavored" ? "stock___compiler" : test=="missing_native" ? "absent":"stock";
    auto *function=Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
    function->setSection(test=="wrong_section" ? ".text":".ksyms");
    auto *signature=cast<DISubroutineType>(types.get(proto));
    if(test=="wrong_pointee") {
      auto *wrong=debug.createForwardDecl(dwarf::DW_TAG_structure_type,"other",unit,file,1);
      signature=debug.createSubroutineType(debug.getOrCreateTypeArray({types.get(word),debug.createPointerType(wrong,64)}));
    }
    if(test!="missing_debug")function->setSubprogram(debug.createFunction(unit,name,name,file,1,
        signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
    if(test=="wrong_convention")function->setCallingConv(CallingConv::Fast);
    if(test=="definition") {
      function->setSubprogram(nullptr);IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
      builder.CreateRet(ConstantInt::get(physical->getReturnType(),0));
    }
    auto *owner=Function::Create(FunctionType::get(physical->getReturnType(),false),
        GlobalValue::ExternalLinkage,"owner",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    auto *call=builder.CreateCall(function,{ConstantPointerNull::get(PointerType::getUnqual(context))});
    call->setCallingConv(function->getCallingConv());builder.CreateRet(call);
    if(test=="existing_record")function->setMetadata("ebpfos.native.entry",MDNode::get(context,{}));
    auto *inconsistent=MDNode::get(context,{MDString::get(context,"inconsistent")});
    if(test=="inconsistent_call")call->setMetadata("ebpfos.native.entry",inconsistent);
    debug.finalize();
    bool expected=test=="exact" || test=="flavored";
    unsigned count=native_set::bindCompilerImports(module);
    bool pass=count==unsigned(expected) &&
        (!expected || (call->getMetadata("ebpfos.native.entry")==function->getMetadata("ebpfos.native.entry") &&
          call->getFnAttr("ebpfos.native.call").isStringAttribute() &&
          call->getFnAttr("ebpfos.native.call").getValueAsString()==*native_set::nativeCallKey(function->getMetadata("ebpfos.native.entry")))) &&
        (test!="inconsistent_call" || call->getMetadata("ebpfos.native.entry")==inconsistent);
    errors+=!pass;std::cout<<test.str()<<','<<count<<','<<pass<<'\n';
  }
  for(StringRef test:{"declaration","definition","alias","integer","mixed","unbound","zero_id","source_address","source_integer","source_wrong","source_no_image"}) {
    LLVMContext context;Module module(test,context);
    module.setDataLayout("e-p:64:64-i64:64-n32:64");module.setTargetTriple("bpf");
    auto *ptr=PointerType::getUnqual(context);auto *integer=Type::getInt64Ty(context);
    auto *target=Function::Create(FunctionType::get(integer,{ptr},false),
        GlobalValue::ExternalLinkage,"stock",module);
    bool definition=test=="definition" || test=="alias";
    target->setSection(definition ? ".text":".ksyms");
    DIBuilder debug(module);auto *file=debug.createFile("callback.c",".");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"callback controls",false,"",0);
    auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,debug.createPointerType(nullptr,64)}));
    if(test.starts_with("source_")) {
      signature=debug.createSubroutineType(debug.getOrCreateTypeArray(
          {word,debug.createPointerType(debug.createStructType(unit,
            test=="source_wrong" ? "other":"cell",file,1,64,64,DINode::FlagZero,nullptr,
            debug.getOrCreateArray({debug.createMemberType(unit,"data",file,1,64,64,0,DINode::FlagZero,word)})),64)}));
      if(test=="source_no_image")unsetenv("EBPFOS_TYPE_BTF");
      else setenv("EBPFOS_TYPE_BTF",argv[1],1);
    }
    target->setSubprogram(debug.createFunction(unit,"stock","stock",file,1,signature,1,
        DINode::FlagPrototyped | (definition ? DINode::FlagAllCallsDescribed:DINode::FlagZero),
        definition ? DISubprogram::SPFlagDefinition:DISubprogram::SPFlagZero));
    auto *parameter=debug.createParameterVariable(target->getSubprogram(),"cell__nullable",1,file,1,
        signature->getTypeArray()[1],true,DINode::FlagZero,
        debug.getOrCreateArray({MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nullable")})}));
    target->getSubprogram()->replaceRetainedNodes(debug.getOrCreateArray({parameter}));
    if(definition) {IRBuilder<> body(BasicBlock::Create(context,"entry",target));body.CreateRet(body.getInt64(7));}
    if(test!="unbound" && !test.starts_with("source_"))target->setMetadata("ebpfos.native.entry",MDNode::get(context,{
        MDString::get(context,"stock"),MDString::get(context,"stock"),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),test=="zero_id" ? 0:5)),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),4))}));
    debug.finalize();
    auto *owner=Function::Create(FunctionType::get(integer,{ptr},false),GlobalValue::ExternalLinkage,"owner",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    Value *address=target;
    if(test=="alias")address=GlobalAlias::create(target->getFunctionType(),0,GlobalValue::ExternalLinkage,"alias",target,&module);
    auto *call=builder.CreateCall(target,{owner->getArg(0)});
    StoreInst *pointerStore=nullptr,*integerStore=nullptr;
    if(test!="integer" && test!="source_integer")pointerStore=builder.CreateStore(address,owner->getArg(0));
    if(test=="integer" || test=="mixed" || test=="source_integer")integerStore=builder.CreateStore(builder.CreatePtrToInt(address,integer),owner->getArg(0));
    builder.CreateRet(call);
    SmallVector<Function *,1> definitions;if(definition)definitions.push_back(target);
    native_set::importNativeFunctionAddresses(module,definitions);
    bool bound=test!="unbound" && test!="zero_id" && (!test.starts_with("source_") || test=="source_address");
    auto *code=pointerStore ? dyn_cast<Function>(pointerStore->getValueOperand()):nullptr;
    bool pass=!verifyModule(module,&errs()) && call->getCalledFunction()==target;
    if(pointerStore)pass&=bound ? code && code->isDeclaration() && code->getSection()==".ksyms" &&
        nativeImportTarget(*code)=="stock" && code->getMetadata("ebpfos.native.entry")==target->getMetadata("ebpfos.native.entry") :
        isa<GlobalVariable>(pointerStore->getValueOperand());
    if(code && !test.starts_with("source_")) {
      auto nodes=code->getSubprogram()->getRetainedNodes();
      auto *parameter=nodes.size()==1 ? dyn_cast<DILocalVariable>(nodes[0]):nullptr;
      pass&=parameter && parameter->getScope()==code->getSubprogram() &&
          parameter->getName()=="cell__nullable" && !parameter->getAnnotations().empty() &&
          !(code->getSubprogram()->getFlags() & DINode::FlagAllCallsDescribed);
    }
    if(integerStore) {
      auto *value=dyn_cast<ConstantExpr>(integerStore->getValueOperand());
      auto *scalar=value ? dyn_cast<GlobalVariable>(value->getOperand(0)):nullptr;
      pass&=scalar && scalar->getName().starts_with("__ebpfos_native_address_");
    }
    errors+=!pass;std::cout<<"address_"<<test.str()<<','<<pass<<'\n';
  }
  std::cout<<"COMPLETED,25,errors,"<<errors<<'\n';return errors ? 1:0;
}
