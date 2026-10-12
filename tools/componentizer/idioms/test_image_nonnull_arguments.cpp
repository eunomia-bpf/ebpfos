// SPDX-License-Identifier: GPL-2.0-only
#include "image_nonnull_arguments.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
#include <cstdlib>
#include <set>
using namespace llvm;
static unsigned cases;
static void test(StringRef name, StringRef source, std::set<std::string> expected,
                 bool image = false, bool openSink = false) {
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseAssemblyString(source, diagnostic, context);
  if (!module) {diagnostic.print("nonnull",errs());std::exit(1);}
  module->setDataLayout("e-p:64:64-p1:64:64-i64:64-n8:16:32:64-S128");
  unsigned instructions = 0;
  for (Function &fn : *module) for (BasicBlock &block : fn) instructions += block.size();
  ebpfos::ImageNonnullOptions options; options.completeImage = image;
  if (openSink) options.openCallers = [](const Function &fn) {return fn.getName()=="sink";};
  auto report = ebpfos::inferImageNonnullArguments(*module, options);
  std::set<std::string> observed;
  for (auto &argument : report.arguments) {
    if (!argument.inferred) continue;
    observed.insert(argument.function->getName().str() + ":" + std::to_string(argument.argument));
    if (!argument.callers || argument.function->getArg(argument.argument)->hasNonNullAttr()) std::exit(2);
  }
  if (observed != expected) {
    errs() << "mismatch " << name << " observed:";
    for (auto &value : observed) errs() << " " << value;
    errs() << "\n"; std::exit(3);
  }
  unsigned finalInstructions = 0;
  for (Function &fn : *module) for (BasicBlock &block : fn) finalInstructions += block.size();
  if (instructions != finalInstructions || verifyModule(*module,&errs())) std::exit(4);
  auto replay = ebpfos::inferImageNonnullArguments(*module, options);
  if (replay.inferred != report.inferred) std::exit(5);
  ++cases;
}
int main() {
  const char *global = R"(
@g = global [16 x i8] zeroinitializer
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) ret void}
)";
  test("global",global,{"sink:0"});
  test("alloca",R"(
define internal void @sink(ptr %p) {ret void}
define void @root() {%p = alloca i64 call void @sink(ptr %p) ret void}
)",{"sink:0"});
  test("fixed member",R"(
@g = global {i64, i64} zeroinitializer
define internal void @sink(ptr %p) {ret void}
define void @root() {%p = getelementptr {i64, i64}, ptr @g, i64 0, i32 1 call void @sink(ptr %p) ret void}
)",{"sink:0"});
  test("one past",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() {%p = getelementptr i64, ptr @g, i64 1 call void @sink(ptr %p) ret void}
)",{});
  test("negative member",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() {%p = getelementptr i64, ptr @g, i64 -1 call void @sink(ptr %p) ret void}
)",{});
  test("variable member",R"(
@g = global [16 x i8] zeroinitializer
define internal void @sink(ptr %p) {ret void}
define void @root(i64 %i) {%p = getelementptr [16 x i8], ptr @g, i64 0, i64 %i call void @sink(ptr %p) ret void}
)",{});
  test("null caller",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) call void @sink(ptr null) ret void}
)",{});
  test("integer nonzero",R"(
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr inttoptr (i64 42 to ptr)) ret void}
)",{});
  test("poison",R"(
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr poison) ret void}
)",{});
  test("undef",R"(
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr undef) ret void}
)",{});
  test("escape",R"(
@g = global i64 0
@escape = global ptr @sink
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) ret void}
)",{});
  test("argument escape",R"(
@g = global i64 0
declare void @take(ptr)
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @take(ptr @sink) call void @sink(ptr @g) ret void}
)",{});
  test("rootless recursion",R"(
define internal void @a(ptr %p) {call void @b(ptr %p) ret void}
define internal void @b(ptr %p) {call void @a(ptr %p) ret void}
)",{});
  test("grounded forwarding",R"(
@g = global i64 0
define internal void @a(ptr %p) {call void @b(ptr %p) ret void}
define internal void @b(ptr %p) {call void @c(ptr %p) ret void}
define internal void @c(ptr %p) {ret void}
define void @root() {call void @a(ptr @g) ret void}
)",{"a:0","b:0","c:0"});
  test("grounded guarded recursion",R"(
@g = global i64 0
define internal void @a(ptr %p) null_pointer_is_valid {
entry: %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @a(ptr %p) br label %done
done: ret void
}
define void @root() {call void @a(ptr @g) ret void}
)",{"a:0"});
  test("guarded root",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %p) null_pointer_is_valid {
entry: %ok = icmp eq ptr %p, null br i1 %ok, label %done, label %yes
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{"sink:0"});
  test("guarded integer",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(i64 %n) null_pointer_is_valid {
entry: %p = inttoptr i64 %n to ptr %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{});
  test("nullable select",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root(i1 %b) {%p = select i1 %b, ptr @g, ptr null call void @sink(ptr %p) ret void}
)",{});
  test("nonnull select",R"(
@g = global i64 0
@h = global i64 1
define internal void @sink(ptr %p) {ret void}
define void @root(i1 %b) {%p = select i1 %b, ptr @g, ptr @h call void @sink(ptr %p) ret void}
)",{"sink:0"});
  test("nullable phi",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root(i1 %b) {
entry: br i1 %b, label %left, label %right
left: br label %join
right: br label %join
join: %p = phi ptr [@g, %left], [null, %right] call void @sink(ptr %p) ret void
}
)",{});
  test("nonnull phi",R"(
@g = global i64 0
@h = global i64 1
define internal void @sink(ptr %p) {ret void}
define void @root(i1 %b) {
entry: br i1 %b, label %left, label %right
left: br label %join
right: br label %join
join: %p = phi ptr [@g, %left], [@h, %right] call void @sink(ptr %p) ret void
}
)",{"sink:0"});
  test("unknown load",R"(
@g = global ptr null
define internal void @sink(ptr %p) {ret void}
define void @root() {%p = load ptr, ptr @g call void @sink(ptr %p) ret void}
)",{});
  test("unknown call",R"(
declare nonnull ptr @produce()
define internal void @sink(ptr %p) {ret void}
define void @root() {%p = call nonnull ptr @produce() call void @sink(ptr %p) ret void}
)",{});
  test("guarded pointer load",R"(
@g = global ptr null
define internal void @sink(ptr %p) {ret void}
define void @root() null_pointer_is_valid {
entry: %p = load ptr, ptr @g %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{"sink:0"});
  test("guarded ordinary pointer call",R"(
declare ptr @produce()
define internal void @sink(ptr %p) {ret void}
define void @root() null_pointer_is_valid {
entry: %p = call ptr @produce() %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{"sink:0"});
  test("guarded integer load",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() null_pointer_is_valid {
entry: %n = load i64, ptr @g %p = inttoptr i64 %n to ptr %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{});
  test("guarded integer call",R"(
declare i64 @produce()
define internal void @sink(ptr %p) {ret void}
define void @root() null_pointer_is_valid {
entry: %n = call i64 @produce() %p = inttoptr i64 %n to ptr %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{});
  test("guarded opaque assembly",R"(
define internal void @sink(ptr %p) {ret void}
define void @root() null_pointer_is_valid {
entry: %p = call ptr asm "", "=r"() %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{});
  test("guarded indirect call",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %f) null_pointer_is_valid {
entry: %p = call ptr %f() %ok = icmp ne ptr %p, null br i1 %ok, label %yes, label %done
yes: call void @sink(ptr %p) br label %done
done: ret void
}
)",{});
  test("LLVM nonnull",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr nonnull %p) {call void @sink(ptr %p) ret void}
)",{});
  test("unknown string attribute",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr "ebpfos.checked.nonnull" %p) {call void @sink(ptr %p) ret void}
)",{});
  test("partial module",R"(
@g = global i64 0
define void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) ret void}
)",{});
  test("complete module",R"(
@g = global i64 0
define dso_local void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) ret void}
)",{"sink:0"},true);
  test("weak definition",R"(
@g = global i64 0
define weak void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) ret void}
)",{},true);
  test("weak object",R"(
@g = extern_weak global i64
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) ret void}
)",{});
  test("alias",R"(
@g = global i64 0
@a = internal alias void(ptr), ptr @sink
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @a(ptr @g) ret void}
)",{"sink:0"});
  test("exported alias",R"(
@g = global i64 0
@a = alias void(ptr), ptr @sink
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @a(ptr @g) ret void}
)",{},true);
  test("varargs",R"(
@g = global i64 0
define internal void @sink(ptr %p, ...) {ret void}
define void @root() {call void (ptr, ...) @sink(ptr @g) ret void}
)",{});
  test("address space unchanged",R"(
@g = addrspace(1) global i64 0
define internal void @sink(ptr addrspace(1) %p) {ret void}
define void @root() {call void @sink(ptr addrspace(1) @g) ret void}
)",{"sink:0"});
  test("lossless bitcast",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() {%f = bitcast ptr @sink to ptr call void %f(ptr @g) ret void}
)",{"sink:0"});
  test("mismatched call prototype",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() {call void (ptr, i64) @sink(ptr @g, i64 0) ret void}
)",{});
  test("guarded phi edges",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %a, ptr %b, i1 %c) null_pointer_is_valid {
entry: br i1 %c, label %left, label %right
left: %ca = icmp ne ptr %a, null br i1 %ca, label %join, label %done
right: %cb = icmp ne ptr %b, null br i1 %cb, label %join, label %done
join: %p = phi ptr [%a, %left], [%b, %right] call void @sink(ptr %p) br label %done
done: ret void
}
)",{"sink:0"});
  test("unguarded grounded recursion",R"(
@g = global i64 0
define internal void @a(ptr %p) {call void @a(ptr %p) ret void}
define void @root() {call void @a(ptr @g) ret void}
)",{});
  test("literal assembler hidden caller",R"(
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) call void asm sideeffect "call sink", ""() ret void}
)",{},true,true);
  test("module assembler hidden address",R"(
module asm ".quad sink"
@g = global i64 0
define internal void @sink(ptr %p) {ret void}
define void @root() {call void @sink(ptr @g) ret void}
)",{},true,true);
  // A newly introduced NULL caller invalidates prior inference rather than
  // allowing the persisted inferred attribute to seed itself.
  LLVMContext context; SMDiagnostic diagnostic;
  auto module = parseAssemblyString(global,diagnostic,context);
  module->setDataLayout("e-p:64:64");
  if (ebpfos::inferImageNonnullArguments(*module).inferred != 1) return 6;
  Function *root = module->getFunction("root");
  auto *call = CallInst::Create(module->getFunction("sink"),
      {ConstantPointerNull::get(PointerType::get(context,0))}, "", root->getEntryBlock().getTerminator());
  (void)call;
  if (ebpfos::inferImageNonnullArguments(*module).inferred ||
      module->getFunction("sink")->getAttributes().hasParamAttr(0,ebpfos::InferredNonnullAttribute)) return 7;
  ++cases;
  // Native source BTF declaration tags are distinct from LLVM's promise.
  LLVMContext diContext; SMDiagnostic diDiagnostic;
  auto diModule = parseAssemblyString(R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %p) {call void @sink(ptr %p) ret void}
)",diDiagnostic,diContext);
  diModule->setDataLayout("e-p:64:64");
  diModule->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  DIBuilder debug(*diModule);
  auto *file = debug.createFile("nonnull.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
  auto *pointer = debug.createPointerType(debug.createBasicType("byte",8,dwarf::DW_ATE_unsigned),64);
  Metadata *typeNodes[] = {nullptr,pointer};
  auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(typeNodes));
  auto *scope = debug.createFunction(file,"root","root",file,1,type,1,DINode::FlagZero,DISubprogram::SPFlagDefinition);
  diModule->getFunction("root")->setSubprogram(scope);
  auto *annotation = MDTuple::get(diContext,{MDString::get(diContext,"btf_decl_tag"),MDString::get(diContext,"arg:nonnull")});
  debug.createParameterVariable(scope,"p",1,file,1,pointer,true,DINode::FlagZero,
      MDTuple::get(diContext,{annotation}));
  debug.finalize();
  if (verifyModule(*diModule,&errs()) || ebpfos::inferImageNonnullArguments(*diModule).inferred != 1) return 8;
  ++cases;
  std::printf("IMAGE_NONNULL_ARGUMENTS cases=%u instructions_preserved=1 contracts_recomputed=1\n",cases);
}
