// SPDX-License-Identifier: GPL-2.0-only
#include "scalar_object_readers.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
using namespace llvm;
static const char *metadata=R"IR(
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!13}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !1, producer: "test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "reads.c", directory: "/")
!2 = !DISubroutineType(types: !3)
!3 = !{!5, !6}
!4 = distinct !DISubprogram(name: "test", scope: !1, file: !1, line: 1, type: !2, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !10)
!5 = !DIBasicType(name: "word", size: 64, encoding: DW_ATE_unsigned)
!6 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "record", file: !1, size: 64, elements: !8)
!8 = !{!9}
!9 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !7, file: !1, baseType: !5, size: 64)
!10 = !{!11}
!11 = !DILocalVariable(name: "p", arg: 1, scope: !4, file: !1, line: 1, type: !6)
!12 = !DILocation(line: 1, scope: !4)
!13 = !{i32 2, !"Debug Info Version", i32 3}
)IR";

static unsigned cases=0;
static void check(StringRef name,StringRef body,bool expected,StringRef role="trusted",bool inferred=true,bool readMarker=true,StringRef typeTag="",bool pointerRich=false,StringRef shape="") {
 LLVMContext context;SMDiagnostic error;
 std::string text="declare void @llvm.dbg.value(metadata, metadata, metadata)\n"
  "declare i64 @opaque(ptr)\n@escape=global ptr null\n@mode=global i1 false\n"
  "define i64 @test(ptr %p) !dbg !4 {\n"
  "call void @llvm.dbg.value(metadata ptr %p, metadata !11, metadata !DIExpression()), !dbg !12\n"+body.str()+"\n}\n"+metadata;
 if(!typeTag.empty()) {
  auto pos=text.find("baseType: !7, size: 64)");
  text.replace(pos,std::string("baseType: !7, size: 64)").size(),"baseType: !7, size: 64, annotations: !14)");
  text+="\n!14 = !{!15}\n!15 = !{!\"btf_type_tag\", !\""+typeTag.str()+"\"}\n";
 }
 if(pointerRich) {
  auto pos=text.find("size: 64, elements: !8)");text.replace(pos,std::string("size: 64, elements: !8)").size(),"size: 128, elements: !8)");
  pos=text.find("!8 = !{!9}");text.replace(pos,std::string("!8 = !{!9}").size(),"!8 = !{!9, !16}");
  text+="\n!16 = !DIDerivedType(tag: DW_TAG_member, name: \"next\", scope: !7, file: !1, baseType: !6, size: 64, offset: 64)\n";
 }
 if(shape=="const" || shape=="typedef_const") {
  auto pos=text.find("baseType: !7, size: 64)");text.replace(pos,std::string("baseType: !7, size: 64)").size(),"baseType: !17, size: 64)");
  text+="\n!17 = !DIDerivedType(tag: DW_TAG_const_type, baseType: "+std::string(shape=="const"?"!7":"!18")+")\n";
  if(shape=="typedef_const")text+="!18 = !DIDerivedType(tag: DW_TAG_typedef, name: \"record_alias\", baseType: !7)\n";
 }
 if(shape=="union") {
  auto pos=text.find("tag: DW_TAG_structure_type, name: \"record\"");text.replace(pos,std::string("tag: DW_TAG_structure_type").size(),"tag: DW_TAG_union_type");
 }
 auto m=parseAssemblyString(text,error,context);if(!m){error.print("scalar-readers",errs());std::exit(1);}
 auto &f=*m->getFunction("test");auto *scope=f.getSubprogram();
 SmallVector<Metadata *,2> tags;
 auto tag=[&](StringRef value){tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,value)}));};
 if(role=="trusted" || role=="nullable"){tag("arg:trusted");if(role=="nullable")tag("arg:nullable");}
 else if(role=="untrusted")tag("arg:untrusted");
 else if(role=="nonnull")tag("arg:nonnull");
 DenseMap<DILocalVariable *,DILocalVariable *> replacements;
 auto remap=[&](DILocalVariable *v){auto [i,newValue]=replacements.try_emplace(v,nullptr);if(newValue)i->second=DILocalVariable::get(context,scope,v->getName(),v->getFile(),v->getLine(),v->getType(),1,v->getFlags(),v->getAlignInBits(),MDTuple::get(context,tags));return i->second;};
 SmallVector<Metadata *,4> retained;for(DINode*n:scope->getRetainedNodes())retained.push_back(isa<DILocalVariable>(n)?remap(cast<DILocalVariable>(n)):n);scope->replaceRetainedNodes(MDTuple::get(context,retained));
 for(Instruction&i:instructions(f))if(auto*d=dyn_cast<DbgVariableIntrinsic>(&i))d->setVariable(remap(d->getVariable()));
 if(name=="private_source_transport")f.getArg(0)->addAttr(Attribute::get(context,"ebpfos.address.value","read"));
 if(inferred)f.getArg(0)->addAttr(Attribute::get(context,"ebpfos.typed.object"));
 if(readMarker)f.getArg(0)->addAttr(Attribute::get(context,"ebpfos.inferred.read.object"));
 if(shape=="const" || shape=="typedef_const") {
  auto *source=dyn_cast<DIType>(scope->getType()->getTypeArray()[1]);
  if(ebpfos::writableSourceRecordType(*f.getArg(0),source) || !ebpfos::readonlySourceRecordType(*f.getArg(0),source))std::exit(9);
 }
 auto *type=f.getFunctionType();auto *signature=scope->getType();SmallVector<Instruction *,16> instructionsBefore;for(Instruction&i:instructions(f))instructionsBefore.push_back(&i);
 std::string before;{raw_string_ostream out(before);m->print(out,nullptr);}
 auto count=component_link::lowerScalarObjectReaders(*m,[&](const Function&){return name!="private_source_transport" && name!="private_reader";});
 if(bool(count)!=expected || verifyModule(*m,&errs())){errs()<<"FAILED "<<name<<" changed="<<count<<"\n";std::exit(2);}
 if(f.getFunctionType()!=type || scope->getType()!=signature || f.getArg(0)->hasNonNullAttr())std::exit(3);
 unsigned pos=0;for(Instruction&i:instructions(f))if(pos>=instructionsBefore.size() || instructionsBefore[pos++]!=&i)std::exit(4);if(pos!=instructionsBefore.size())std::exit(5);
 if(!count){std::string after;{raw_string_ostream out(after);m->print(out,nullptr);}if(before!=after)std::exit(6);}
 else if(f.getAttributes().hasParamAttr(0,"ebpfos.typed.object") || !ebpfos::checkedNonnullArgument(*f.getArg(0)))std::exit(7);
 if(component_link::lowerScalarObjectReaders(*m,[&](const Function&){return name!="private_source_transport" && name!="private_reader";}))std::exit(8);
 outs()<<name<<','<<count<<",pass\n";++cases;
}
int main(){
 const char *read="%x=load i64,ptr %p,align 8\nret i64 %x";
 check("private_reader",read,false);
 check("private_source_transport",read,false);
 check("required_trusted",read,true);check("inferred_nullable",read,true,"nullable");check("inferred_read",read,true,"untrusted");
 check("unused_pointer_member",read,true,"trusted",true,true,"",true);
 check("const_required",read,true,"trusted",true,true,"",false,"const");
 check("const_inferred_read",read,true,"untrusted",true,true,"",false,"const");
 check("const_typedef",read,true,"trusted",true,true,"",false,"typedef_const");
 check("const_write","store i64 1,ptr %p\nret i64 0",false,"trusted",true,true,"",false,"const");
 check("const_pointer_load","%q=load ptr,ptr %p\n%r=ptrtoint ptr %q to i64\nret i64 %r",false,"trusted",true,true,"",false,"const");
 check("const_explicit",read,false,"trusted",false,true,"",false,"const");
 check("union_read",read,true,"trusted",true,true,"",false,"union");
 check("union_write","store i64 1,ptr %p\nret i64 0",false,"trusted",true,true,"",false,"union");
 check("volatile_read","%x=load volatile i64,ptr %p,align 8\nret i64 %x",true);
 check("atomic_read","%x=load atomic i64,ptr %p seq_cst,align 8\nret i64 %x",true);
 check("explicit_trusted",read,false,"trusted",false);check("explicit_untrusted",read,false,"untrusted",false);
 check("missing_read_marker",read,false,"untrusted",true,false);check("explicit_nonnull",read,false,"nonnull");check("plain_interface",read,false,"plain");
 check("nullable_observation","%c=icmp eq ptr %p,null\nbr i1 %c,label %n,label %y\nn: ret i64 0\ny: %x=load i64,ptr %p\nret i64 %x",false);
 check("late_null_observation","%x=load i64,ptr %p\n%c=icmp eq ptr %p,null\n%r=select i1 %c,i64 9,i64 %x\nret i64 %r",false);
 check("conditional_access","%c=load i1,ptr @mode\nbr i1 %c,label %n,label %y\nn: ret i64 0\ny: %x=load i64,ptr %p\nret i64 %x",false);
 check("scalar_write","store i64 1,ptr %p\nret i64 0",false);
 check("pointer_load","%q=load ptr,ptr %p\n%r=ptrtoint ptr %q to i64\nret i64 %r",false);
 check("pointer_escape","store ptr %p,ptr @escape\nret i64 0",false);
 check("unknown_call","%r=call i64 @opaque(ptr %p)\nret i64 %r",false);
 check("out_of_object","%q=getelementptr i8,ptr %p,i64 8\n%x=load i64,ptr %q\nret i64 %x",false);
 check("atomic_write","%x=atomicrmw add ptr %p,i64 1 seq_cst\nret i64 %x",false);
 for(StringRef tag:{"__user","__iomem","__percpu","rcu"})check(tag,read,false,"trusted",true,true,tag);
 errs()<<"SCALAR_OBJECT_READERS controls="<<cases<<" instructions_unchanged=1 source_types_unchanged=1 no_llvm_nonnull=1 idempotent=1\n";
}
