// SPDX-License-Identifier: GPL-2.0-only
// Address consumers need the original scalar arithmetic in verifier context.
#include "address_scalar_calls.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
using namespace llvm;
std::string body(Function &f){std::string s;raw_string_ostream o(s);f.print(o);return s;}
int main(int argc,char **argv){unsigned tests=0;
 auto check=[&](StringRef name,StringRef callee,StringRef use,bool changed){
  LLVMContext c;SMDiagnostic e;std::string source="@table = constant [16 x i64] zeroinitializer\n"+callee.str()+"\ndefine i64 @entry(i64 %x) {\n %n = call i64 @calculation(i64 %x)\n"+use.str()+"\n}\n";
  auto m=parseAssemblyString(source,e,c);if(!m){e.print("controls",errs());return false;}
  auto *f=m->getFunction("calculation");
  if(!f->isDeclaration() && name!="ordinary source function") {
    m->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    DIBuilder debug(*m);auto *file=debug.createFile("arithmetic.c",".");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
    auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,word}));
    auto *scope=debug.createFunction(unit,"calculation","calculation",file,1,signature,1,
      DINode::FlagArtificial|DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    f->setSubprogram(scope);
    for(Instruction &i:instructions(f))i.setDebugLoc(DILocation::get(c,1,1,scope));
    debug.finalize();
  }
  if(argc==2 && name=="bounded source index") {
    for(StringRef target:{StringRef("x86_64-unknown-linux-gnu"),StringRef("bpf")}) {
      m->setTargetTriple(target);
      std::error_code ec;raw_fd_ostream output(std::string(argv[1])+"/"+(target=="bpf"?"bpf":"native")+"-control.bc",ec);
      assert(!ec);WriteBitcodeToFile(*m,output);
    }
  }
  std::string before=body(*f);auto linkage=f->getLinkage();
  auto n=ebpfos::inlineAddressScalarCalls(*m);
  if(bool(n)!=changed||verifyModule(*m,&errs())||body(*f)!=before||f->getLinkage()!=linkage){errs()<<"FAIL "<<name<<" count="<<n<<'\n';return false;}
  if(ebpfos::inlineAddressScalarCalls(*m))return false;
  ++tests;return true;
 };
 StringRef address=" %p = getelementptr [16 x i64], ptr @table, i64 0, i64 %n\n %v = load i64, ptr %p\n ret i64 %v";
 StringRef normal="define i64 @calculation(i64 %x) noinline { %n = and i64 %x, 15\n ret i64 %n }";
 assert(check("bounded source index",normal,address,true));
 assert(check("ordinary source function",normal,address,false));
 assert(check("scalar return only",normal," ret i64 %n",false));
 assert(check("indirect address",normal," %bits = add i64 %n, 8\n %p = inttoptr i64 %bits to ptr\n %v = load i64, ptr %p\n ret i64 %v",true));
 assert(check("select index",normal," %c = icmp eq i64 %x, 0\n %i = select i1 %c, i64 1, i64 %n\n %p = getelementptr [16 x i64], ptr @table, i64 0, i64 %i\n %v = load i64, ptr %p\n ret i64 %v",true));
 assert(check("interposable", "define weak i64 @calculation(i64 %x) { ret i64 %x }",address,false));
 assert(check("declaration","declare i64 @calculation(i64)",address,false));
 assert(check("undef","define i64 @calculation(i64 %x) { ret i64 undef }",address,false));
 assert(check("poison","define i64 @calculation(i64 %x) { ret i64 poison }",address,false));
 assert(check("pointer operand","define i64 @calculation(i64 %x) { %v = ptrtoint ptr @table to i64\n ret i64 %v }",address,false));
 assert(check("memory effect","define i64 @calculation(i64 %x) { store i64 %x, ptr @table\n ret i64 %x }",address,false));
 assert(check("memory read","define i64 @calculation(i64 %x) { %v = load i64, ptr @table\n ret i64 %v }",address,false));
 assert(check("recursive","define i64 @calculation(i64 %x) { %n = call i64 @calculation(i64 %x)\n ret i64 %n }",address,false));
 assert(check("multiple blocks","define i64 @calculation(i64 %x) { br label %next\nnext: ret i64 %x }",address,false));
 outs()<<"ADDRESS_SCALAR_CONTROLS_PASS cases="<<tests<<" callee_unchanged=1 linkage_unchanged=1 idempotent=1\n";
}
