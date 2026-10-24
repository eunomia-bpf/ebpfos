// SPDX-License-Identifier: GPL-2.0-only
#include "scalar_entry_proofs.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
static const char *meta=R"IR(
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!13}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "scalar.c", directory: "/")
!2 = !DISubroutineType(types: !3)
!3 = !{!5, !5, !6}
!4 = distinct !DISubprogram(name: "test", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !10)
!5 = !DIBasicType(name: "word", size: 32, encoding: DW_ATE_unsigned)
!6 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !5, size: 64)
!10 = !{!11, !14}
!11 = !DILocalVariable(name: "x", arg: 1, scope: !4, file: !1, line: 1, type: !5, annotations: !15)
!14 = !DILocalVariable(name: "p", arg: 2, scope: !4, file: !1, line: 1, type: !6, annotations: !18)
!15 = !{!16, !17}
!16 = !{!"btf_decl_tag", !"arg:max:15"}
!17 = !{!"unrelated", !"keep"}
!18 = !{!19}
!19 = !{!"btf_decl_tag", !"arg:nonnull"}
!12 = !DILocation(line: 1, scope: !4)
!13 = !{i32 2, !"Debug Info Version", i32 3}
)IR";
int main(){
 unsigned cases=0;
 for(StringRef mode:{"inferred32","inferred64","no_fact","wrong_width","wrong_max","bad_fact","host","native_definition","declaration","pointer_fact","two_tags"}) {
  LLVMContext c;SMDiagnostic error;
  std::string text="target triple = \"bpf\"\ndeclare void @llvm.dbg.value(metadata,metadata,metadata)\n"
   "define i32 @test(i32 %x,ptr %p) !dbg !4 {\n"
   "call void @llvm.dbg.value(metadata i32 %x,metadata !11,metadata !DIExpression()),!dbg !12\n"
   "%y=and i32 %x,15\nstore i32 %y,ptr %p\nret i32 %y\n}\n"+std::string(meta);
  if(mode=="inferred64"){
   size_t at=0;while((at=text.find("i32",at))!=std::string::npos){text.replace(at,3,"i64");at+=3;}
   text.replace(text.find("size: 32"),8,"size: 64");
   // Module flag values remain the required i32 metadata integers.
   auto atFlag=text.find("!13 =");text.replace(atFlag,std::string::npos,"!13 = !{i32 2, !\"Debug Info Version\", i32 3}\n");
  }
  auto m=parseAssemblyString(text,error,c);if(!m){error.print("scalar-entry-proofs",errs());return 1;}
  auto &f=*m->getFunction("test");
  std::string fact=mode=="inferred64"?"64:15":"32:15";
  if(mode=="wrong_width")fact="64:15";
  if(mode=="wrong_max")fact="32:7";
  if(mode=="bad_fact")fact="32:not-a-number";
  if(mode!="no_fact")f.addParamAttr(mode=="pointer_fact"?1:0,Attribute::get(c,ebpfos::ClosedImageIntegerAttribute,fact));
  if(mode=="host")m->setTargetTriple("x86_64");
  if(mode=="native_definition")f.setSection(".ksyms");
  if(mode=="declaration")f.deleteBody();
  if(mode=="two_tags") {
   auto*s=f.getSubprogram();auto*old=cast<DILocalVariable>(s->getRetainedNodes()[0]);
   auto*extra=MDTuple::get(c,{MDString::get(c,"btf_decl_tag"),MDString::get(c,"arg:max:7")});
   SmallVector<Metadata*,4> tags;for(const MDOperand &t:old->getAnnotations()->operands())tags.push_back(t.get());tags.push_back(extra);
   auto*v=DILocalVariable::get(c,s,old->getName(),old->getFile(),old->getLine(),old->getType(),1,old->getFlags(),0,MDTuple::get(c,tags));
   s->replaceRetainedNodes(MDTuple::get(c,{v,s->getRetainedNodes()[1]}));
  }
  SmallVector<Instruction*,16> body;for(auto&i:instructions(f))body.push_back(&i);
  auto*ft=f.getFunctionType();auto attrs=f.getAttributes();
  auto count=component_link::omitInferredScalarEntryBounds(*m);
  bool expected=mode=="inferred32"||mode=="inferred64"||mode=="two_tags";
  if(bool(count)!=expected||verifyModule(*m,&errs())){errs()<<"failed "<<mode<<'\n';return 2;}
  if(f.getFunctionType()!=ft||f.getAttributes()!=attrs)return 3;
  unsigned i=0;for(auto&instruction:instructions(f))if(body[i++]!=&instruction)return 4;if(i!=body.size())return 5;
  if(expected) {
   auto*s=f.getSubprogram();auto*v=cast<DILocalVariable>(s->getRetainedNodes()[0]);
   if(v->getAnnotations().size()!=(mode=="two_tags"?2:1))return 6;
   auto*p=cast<DILocalVariable>(s->getRetainedNodes()[1]);
   if(cast<MDString>(cast<MDNode>(p->getAnnotations()->getOperand(0))->getOperand(1))->getString()!="arg:nonnull")return 7;
   if(mode!="two_tags")for(auto&instruction:instructions(f))if(auto*d=dyn_cast<DbgVariableIntrinsic>(&instruction))if(d->getVariable()!=v)return 8;
  }
  if(component_link::omitInferredScalarEntryBounds(*m))return 9;
  outs()<<mode<<",pass\n";++cases;
 }
 errs()<<"SCALAR_ENTRY_PROOFS controls="<<cases<<" instructions_unchanged=1 types_unchanged=1 attributes_unchanged=1 idempotent=1\n";
}
