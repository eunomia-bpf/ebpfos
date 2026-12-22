// SPDX-License-Identifier: GPL-2.0-only
#include "image_nonnull_contracts.h"
#include "scalar_source_storage.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/MemoryBuffer.h"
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
static void coalescedScalarStorage() {
  LLVMContext context;Module module("coalesced storage",context);DIBuilder debug(module);
  auto *file=debug.createFile("bitfields.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
  auto *word=debug.createBasicType("unsigned",32,dwarf::DW_ATE_unsigned);
  auto *pointer=debug.createPointerType(word,64);
  auto annotations=debug.getOrCreateArray({MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,"readonly")})});
  auto make=[&](bool qualified,bool overlap,unsigned width=16) {
    SmallVector<Metadata *,5> fields{
      debug.createMemberType(file,"pointer",file,1,64,64,0,DINode::FlagZero,pointer),
      debug.createBitFieldMemberType(file,"low",file,1,32,64,64,DINode::FlagZero,word,
          qualified ? annotations : DINodeArray()),
      debug.createBitFieldMemberType(file,"flags",file,1,width,96,64,DINode::FlagZero,word),
      debug.createBitFieldMemberType(file,"high",file,1,1,112,64,DINode::FlagZero,word)};
    if(overlap)fields.push_back(debug.createMemberType(file,"overlap",file,1,64,64,96,DINode::FlagZero,pointer));
    return debug.createStructType(file,"record",file,1,overlap || width>32 ? 192:128,
        64,DINode::FlagZero,nullptr,debug.getOrCreateArray(fields));
  };
  auto *plain=make(false,false),*qualified=make(true,false),*overlap=make(false,true),*wide=make(false,false,33);
  debug.finalize();
  auto check=[&](DIType *type,uint64_t offset,uint64_t bytes,bool expected) {
    if(ebpfos::scalarSourceSpan(type,offset,bytes)!=expected)std::exit(90);
    ++cases;
  };
  check(plain,8,8,true); // Logical flags extend past their 32-bit type in one storage group.
  check(plain,0,8,false);check(plain,12,8,false);
  check(qualified,8,8,false);check(qualified,12,4,false);
  check(overlap,8,8,false);check(wide,8,8,false);
}

int main() {
  coalescedScalarStorage();
  auto required=[&](StringRef name,StringRef body,uint64_t bytes,bool expected,StringRef callees="",StringRef tag="",bool inferred=false) {
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseAssemblyString("define i64 @entry(ptr %p,i1 %c) null_pointer_is_valid {\n"+
        body.str()+"\n}\n"+callees.str(),diagnostic,context);
    if(!module || verifyModule(*module,&errs()))std::exit(11);
    module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    if(!tag.empty()) {
      DIBuilder debug(*module);auto *file=debug.createFile("declared-contract.c",".");
      debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
      auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
      auto *pointer=debug.createPointerType(word,64);
      auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,pointer}));
      auto *scope=debug.createFunction(file,"leaf","leaf",file,1,signature,1,
          DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
      module->getFunction("leaf")->setSubprogram(scope);
      auto *annotation=MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,tag)});
      debug.createParameterVariable(scope,"q",1,file,1,pointer,true,DINode::FlagZero,
          debug.getOrCreateArray({annotation}));
      debug.finalize();
      if(inferred)module->getFunction("leaf")->getArg(0)->addAttr(
          Attribute::get(context,ebpfos::InferredMemoryContractAttribute));
    }
    if(tag.empty()) {
      SmallVector<char,0> encoded;raw_svector_ostream output(encoded);WriteBitcodeToFile(*module,output);
      LLVMContext lazyContext;
      auto lazy=getLazyBitcodeModule(MemoryBufferRef(StringRef(encoded.data(),encoded.size()),"source"),lazyContext);
      if(!lazy) {consumeError(lazy.takeError());std::exit(15);}
      auto *entry=(*lazy)->getFunction("entry");
      if(!entry->isMaterializable() ||
          ebpfos::requiresIncomingMemoryObject(*entry->getArg(0),bytes)!=expected)std::exit(16);
    }
    auto *function=module->getFunction("entry");std::string before;raw_string_ostream stream(before);
    module->print(stream,nullptr);stream.flush();
    bool actual=ebpfos::requiresIncomingMemoryObject(*function->getArg(0),bytes);
    std::string after;raw_string_ostream replay(after);module->print(replay,nullptr);replay.flush();
    if(actual!=expected || before!=after || function->getArg(0)->hasNonNullAttr()) {
      errs()<<"required memory mismatch "<<name<<" actual="<<actual<<'\n';std::exit(12);
    }
    DIBuilder debug(*module);
    auto *file=debug.createFile("required-memory.c",".");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
    auto *word=debug.createBasicType("word",bytes*8,dwarf::DW_ATE_unsigned);
    auto *pointer=debug.createPointerType(bytes ? word : nullptr,64);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,pointer,word}));
    auto *scope=debug.createFunction(file,"entry","entry",file,1,signature,1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    function->setSubprogram(scope);
    debug.createParameterVariable(scope,"p",1,file,1,pointer,true);
    debug.finalize();
    unsigned instructions=0;for(auto &instruction:llvm::instructions(*function))++instructions;
    unsigned retained=ebpfos::retainRequiredMemoryArguments(*function);
    auto attribute=function->getAttributes().getParamAttr(0,ebpfos::RequiredMemoryAttribute);
    if(retained!=unsigned(expected) || attribute.isStringAttribute()!=expected ||
        (expected && attribute.getValueAsString()!=std::to_string(bytes)) ||
        function->getArg(0)->hasNonNullAttr() || ebpfos::retainRequiredMemoryArguments(*module))std::exit(13);
    if(ebpfos::describeImageNonnullArguments(*module,true)!=unsigned(expected) ||
        ebpfos::describeImageNonnullArguments(*module,true) ||
        (expected && ebpfos::sourceNonnullArgument(*function->getArg(0))))std::exit(17);
    unsigned final=0;for(auto &instruction:llvm::instructions(*function))++final;
    if(instructions!=final)std::exit(14);
    ++cases;
  };
  required("mandatory read","%v=load i64,ptr %p\nret i64 %v",8,true);
  required("mandatory store","store i64 7,ptr %p\nret i64 7",8,true);
  required("pointer store grants no stored-value capability","store ptr null,ptr %p\nret i64 7",8,true);
  required("short store object","store i64 7,ptr %p\nret i64 7",4,false);
  required("optional store",R"(
    br i1 %c,label %write,label %done
  write: store i64 7,ptr %p
    ret i64 7
  done: ret i64 0)",8,false);
  required("NULL-sensitive store",R"(
    %null=icmp eq ptr %p,null
    br i1 %null,label %done,label %write
  write: store i64 7,ptr %p
    ret i64 7
  done: ret i64 0)",8,false);
  required("mandatory atomic","%v=atomicrmw add ptr %p,i64 1 seq_cst\nret i64 %v",8,true);
  required("within object","%q=getelementptr i8,ptr %p,i64 8\n%v=load i64,ptr %q\nret i64 %v",16,true);
  required("outside object","%q=getelementptr i8,ptr %p,i64 8\n%v=load i64,ptr %q\nret i64 %v",8,false);
  required("short object","%v=load i64,ptr %p\nret i64 %v",4,false);
  required("unknown object","%v=load i64,ptr %p\nret i64 %v",0,false);
  const char *leaf="define i64 @leaf(ptr %q) { %v=load i64,ptr %q\nret i64 %v }\n";
  required("mandatory direct callee","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,true,leaf);
  required("callee exceeds object","%v=call i64 @leaf(ptr %p)\nret i64 %v",4,false,leaf);
  required("bounded callee offset","%q=getelementptr i8,ptr %p,i64 8\n%v=call i64 @leaf(ptr %q)\nret i64 %v",16,true,leaf);
  required("callee offset exceeds object","%q=getelementptr i8,ptr %p,i64 8\n%v=call i64 @leaf(ptr %q)\nret i64 %v",8,false,leaf);
  required("transitive mandatory callee","%v=call i64 @middle(ptr %p)\nret i64 %v",8,true,
      std::string(leaf)+"define i64 @middle(ptr %q) { %v=call i64 @leaf(ptr %q)\nret i64 %v }\n");
  required("optional call","br i1 %c,label %read,label %done\nread: %v=call i64 @leaf(ptr %p)\nret i64 %v\ndone: ret i64 0",8,false,leaf);
  required("NULL-sensitive callee","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,
      "define i64 @leaf(ptr %q) null_pointer_is_valid { %n=icmp eq ptr %q,null\nbr i1 %n,label %done,label %read\nread: %v=load i64,ptr %q\nret i64 %v\ndone: ret i64 0 }\n");
  required("unknown callee attribute is no source proof","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,
      "declare i64 @leaf(ptr nonnull dereferenceable(8))\n");
  const char *guarded="define i64 @leaf(ptr %q) null_pointer_is_valid { %n=icmp eq ptr %q,null\nbr i1 %n,label %done,label %read\nread: %v=load i64,ptr %q\nret i64 %v\ndone: ret i64 0 }\n";
  required("declared source nonnull precondition","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,true,guarded,"arg:nonnull");
  required("derived nonnull contract is not source inference","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,guarded,"arg:nonnull",true);
  required("other source tag grants nothing","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,guarded,"arg:untrusted");
  required("optional declared precondition","br i1 %c,label %read,label %done\nread: %v=call i64 @leaf(ptr %p)\nret i64 %v\ndone: ret i64 0",8,false,guarded,"arg:nonnull");
  required("interior nonnull does not establish base","%q=getelementptr i8,ptr %p,i64 1\n%v=call i64 @leaf(ptr %q)\nret i64 %v",8,false,guarded,"arg:nonnull");
  required("retained source declaration requirement","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,true,
      "declare i64 @leaf(ptr \"ebpfos.required.memory.extent\"=\"8\")\n");
  required("declaration requirement exceeds caller object","%v=call i64 @leaf(ptr %p)\nret i64 %v",4,false,
      "declare i64 @leaf(ptr \"ebpfos.required.memory.extent\"=\"8\")\n");
  required("empty declaration requirement grants nothing","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,
      "declare i64 @leaf(ptr \"ebpfos.required.memory.extent\"=\"0\")\n");
  required("invalid declaration requirement grants nothing","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,
      "declare i64 @leaf(ptr \"ebpfos.required.memory.extent\"=\"unknown\")\n");
  required("unknown operand bundle keeps its contract","%v=call i64 @leaf(ptr %p) [\"deopt\"(i32 0)]\nret i64 %v",8,false,
      "declare i64 @leaf(ptr \"ebpfos.required.memory.extent\"=\"8\")\n");
  required("recursive call supplies no access","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,
      "define i64 @leaf(ptr %q) { %v=call i64 @leaf(ptr %q)\nret i64 %v }\n");
  required("interposable callee supplies no access","%v=call i64 @leaf(ptr %p)\nret i64 %v",8,false,
      "define weak i64 @leaf(ptr %q) { %v=load i64,ptr %q\nret i64 %v }\n");
  std::string shared=leaf;
  std::string previous="leaf";
  for(unsigned depth=0;depth<24;++depth) {
    std::string name="shared"+std::to_string(depth);
    std::string args=depth ? "ptr %q,i1 %choice" : "ptr %q";
    shared+="define i64 @"+name+"(ptr %q,i1 %choice) { br i1 %choice,label %left,label %right\n"
      "left: %a=call i64 @"+previous+"("+args+")\nret i64 %a\n"
      "right: %b=call i64 @"+previous+"("+args+")\nret i64 %b }\n";
    previous=name;
  }
  required("shared forwarding branches","%v=call i64 @shared23(ptr %p,i1 %c)\nret i64 %v",8,true,shared);
  required("optional access",R"(
    br i1 %c,label %read,label %done
  read: %v=load i64,ptr %p
    ret i64 %v
  done: ret i64 0)",8,false);
  required("nullable source",R"(
    %null=icmp eq ptr %p,null
    br i1 %null,label %done,label %read
  read: %v=load i64,ptr %p
    ret i64 %v
  done: ret i64 0)",8,false);
  required("late NULL observation","%v=load i64,ptr %p\n%n=icmp eq ptr %p,null\n%x=zext i1 %n to i64\nret i64 %x",8,false);
  required("numeric address observation","%v=load i64,ptr %p\n%x=ptrtoint ptr %p to i64\nret i64 %x",8,false);
  required("stored address bits need the incoming object",R"(
    %v=load i64,ptr %p
    %x=ptrtoint ptr %p to i64
    %tag=or i64 %x,1
    store i64 %tag,ptr %p
    ret i64 %v)",8,true);
  required("numeric NULL observation remains nullable",R"(
    %v=load i64,ptr %p
    %x=ptrtoint ptr %p to i64
    %n=icmp eq i64 %x,0
    %r=zext i1 %n to i64
    store i64 %x,ptr %p
    ret i64 %r)",8,false);
  required("stored bits grant no dereferenceable address",R"(
    %v=load i64,ptr %p
    %x=ptrtoint ptr %p to i64
    %q=inttoptr i64 %x to ptr
    store i64 %x,ptr %p
    %r=load i64,ptr %q
    ret i64 %r)",8,false);
  required("bounded Boolean index","%n=zext i1 %c to i64\n%q=getelementptr i64,ptr %p,i64 %n\n%v=load i64,ptr %q\nret i64 %v",16,true);
  required("Boolean index exceeds short object","%n=zext i1 %c to i64\n%q=getelementptr i64,ptr %p,i64 %n\n%v=load i64,ptr %q\nret i64 %v",8,false);
  required("unbounded index","%n=load i64,ptr @index\n%q=getelementptr i64,ptr %p,i64 %n\n%v=load i64,ptr %q\nret i64 %v",16,false,
      "@index=external global i64\n");
  required("both returning branches access",R"(
    br i1 %c,label %left,label %right
  left: %a=load i64,ptr %p
    ret i64 %a
  right: %q=getelementptr i8,ptr %p,i64 8
    store i64 7,ptr %q
    ret i64 7)",16,true);
  required("one branch outside object",R"(
    br i1 %c,label %left,label %right
  left: %a=load i64,ptr %p
    ret i64 %a
  right: %q=getelementptr i8,ptr %p,i64 8
    store i64 7,ptr %q
    ret i64 7)",8,false);
  required("branch bypasses accesses",R"(
    br i1 %c,label %left,label %right
  left: %a=load i64,ptr %p
    ret i64 %a
  right: ret i64 7)",16,false);
  required("loop can return without access",R"(
    br label %loop
  loop: br i1 %c,label %read,label %done
  read: %a=load i64,ptr %p
    br label %loop
  done: ret i64 7)",8,false);
  required("loop follows mandatory access",R"(
    %a=load i64,ptr %p
    br label %loop
  loop: br i1 %c,label %loop,label %done
  done: ret i64 %a)",8,true);
  required("no returning path",R"(
    br label %loop
  loop: %a=load i64,ptr %p
    br label %loop)",8,false);
  auto cyclic = [&](StringRef name, StringRef seed, StringRef alternative,
                    bool checked, bool accepted) {
    std::string text = R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %input,i32 %n,i1 %choice) {
entry: br label %loop
loop:
 %p = phi ptr [ )" + seed.str() + R"(, %entry ], [ %next, %latch ]
 %i = phi i32 [ 0,%entry ],[ %inc,%latch ]
)";
    if (checked) text += "%live = icmp ne ptr %p,null\nbr i1 %live,label %use,label %done\nuse:\n";
    text += "call void @sink(ptr %p)\nbr label %latch\nlatch:\n%next = select i1 %choice,ptr %p,ptr " +
        alternative.str() + "\n%inc = add i32 %i,1\n%again = icmp ult i32 %inc,%n\n"
        "br i1 %again,label %loop,label %done\ndone: ret void\n}\n";
    test(name,text,accepted ? std::set<std::string>{"sink:0"} : std::set<std::string>{});
  };
  cyclic("source checked loop join","%input","%input",true,true);
  cyclic("checked nullable loop join","%input","null",true,true);
  cyclic("unchecked loop join","%input","%input",false,false);
  cyclic("poison backedge","%input","poison",true,false);
  cyclic("undef backedge","%input","undef",true,false);
  cyclic("integer-address backedge","%input","inttoptr (i64 42 to ptr)",true,false);
  cyclic("undef initial value","undef","%input",true,false);
  test("mutual joins do not seed nonnull",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %a,ptr %b,i1 %again) {
entry: br label %loop
loop:
 %p=phi ptr [%a,%entry],[%q,%latch]
 %q=phi ptr [%b,%entry],[%p,%latch]
 call void @sink(ptr %p)
 br label %latch
latch: br i1 %again,label %loop,label %done
done: ret void
}
)",{});
  // One grounded arm must not validate a separate cycle with no source leaf.
  {
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseAssemblyString(R"(
@g = global i64 0
define void @root(i1 %c) {
entry: ret void
unreachable:
 %p = phi ptr [ %p,%unreachable ]
 %mixed = select i1 %c,ptr @g,ptr %p
 br label %unreachable
}
)",diagnostic,context);
    if (!module || verifyModule(*module,&errs())) return 9;
    Value *mixed=nullptr;
    for (BasicBlock &block:*module->getFunction("root"))
      for (Instruction &instruction:block)if(instruction.getName()=="mixed")mixed=&instruction;
    SmallPtrSet<Value *,16> active;
    if (!mixed || ebpfos::image_nonnull_detail::sourceOrigin(mixed,active) || !active.empty()) return 10;
    ++cases;
  }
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
  auto sourceSelectedPointer = [&](StringRef name, StringRef expression, bool expected) {
    test(name,"@g=global i64 0\ndefine internal void @sink(ptr %p) {ret void}\n"
        "define void @root(ptr %p,ptr %q,i1 %choice) null_pointer_is_valid {\n"+
        expression.str()+"\ncall void @sink(ptr %selected) ret void}\n",
        expected ? std::set<std::string>{"sink:0"} : std::set<std::string>{});
  };
  sourceSelectedPointer("source nonnull selection fallback",
      "%ok=icmp ne ptr %p,null\n%selected=select i1 %ok,ptr %p,ptr @g",true);
  sourceSelectedPointer("source null selection fallback",
      "%isnull=icmp eq ptr %p,null\n%selected=select i1 %isnull,ptr @g,ptr %p",true);
  sourceSelectedPointer("selected pointer conjunction",
      "%ok=icmp ne ptr %p,null\n%take=and i1 %ok,%choice\n"
      "%selected=select i1 %take,ptr %p,ptr @g",true);
  sourceSelectedPointer("selected pointer disjunction false edge",
      "%isnull=icmp eq ptr %p,null\n%take=or i1 %isnull,%choice\n"
      "%selected=select i1 %take,ptr @g,ptr %p",true);
  sourceSelectedPointer("selected pointer unchecked disjunction",
      "%ok=icmp ne ptr %p,null\n%take=or i1 %ok,%choice\n"
      "%selected=select i1 %take,ptr %p,ptr @g",false);
  sourceSelectedPointer("selected pointer opposite edge",
      "%ok=icmp ne ptr %p,null\n%selected=select i1 %ok,ptr @g,ptr %p",false);
  sourceSelectedPointer("selected pointer wrong value",
      "%ok=icmp ne ptr %p,null\n%selected=select i1 %ok,ptr %q,ptr @g",false);
  sourceSelectedPointer("selected pointer nullable fallback",
      "%ok=icmp ne ptr %p,null\n%selected=select i1 %ok,ptr %p,ptr null",false);
  sourceSelectedPointer("selected pointer different reload",
      "%first=load ptr,ptr %p\n%ok=icmp ne ptr %first,null\n"
      "%again=load ptr,ptr %p\n%selected=select i1 %ok,ptr %again,ptr @g",false);
  sourceSelectedPointer("selected pointer integer alternative",
      "%bits=ptrtoint ptr %p to i64\n%address=inttoptr i64 %bits to ptr\n"
      "%ok=icmp ne ptr %address,null\n%selected=select i1 %ok,ptr %address,ptr @g",false);
  sourceSelectedPointer("selected pointer constant fallback",
      "%selected=select i1 false,ptr null,ptr @g",true);
  auto checkedNullableJoin = [&](StringRef name,StringRef expression,StringRef branch,
                                 bool expected) {
    test(name,"define internal void @sink(ptr %p) {ret void}\n"
        "define void @root(ptr %input,i1 %choose) null_pointer_is_valid {\nentry:\n"+
        expression.str()+"\n%ok=icmp ne ptr %p,null\n"+branch.str()+
        "\nyes:call void @sink(ptr %p) br label %done\ndone:ret void\n}\n",
        expected ? std::set<std::string>{"sink:0"}:std::set<std::string>{});
  };
  checkedNullableJoin("source check of NULL select",
      "%p=select i1 %choose,ptr %input,ptr null",
      "br i1 %ok,label %yes,label %done",true);
  checkedNullableJoin("source check of NULL PHI",
      "br i1 %choose,label %left,label %right\nleft:br label %join\n"
      "right:br label %join\njoin:%p=phi ptr [%input,%left],[null,%right]",
      "br i1 %ok,label %yes,label %done",true);
  checkedNullableJoin("NULL select opposite edge",
      "%p=select i1 %choose,ptr %input,ptr null",
      "br i1 %ok,label %done,label %yes",false);
  checkedNullableJoin("NULL select unchecked alternative",
      "%p=select i1 %choose,ptr %input,ptr null\n%input_ok=icmp ne ptr %input,null",
      "br i1 %input_ok,label %yes,label %done",false);
  checkedNullableJoin("NULL select integer alternative",
      "%p=select i1 %choose,ptr inttoptr (i64 7 to ptr),ptr null",
      "br i1 %ok,label %yes,label %done",false);
  checkedNullableJoin("NULL select poison alternative",
      "%p=select i1 %choose,ptr poison,ptr null",
      "br i1 %ok,label %yes,label %done",false);
  checkedNullableJoin("nested NULL selection checked at use",
      "%inner=select i1 %choose,ptr %input,ptr null\n"
      "%p=select i1 %choose,ptr %inner,ptr null",
      "br i1 %ok,label %yes,label %done",true);
  checkedNullableJoin("NULL-based arithmetic cannot create a source pointer",
      "%p=getelementptr i8,ptr null,i64 8",
      "br i1 %ok,label %yes,label %done",false);
  test("literal NULL impossible edge supplies no fact",R"(
define internal void @sink(ptr %p) {ret void}
define void @root() null_pointer_is_valid {
entry: %ok=icmp ne ptr null,null
 br i1 %ok,label %yes,label %done
yes: call void @sink(ptr null) br label %done
done: ret void
}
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
  test("select of independently source-guarded formals",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %a, ptr %b, i1 %choose) null_pointer_is_valid {
entry: %ok_a=icmp ne ptr %a,null
 br i1 %ok_a,label %check_b,label %done
check_b: %ok_b=icmp ne ptr %b,null
 br i1 %ok_b,label %yes,label %done
yes: %p=select i1 %choose,ptr %a,ptr %b
 call void @sink(ptr %p) br label %done
done: ret void
}
)",{"sink:0"});
  test("select with an unchecked optimization-only formal",R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %a, ptr nonnull %b, i1 %choose) null_pointer_is_valid {
entry: %ok_a=icmp ne ptr %a,null
 br i1 %ok_a,label %yes,label %done
yes: %p=select i1 %choose,ptr %a,ptr %b
 call void @sink(ptr %p) br label %done
done: ret void
}
)",{});
  test("select cannot reuse a different load guard",R"(
@cell=global ptr null
define internal void @sink(ptr %p) {ret void}
define void @root(i1 %choose) null_pointer_is_valid {
entry: %first=load ptr,ptr @cell
 %ok=icmp ne ptr %first,null
 br i1 %ok,label %yes,label %done
yes: %again=load ptr,ptr @cell
 %p=select i1 %choose,ptr %first,ptr %again
 call void @sink(ptr %p) br label %done
done: ret void
}
)",{});
  auto ordered = [&](StringRef comparison, bool truth, std::set<std::string> expected) {
    std::string source = "define internal void @sink(ptr %a, ptr %b) {ret void}\n"
        "define void @root(ptr %a, ptr %b) null_pointer_is_valid {\n"
        "%ok = icmp " + comparison.str() + "\nbr i1 %ok, " +
        (truth ? "label %call, label %done" : "label %done, label %call") +
        "\ncall: call void @sink(ptr %a, ptr %b) br label %done\ndone: ret void\n}";
    test(comparison,source,expected);
  };
  ordered("ugt ptr %a, %b",true,{"sink:0"});
  ordered("ult ptr %a, %b",true,{"sink:1"});
  ordered("uge ptr %a, %b",false,{"sink:1"});
  ordered("ule ptr %a, %b",false,{"sink:0"});
  ordered("ugt ptr %a, %b",false,{});
  ordered("ule ptr %a, %b",true,{});
  ordered("sgt ptr %a, %b",true,{});
  ordered("ne ptr %a, %b",true,{});
  ordered("ugt ptr %a, inttoptr (i64 -4096 to ptr)",true,{});
  test("ordered comparison does not cover a reload",R"(
    define internal void @sink(ptr %a) { ret void }
    define void @root(ptr %slot, ptr %b) {
      %a = load ptr, ptr %slot
      %ok = icmp ugt ptr %a, %b
      br i1 %ok, label %yes, label %done
    yes:
      %next = load ptr, ptr %slot
      call void @sink(ptr %next)
      br label %done
    done: ret void
    })",{});
  auto booleanGuard = [&](StringRef name, StringRef compare, StringRef combine,
                          StringRef edges, bool expected) {
    std::string source = "define internal void @sink(ptr %p) {ret void}\n"
        "define void @root(ptr %a,ptr %b,i1 %choose) null_pointer_is_valid {\nentry:\n" +
        compare.str() + "\n" + combine.str() + "\n" + edges.str() +
        "\nyes: %p=select i1 %choose,ptr %a,ptr %b\ncall void @sink(ptr %p)\nbr label %done\n"
        "done:ret void\n}\n";
    test(name,source,expected ? std::set<std::string>{"sink:0"} : std::set<std::string>{});
  };
  StringRef nonnulls = "%ca=icmp ne ptr %a,null\n%cb=icmp ne ptr %b,null";
  StringRef nulls = "%ca=icmp eq ptr %a,null\n%cb=icmp eq ptr %b,null";
  booleanGuard("true source AND",nonnulls,"%ok=and i1 %ca,%cb",
      "br i1 %ok,label %yes,label %done",true);
  booleanGuard("false source AND is insufficient",nonnulls,"%ok=and i1 %ca,%cb",
      "br i1 %ok,label %done,label %yes",false);
  booleanGuard("false source OR of NULL tests",nulls,"%ok=or i1 %ca,%cb",
      "br i1 %ok,label %done,label %yes",true);
  booleanGuard("true source OR is insufficient",nonnulls,"%ok=or i1 %ca,%cb",
      "br i1 %ok,label %yes,label %done",false);
  booleanGuard("arbitrary XOR is insufficient",nonnulls,"%ok=xor i1 %ca,%cb",
      "br i1 %ok,label %yes,label %done",false);
  booleanGuard("source inverted NULL disjunction",nulls,
      "%either=or i1 %ca,%cb\n%ok=xor i1 %either,true",
      "br i1 %ok,label %yes,label %done",true);
  auto selectGuard = [&](StringRef name,StringRef expression,bool truth,bool expected) {
    std::string source="define internal void @sink(ptr %p) {ret void}\n"
        "define void @root(ptr %a,ptr %b,i1 %choose) null_pointer_is_valid {\nentry:\n"
        "%ca=icmp ne ptr %a,null\n%na=icmp eq ptr %a,null\n%cb=icmp ne ptr %b,null\n"+
        expression.str()+"\n"+(truth ? "br i1 %ok,label %yes,label %done" :
        "br i1 %ok,label %done,label %yes")+
        "\nyes:call void @sink(ptr %a) br label %done\ndone:ret void\n}\n";
    test(name,source,expected ? std::set<std::string>{"sink:0"}:std::set<std::string>{});
  };
  selectGuard("selected NULL check/true arm","%ok=select i1 %choose,i1 %ca,i1 false",true,true);
  selectGuard("selected NULL check/false arm","%ok=select i1 %choose,i1 false,i1 %ca",true,true);
  selectGuard("NULL check is the selector","%ok=select i1 %ca,i1 %choose,i1 false",true,true);
  selectGuard("selector opposite edge cannot prove","%ok=select i1 %ca,i1 false,i1 %choose",true,false);
  selectGuard("selected false edge","%ok=select i1 %ca,i1 %choose,i1 true",false,true);
  selectGuard("opposite selected false edge","%ok=select i1 %ca,i1 true,i1 %choose",false,false);
  selectGuard("unchecked true alternative","%ok=select i1 %choose,i1 %ca,i1 true",true,false);
  selectGuard("inverted NULL test selected false","%ok=select i1 %choose,i1 %na,i1 true",false,true);
  selectGuard("both selected arms check the value","%ok=select i1 %choose,i1 %ca,i1 %ca",true,true);
  selectGuard("constant true selector","%ok=select i1 true,i1 %ca,i1 true",true,true);
  selectGuard("constant false selector unchecked","%ok=select i1 false,i1 %ca,i1 true",true,false);
  selectGuard("nested source selections","%inner=select i1 %choose,i1 %ca,i1 false\n"
      "%ok=select i1 %cb,i1 %inner,i1 false",true,true);
  selectGuard("impossible selected edge supplies no fact","%ok=select i1 %choose,i1 false,i1 false",true,false);
  selectGuard("other pointer alternative is insufficient","%ok=select i1 %choose,i1 %ca,i1 %cb",true,false);
  selectGuard("undef selector unchecked alternative","%ok=select i1 undef,i1 true,i1 %ca",true,false);
  test("selected guard cannot reuse another load",R"(
@cell=global ptr null
define internal void @sink(ptr %p) {ret void}
define void @root(i1 %choose) null_pointer_is_valid {
entry: %first=load ptr,ptr @cell
 %ca=icmp ne ptr %first,null
 %ok=select i1 %choose,i1 %ca,i1 false
 br i1 %ok,label %yes,label %done
yes: %again=load ptr,ptr @cell
 call void @sink(ptr %again) br label %done
done:ret void
}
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
  auto equality = [&](StringRef name,StringRef pointer,StringRef comparison,StringRef branch,
                      StringRef candidate,bool accept,StringRef extra = "") {
    std::string source = "@g = global {i64,i64} zeroinitializer\n"
        "define internal void @sink(ptr %p) {ret void}\n"
        "define void @root(ptr %input, i64 %index, i1 %choice) null_pointer_is_valid {\nentry:\n" +
        pointer.str() + "\n" + comparison.str() + "\n" + branch.str() +
        "\nyes:\n" + candidate.str() + "\ncall void @sink(ptr %result)\nbr label %done\n" +
        extra.str() + "\ndone: ret void\n}\n";
    test(name,source,accept ? std::set<std::string>{"sink:0"} : std::set<std::string>{});
  };
  StringRef memberEq = "%test = icmp eq ptr %p, getelementptr inbounds ({i64,i64}, ptr @g, i64 0, i32 1)";
  StringRef edge = "br i1 %test, label %yes, label %done";
  equality("member equality/container_of","%p = getelementptr i8, ptr %input, i64 0",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -8",true);
  equality("reversed member equality","%p = getelementptr i8, ptr %input, i64 0",
      "%test = icmp eq ptr getelementptr inbounds ({i64,i64}, ptr @g, i64 0, i32 1), %p",edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -8",true);
  equality("inequality false edge","%p = getelementptr i8, ptr %input, i64 0",
      "%test = icmp ne ptr %p, getelementptr inbounds ({i64,i64}, ptr @g, i64 0, i32 1)",
      "br i1 %test, label %done, label %yes","%result = getelementptr inbounds i8, ptr %p, i64 -8",true);
  equality("comparison after signed offset","%p = getelementptr i8, ptr %input, i64 -8",
      "%test = icmp eq ptr %p, @g",edge,"%result = getelementptr inbounds i8, ptr %input, i64 -8",true);
  equality("whole object equality/member","%p = getelementptr i8, ptr %input, i64 0",
      "%test = icmp eq ptr %p, @g",edge,"%result = getelementptr inbounds i8, ptr %p, i64 8",true);
  equality("member equality/underflow","%p = getelementptr i8, ptr %input, i64 0",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -9",false);
  equality("member equality/onepast","%p = getelementptr i8, ptr %input, i64 0",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 8",false);
  equality("member equality/variable offset","%p = getelementptr i8, ptr %input, i64 0",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 %index",false);
  equality("member equality/wrapped scale","%p = getelementptr i8, ptr %input, i64 0",memberEq,edge,
      "%result = getelementptr i64, ptr %p, i64 2305843009213693952",false);
  equality("member equality/opposite edge","%p = getelementptr i8, ptr %input, i64 0",memberEq,
      "br i1 %test, label %done, label %yes","%result = getelementptr inbounds i8, ptr %p, i64 -8",false);
  equality("member equality/not dominating","%p = getelementptr i8, ptr %input, i64 0",memberEq,
      "br i1 %choice, label %yes, label %other","%result = getelementptr inbounds i8, ptr %p, i64 -8",false,
      "other: br i1 %test, label %yes, label %done");
  equality("member equality/integer address","%p = inttoptr i64 %index to ptr",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -8",false);
  equality("member equality/poison alternative","%p = select i1 %choice, ptr %input, ptr poison",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -8",false);
  equality("member equality/undef alternative","%p = select i1 %choice, ptr %input, ptr undef",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -8",false);
  equality("member equality/nullable alternative","%p = select i1 %choice, ptr %input, ptr null",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -8",true);
  equality("member equality/direct NULL","%p = getelementptr i8, ptr null, i64 0",memberEq,edge,
      "%result = getelementptr inbounds i8, ptr %p, i64 -8",false);
  equality("onepast fixed address cannot seed","%p = getelementptr i8, ptr %input, i64 0",
      "%test = icmp eq ptr %p, getelementptr ({i64,i64}, ptr @g, i64 1)",edge,
      "%result = getelementptr i8, ptr %p, i64 -8",false);
  test("fixed member direct negative recovery",R"(
@g = global {i64,i64} zeroinitializer
define internal void @sink(ptr %p) {ret void}
define void @root() null_pointer_is_valid {
%member = getelementptr inbounds {i64,i64}, ptr @g, i64 0, i32 1
%p = getelementptr inbounds i8, ptr %member, i64 -8
call void @sink(ptr %p) ret void
}
)",{"sink:0"});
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
  // Returning for only one combination of NULL and a scalar condition leaves
  // the other NULL combination as a real caller. This shape occurs in the
  // original filename/descriptor path; a source guard is not unconditional.
  for (bool join : {false,true}) {
    std::string source=R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %input,i32 %fd,i1 %empty) null_pointer_is_valid {
)";
    if(join)source += "%p=select i1 %empty,ptr null,ptr %input\n";
    else source += "%p=getelementptr i8,ptr %input,i64 0\n";
    source += R"(
 %null=icmp eq ptr %p,null
 %valid=icmp sge i32 %fd,0
 %fd_only=and i1 %null,%valid
 br i1 %fd_only,label %done,label %lookup
lookup: call void @sink(ptr %p)
 br label %done
done: ret void
})";
    test(join ? "conditional NULL join reaches caller" : "conditional NULL reaches caller",source,{});
    auto position=source.find("%fd_only=and");
    source.replace(position,12,"%fd_only=or");
    test(join ? "complete NULL join exclusion" : "complete NULL exclusion",source,{"sink:0"});
  }
  test("guarded aggregate return", R"(
declare {i32,ptr} @producer()
define internal void @sink(ptr %p) {ret void}
define void @root() {
 %r=call {i32,ptr} @producer()
 %p=extractvalue {i32,ptr} %r,1
 %ok=icmp ne ptr %p,null
 br i1 %ok,label %live,label %done
live: call void @sink(ptr %p)
 br label %done
done: ret void
})", {"sink:0"});
  test("unguarded aggregate return", R"(
declare {i32,ptr} @producer()
define internal void @sink(ptr %p) {ret void}
define void @root() {
 %r=call {i32,ptr} @producer()
 %p=extractvalue {i32,ptr} %r,1
 call void @sink(ptr %p)
 ret void
})", {});
  test("guarded forged aggregate", R"(
define internal void @sink(ptr %p) {ret void}
define void @root(i64 %bits) {
 %p=inttoptr i64 %bits to ptr
 %r=insertvalue {i32,ptr} zeroinitializer,ptr %p,1
 %q=extractvalue {i32,ptr} %r,1
 %ok=icmp ne ptr %q,null
 br i1 %ok,label %live,label %done
live: call void @sink(ptr %q)
 br label %done
done: ret void
})", {});
  test("guarded nested aggregate return", R"(
declare {i32,{i64,ptr}} @producer()
define internal void @sink(ptr %p) {ret void}
define void @root() {
 %r=call {i32,{i64,ptr}} @producer()
 %inner=extractvalue {i32,{i64,ptr}} %r,1
 %p=extractvalue {i64,ptr} %inner,1
 %ok=icmp ne ptr %p,null
 br i1 %ok,label %live,label %done
live: call void @sink(ptr %p)
 br label %done
done: ret void
})", {"sink:0"});
  test("pointer switch dominates use", R"(
define internal void @sink(ptr %p) {ret void}
define internal void @other(ptr %p) {ret void}
define void @root(ptr %p, ptr %q) {
 %bits=ptrtoint ptr %p to i64
 switch i64 %bits,label %live [i64 0,label %done i64 -1,label %done]
live:
 call void @sink(ptr %p)
 call void @other(ptr %q)
 br label %done
done: ret void
})", {"sink:0"});
  test("switch and comparison guard different phi inputs", R"(
declare ptr @produce()
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %q) {
entry:
 %p=call ptr @produce()
 %bits=ptrtoint ptr %p to i64
 switch i64 %bits,label %join [i64 0,label %fallback i64 -1,label %done]
fallback:
 %ok=icmp ne ptr %q,null
 br i1 %ok,label %join,label %done
join:
 %v=phi ptr [%p,%entry],[%q,%fallback]
 call void @sink(ptr %v)
 br label %done
done: ret void
})", {"sink:0"});
  test("default also reached on zero", R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %p) {
 %bits=ptrtoint ptr %p to i64
 switch i64 %bits,label %use [i64 0,label %use i64 -1,label %done]
use: call void @sink(ptr %p)
 br label %done
done: ret void
})", {});
  test("missing zero and narrow address tests", R"(
define internal void @sink(ptr %p) {ret void}
define void @root(ptr %p) {
 %bits=ptrtoint ptr %p to i64
 switch i64 %bits,label %next [i64 -1,label %done]
next:
 %low=ptrtoint ptr %p to i32
 switch i32 %low,label %use [i32 0,label %done]
use: call void @sink(ptr %p)
 br label %done
done: ret void
})", {});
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
