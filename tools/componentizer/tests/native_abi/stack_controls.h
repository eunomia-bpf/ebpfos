// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>

static bpf_insn stack_insn(unsigned code,unsigned dst=0,unsigned src=0,int off=0,int imm=0)
{
 bpf_insn insn{};insn.code=code;insn.dst_reg=dst;insn.src_reg=src;insn.off=off;insn.imm=imm;return insn;
}
// Real global contracts: these controls exercise the kernel's argument and
// output checks, with no trusted-load exemption and no executed bad program.
static unsigned stack_controls(const char *directory,bool native_entries=false)
{
 const char *names[]={"argument_valid","argument_missing","argument_pointer",
                      "incoming_below_area","outgoing_above_area",
                      "result_valid","result_missing_word","result_wrong_address","result_pointer_word","result_privileged_uninitialized_input_alias","pointer_sixth_valid","pointer_sixth_out_of_bounds","result_size_rounding_overflow","optimized_source_only_argument"};
 unsigned errors=0;
 FILE *csv=std::fopen((std::string(directory)+"/controls.csv").c_str(),"w");if(!csv)return 1;
 std::fputs("control,load_rc,expected_admission,passed\n",csv);
 for(unsigned variant=0;variant<14;variant++) {
  bool pointer6=variant==10||variant==11,result=variant>=5&&variant!=13&&!pointer6;
  bool expected=variant==0||variant==5||variant==9||variant==10||variant==13;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),pointer=btf__add_ptr(types,0);
  int narrow=btf__add_int(types,"unsigned int",4,0);
  int word_pointer=btf__add_ptr(types,word);
  int record=btf__add_struct(types,"abi_result",variant==12?0xfffffffcU:24);
  for(unsigned i=0;i<3;i++)btf__add_field(types,i==0?"a":i==1?"b":"c",word,i*64,0);
  int root_proto=btf__add_func_proto(types,word);btf__add_func_param(types,"ctx",pointer);
  int root=btf__add_func(types,"abi_root",BTF_FUNC_GLOBAL,root_proto);
  int callee_proto=btf__add_func_proto(types,result?record:word);
  for(unsigned i=0;i<(result?1U:pointer6?6U:7U);i++)
   btf__add_func_param(types,"value",variant==13&&i==6?narrow:variant==9||(pointer6&&i==5)?word_pointer:word);
  int callee=btf__add_func(types,"abi_member",BTF_FUNC_GLOBAL,callee_proto);
  if(variant==9||pointer6)btf__add_decl_tag(types,"arg:nonnull",callee,pointer6?5:0);
  btf__add_decl_tag(types,variant==13?"bpf:stack-args:0:0:0:8":pointer6?"bpf:stack-args:0:0:8:8":result?"bpf:stack-args:0:0:24:8":"bpf:stack-args:0:8:0:8",root,-1);
  btf__add_decl_tag(types,result||pointer6||variant==13?"bpf:stack-args:0:0:0:8":"bpf:stack-args:8:0:0:8",callee,-1);
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  if(variant==13) {
   // The source prototype still has seven formals after optimization has
   // eliminated the stack argument. Exercise global entry initialization.
   for(unsigned i=0;i<6;i++)code.push_back(stack_insn(0xb7,i==5?12:1+i,0,0,i+1));
   code.insert(code.end(),{stack_insn(0x85,0,1,0,2),stack_insn(0xb7,0),stack_insn(0x95),
                          stack_insn(0xb7,0,0,0,17),stack_insn(0x95)});
  } else if(pointer6) {
   code={stack_insn(0xb7,0,0,0,7),stack_insn(0x7b,10,0,-8)};
   for(unsigned i=0;i<5;i++)code.push_back(stack_insn(0xb7,1+i,0,0,i+1));
   code.insert(code.end(),{stack_insn(0xbf,12,10),stack_insn(0x07,12,0,0,variant==10?-8:0),
       stack_insn(0x85,0,1,0,2),stack_insn(0xb7,0),stack_insn(0x95),
       stack_insn(0x79,0,12),stack_insn(0x95)});
  } else if(result) {
   code={stack_insn(0xb7,2,0,0,3),stack_insn(0xbf,1,10),stack_insn(0x07,1,0,0,-24),
         stack_insn(0x85,0,1,0,2),stack_insn(0xb7,0),stack_insn(0x95),
         stack_insn(0xbf,0,1),stack_insn(0x7a,0,0,0,1),stack_insn(0x7a,0,0,8,2),
         stack_insn(0x7a,0,0,16,3),stack_insn(0xbf,0,0),stack_insn(0x95)};
   if(variant==6)code[9]=stack_insn(0xbf,0,0);
   if(variant==7)code[10]=stack_insn(0xbf,0,10);
   if(variant==8)code[9]=stack_insn(0x7b,0,10,16);
   if(variant==9) {
    code.insert(code.begin()+3,stack_insn(0xbf,2,1));
    code.insert(code.begin()+8,stack_insn(0x79,3,2));
    code[9]=stack_insn(0x7b,0,3);
   }
  } else {
   for(unsigned i=0;i<6;i++)code.push_back(stack_insn(0xb7,i==5?12:1+i,0,0,i+1));
   code.insert(code.end(),{stack_insn(0xb7,0,0,0,7),stack_insn(0x7b,11,0),
       stack_insn(0x85,0,1,0,2),stack_insn(0xb7,0),stack_insn(0x95),
       stack_insn(0x79,0,14,16),stack_insn(0x95)});
   if(variant==1)code[7]=stack_insn(0xbf,0,0);
   if(variant==2)code[7]=stack_insn(0x7b,11,10);
   if(variant==3)code[11].off=8;
   if(variant==4)code[7].off=8;
  }
  bpf_func_info functions[2]{};functions[0].type_id=root;
  functions[1].type_id=callee;functions[1].insn_off=variant==13?9:pointer6?12:variant==9?7:result?6:11;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_SLEEPABLE;options.prog_btf_fd=btf__fd(types);
  options.func_info=functions;options.func_info_cnt=2;options.func_info_rec_size=sizeof(bpf_func_info);
  options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"abi_control","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected;
  if(std::strstr(log.data(),"verifier bug"))passed=false;
  FILE *file=std::fopen((std::string(directory)+"/"+names[variant]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[variant],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned variant=0;variant<36;variant++) {
  const char *names[]={"entry_pair_valid","entry_pair_missing_word","entry_pair_pointer_word",
                       "entry_void","entry_scalar_pointer","entry_null_pointer","entry_forged_pointer",
                       "entry_variadic_prefix","entry_variadic_stack_prefix","entry_variadic_untyped_register",
                       "entry_variadic_untyped_stack","entry_variadic_beyond_prefix",
                       "entry_empty_argument","entry_empty_untyped_register","entry_empty_result","entry_empty_then_word",
                       "call_empty_result_untyped_register","call_empty_result_ignored",
                       "call_empty_argument","call_empty_argument_untyped_register",
                       "entry_int128_result","entry_int128_missing_high","entry_int128_pointer_high",
                       "call_int128_missing_high","call_int128_pointer_high","call_int128_valid",
                       "entry_int128_spill_following_stack","entry_int128_spill_untyped_r9",
                       "entry_int128_spill_wrong_frame","call_int128_spill_following_stack",
                       "entry_record_align8","entry_record_align16","entry_record_bad_alignment",
                       "entry_record_wrong_frame","entry_record_conflicting_alignment","entry_record_member_alignment"};
  bool variadic=variant>=7&&variant<12;
  bool expected=variant==0||variant==3||variant==5||variant==7||variant==8||variant==12||variant==14||variant==15||variant==17||variant==18||variant==20||variant==25||variant==26||variant==29||variant==30||variant==31;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),pointer=btf__add_ptr(types,word);
  int pair=btf__add_struct(types,"abi_pair",16);
  btf__add_field(types,"lo",word,0,0);btf__add_field(types,"hi",word,64,0);
  int wideint=btf__add_int(types,"unsigned __int128",16,0);
  int empty=btf__add_struct(types,"abi_empty",0);
  int proto=btf__add_func_proto(types,variant>=20&&variant<=22?wideint:variant==14?empty:variant<3?pair:variant==3?0:variant==5||variant==6?pointer:word);
  if(variant==12||variant==13||variant==15) {
   btf__add_func_param(types,"empty",empty);
   if(variant==15)btf__add_func_param(types,"value",word);
  }
  if(variadic) {
   for(unsigned i=0;i<(variant==8||variant==11?8U:variant==10?6U:1U);i++)
    btf__add_func_param(types,"named",word);
   btf__add_func_param(types,nullptr,0);
  }
  if(variant>=26&&variant<=28) {
   for(unsigned i=0;i<5;i++)btf__add_func_param(types,"prefix",word);
   btf__add_func_param(types,"wide",wideint);btf__add_func_param(types,"following",word);
  }
  if(variant>=30) {
   for(unsigned i=0;i<7;i++)btf__add_func_param(types,"prefix",word);
   btf__add_func_param(types,"value",pair);
   btf__add_decl_tag(types,variant==31?"bpf:abi-align:16":variant==32?
       "bpf:abi-align:3":"bpf:abi-align:8",pair,variant==35?0:-1);
   if(variant==34)btf__add_decl_tag(types,"bpf:abi-align:16",pair,-1);
  }
  int function=btf__add_func(types,"entry_contract",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,variant==31||variant==33?"bpf:stack-args:32:0:0:8":
   variant>=30||variant==26||variant==27?"bpf:stack-args:24:0:0:8":
   variant==29?"bpf:stack-args:0:24:0:8":variant==28||variant==8||variant==11?
   "bpf:stack-args:16:0:0:8":"bpf:stack-args:0:0:0:8",function,-1);
  if(variant==5||variant==6)btf__add_decl_tag(types,"ret:null",function,-1);
  int callee=0;
  if((variant>=16&&variant<20)||(variant>=23&&variant<=25)) {
   int callee_proto=btf__add_func_proto(types,variant<18?empty:word);
   if(variant>=18)btf__add_func_param(types,"empty",variant>=23?wideint:empty);
   callee=btf__add_func(types,"empty_callee",BTF_FUNC_GLOBAL,callee_proto);
   btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",callee,-1);
  }
  if(variant==29) {
   int cp=btf__add_func_proto(types,word);
   for(unsigned i=0;i<5;i++)btf__add_func_param(types,"prefix",word);
   btf__add_func_param(types,"wide",wideint);btf__add_func_param(types,"following",word);
   callee=btf__add_func(types,"spill_callee",BTF_FUNC_GLOBAL,cp);
   btf__add_decl_tag(types,"bpf:stack-args:24:0:0:8",callee,-1);
  }
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  unsigned callee_offset=0;
  if(variant>=30) {
   code.push_back(stack_insn(0x79,0,14,variant==31?32:24));
  } else if(variant==29) {
   for(unsigned i=0;i<5;i++)code.push_back(stack_insn(0xb7,1+i,0,0,1+i));
   for(unsigned i=0;i<3;i++) {
    code.push_back(stack_insn(0xb7,0,0,0,6+i));code.push_back(stack_insn(0x7b,11,0,i*8));
   }
   code.push_back(stack_insn(0x85,0,1,0,1));code.push_back(stack_insn(0x95));callee_offset=code.size();
   code.push_back(stack_insn(0x79,0,14,32));
  } else if(variant>=26) {
   code.push_back(variant==27?stack_insn(0xbf,0,12):stack_insn(0x79,0,14,32));
  } else if(variant>=23) {
   code.push_back(stack_insn(0xb7,1,0,0,7));
   if(variant==24)code.push_back(stack_insn(0xbf,2,10));
   if(variant==25)code.push_back(stack_insn(0xb7,2,0,0,11));
   code.push_back(stack_insn(0x85,0,1,0,1));
   code.push_back(stack_insn(0x95));callee_offset=code.size();
   code.push_back(stack_insn(0xbf,0,1));
  } else if(variant>=20) {
   code.push_back(stack_insn(0xb7,0,0,0,7));
   if(variant==20)code.push_back(stack_insn(0xb7,3,0,0,11));
   if(variant==22)code.push_back(stack_insn(0xbf,3,10));
  } else if(variant>=16) {
   code.push_back(stack_insn(0x85,0,1,0,variant==17?2:1));
   if(variant==17)code.push_back(stack_insn(0xb7,0,0,0,17));
   code.push_back(stack_insn(0x95));callee_offset=code.size();
   if(variant==18)code.push_back(stack_insn(0xb7,0,0,0,17));
   if(variant==19)code.push_back(stack_insn(0xbf,0,1));
  } else if(variant>=12) {
   if(variant==13||variant==15)code.push_back(stack_insn(0xbf,0,1));
   else if(variant==12)code.push_back(stack_insn(0xb7,0,0,0,17));
  } else if(variadic) {
   if(variant==7)code.push_back(stack_insn(0xbf,0,1));
   else if(variant==9)code.push_back(stack_insn(0xbf,0,2));
   else code.push_back(stack_insn(0x79,0,14,variant==8?24:variant==10?16:32));
  } else if(variant<3) {
   code.push_back(stack_insn(0xb7,0,0,0,7));
   if(variant==0)code.push_back(stack_insn(0xb7,3,0,0,11));
   if(variant==2)code.push_back(stack_insn(0xbf,3,10));
  } else if(variant==4)code.push_back(stack_insn(0xbf,0,10));
  else if(variant>=5)code.push_back(stack_insn(0xb7,0,0,0,variant==5?0:7));
  code.push_back(stack_insn(0x95));
  bpf_func_info info[2]{};info[0].type_id=function;
  if(callee){info[1].type_id=callee;info[1].insn_off=callee_offset;}
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;
  options.func_info_cnt=callee?2:1;options.func_info_rec_size=sizeof(info[0]);
  options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"entry_contract","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  FILE *file=std::fopen((std::string(directory)+"/"+names[variant]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[variant],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 // Typed scalar tail requirements apply at the call even when the callee
 // does not read them. Entry permission stops at the declared prefix.
 for(unsigned variant=0;variant<14;variant++) {
  bool entry=variant>=7,stack=variant>=11;
  if(entry&&!native_entries)continue;
  const char *names[]={"tail_call_valid","tail_call_missing_register","tail_call_pointer_register",
   "tail_call_missing_stack","tail_call_pointer_stack","tail_call_wrong_frame","tail_call_narrow_valid",
   "tail_entry_valid","tail_entry_beyond_prefix","tail_entry_unproved","tail_entry_narrow_unproved",
   "tail_entry_stack_valid","tail_entry_stack_beyond_prefix","tail_entry_stack_wrong_frame"};
  bool expected=variant==0||variant==6||variant==7||variant==11;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),pointer=btf__add_ptr(types,0);
  int root=0;
  if(!entry) {
   int proto=btf__add_func_proto(types,word);btf__add_func_param(types,"ctx",pointer);
   root=btf__add_func(types,"tail_root",BTF_FUNC_GLOBAL,proto);
   btf__add_decl_tag(types,"bpf:stack-args:0:8:0:8",root,-1);
  }
  int proto=btf__add_func_proto(types,word);
  for(unsigned i=0;i<(stack?8U:1U);i++)btf__add_func_param(types,"named",word);
  btf__add_func_param(types,nullptr,0);
  int callee=btf__add_func(types,"tail_member",BTF_FUNC_GLOBAL,proto);
  const char *tail=entry?"native:variadic_scalar_tail:u64":"native:variadic_scalar_tail:u64,u64,u64,u64,u64,u64";
  if(variant==6)tail="native:variadic_scalar_tail:s32,u64,u64,u64,u64,u64";
  if(variant==10)tail="native:variadic_scalar_tail:s32";
  if(variant!=9)btf__add_decl_tag(types,tail,callee,-1);
  btf__add_decl_tag(types,entry?(stack?(variant==13?"bpf:stack-args:16:0:0:8":"bpf:stack-args:24:0:0:8"):"bpf:stack-args:0:0:0:8"):
   (variant==5?"bpf:stack-args:16:0:0:8":"bpf:stack-args:8:0:0:8"),callee,-1);
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  bpf_func_info info[2]{};info[0].type_id=entry?callee:root;
  if(entry)code.push_back(stack?stack_insn(0x79,0,14,variant==12?40:32):stack_insn(0xbf,0,variant==8?3:2));
  else {
   for(unsigned i=0;i<6;i++)code.push_back(stack_insn(0xb7,i==5?12:1+i,0,0,i+1));
   code.insert(code.end(),{stack_insn(0xb7,0,0,0,7),stack_insn(0x7b,11,0),
    stack_insn(0x85,0,1,0,2),stack_insn(0xb7,0),stack_insn(0x95),stack_insn(0xbf,0,1)});
   if(variant==1)code[1]=stack_insn(0xb7,0);
   if(variant==2)code[1]=stack_insn(0xbf,2,10);
   if(variant==3)code[7]=stack_insn(0xb7,0);
   if(variant==4)code[7]=stack_insn(0x7b,11,10);
   info[1].type_id=callee;info[1].insn_off=11;
  }
  code.push_back(stack_insn(0x95));
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=entry?BPF_F_EBPFOS_COMPONENT:BPF_F_SLEEPABLE;
  if(entry)options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;
  options.func_info_cnt=entry?1:2;options.func_info_rec_size=sizeof(info[0]);
  options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(entry?BPF_PROG_TYPE_TRACING:BPF_PROG_TYPE_SYSCALL,"tail_contract","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  FILE *file=std::fopen((std::string(directory)+"/"+names[variant]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[variant],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned variant=0;variant<13;variant++) {
  const char *names[]={"narrow_entry_mov32","narrow_entry_sign_extend","narrow_entry_alu32",
   "narrow_entry_spill32","narrow_entry_spill_padding","narrow_entry_join_padding",
   "narrow_entry_stack32","narrow_entry_stack_padding","narrow_entry_high_stack_padding",
   "narrow_call_stack32","narrow_call_pointer_stack","narrow_entry_known_low_padding","narrow_entry_stack_join_padding"};
  bool call=variant==9||variant==10,stack=(variant>=6&&variant<=8)||variant==12;
  bool expected=variant<=3||variant==6||variant==9;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),pointer=btf__add_ptr(types,0),root=0;
  if(call) {
   int proto=btf__add_func_proto(types,word);btf__add_func_param(types,"ctx",pointer);
   root=btf__add_func(types,"narrow_root",BTF_FUNC_GLOBAL,proto);
   btf__add_decl_tag(types,"bpf:stack-args:0:8:0:8",root,-1);
  }
  int proto=btf__add_func_proto(types,word);
  for(unsigned i=0;i<(call?6U:stack?8U:1U);i++)btf__add_func_param(types,"named",word);
  btf__add_func_param(types,nullptr,0);
  int callee=btf__add_func(types,"narrow_member",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,"native:variadic_scalar_tail:s32",callee,-1);
  btf__add_decl_tag(types,call?"bpf:stack-args:8:0:0:8":stack?"bpf:stack-args:24:0:0:8":variant==3||variant==4?"bpf:stack-args:0:0:8:8":"bpf:stack-args:0:0:0:8",callee,-1);
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  bpf_func_info info[2]{};info[0].type_id=call?root:callee;
  if(call) {
   for(unsigned i=0;i<6;i++)code.push_back(stack_insn(0xb7,i==5?12:1+i,0,0,i+1));
   code.insert(code.end(),{stack_insn(0xb4,0,0,0,7),
    variant==9?stack_insn(0x63,11,0):stack_insn(0x7b,11,10),
    stack_insn(0x85,0,1,0,2),stack_insn(0xb7,0),stack_insn(0x95),stack_insn(0xbf,0,1)});
   info[1].type_id=callee;info[1].insn_off=11;
  } else if(variant==11)code={stack_insn(0x56,2,0,2,0),stack_insn(0xbf,0,2),stack_insn(0x95),stack_insn(0xb7,0)};
  else if(variant==12)code={stack_insn(0x16,1,0,1,0),stack_insn(0x62,14,0,36,0),stack_insn(0x79,0,14,32)};
  else if(stack)code.push_back(stack_insn(variant==7?0x79:0x61,0,14,variant==8?36:32));
  else if(variant==0)code.push_back(stack_insn(0xbc,0,2));
  else if(variant==1)code.push_back(stack_insn(0xbf,0,2,32));
  else if(variant==2)code={stack_insn(0x04,2,0,0,1),stack_insn(0xbf,0,2)};
  else if(variant==3||variant==4)code={stack_insn(0x63,10,2,-8),stack_insn(variant==3?0x61:0x79,0,10,-8)};
  else code={stack_insn(0x16,1,0,1,0),stack_insn(0xbc,2,2),stack_insn(0xbf,0,2)};
  code.push_back(stack_insn(0x95));
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=call?BPF_F_SLEEPABLE:BPF_F_EBPFOS_COMPONENT;
  if(!call)options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;
  options.func_info_cnt=call?2:1;options.func_info_rec_size=sizeof(info[0]);
  options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(call?BPF_PROG_TYPE_SYSCALL:BPF_PROG_TYPE_TRACING,"narrow_contract","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(variant==4||variant==7||variant==8||variant==12)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  if(variant==5||variant==11)passed=passed&&std::strstr(log.data(),"native input has only its low 32 bits initialized");
  FILE *file=std::fopen((std::string(directory)+"/"+names[variant]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[variant],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned variant=0;variant<4;variant++) {
  const char *names[]={"narrow_named_call_widen","narrow_named_call_normalized",
   "narrow_tail_call_forward","narrow_tail_call_widen"};
  bool expected=variant==1||variant==2;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0);
  int proto=btf__add_func_proto(types,word);btf__add_func_param(types,"named",word);
  btf__add_func_param(types,nullptr,0);
  int root=btf__add_func(types,"narrow_forward",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,"native:variadic_scalar_tail:s32",root,-1);
  btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",root,-1);
  int target_proto=btf__add_func_proto(types,word);btf__add_func_param(types,"named",word);
  btf__add_func_param(types,variant<2?"second":nullptr,variant<2?word:0);
  int target=btf__add_func(types,"narrow_target",BTF_FUNC_GLOBAL,target_proto);
  if(variant>=2)btf__add_decl_tag(types,variant==2?"native:variadic_scalar_tail:s32":"native:variadic_scalar_tail:u64",target,-1);
  btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",target,-1);
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  if(variant==1)code.push_back(stack_insn(0xbc,2,2));
  code.insert(code.end(),{stack_insn(0x85,0,1,0,1),stack_insn(0x95),
   stack_insn(variant==2?0xbc:0xbf,0,2),stack_insn(0x95)});
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;
  info[1].insn_off=variant==1?3:2;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=2;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"narrow_forward","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(!expected)passed=passed&&std::strstr(log.data(),"native input has only its low 32 bits initialized");
  FILE *file=std::fopen((std::string(directory)+"/"+names[variant]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[variant],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned variant=0;variant<13;variant++) {
  const char *names[]={"named32_entry_low","named32_entry_wide","named32_entry_signed",
   "named32_entry_stack_low","named32_entry_stack_padding","named32_entry_spill_low",
   "named32_entry_spill_padding","named32_control_forward","named32_control_widen","named32_control_normalized",
   "named32_linked_padding","named32_linked_delta_padding","named32_compare_padding"};
  bool stacked=variant==3||variant==4,forward=variant>=7&&variant<10;
  bool expected=variant!=1&&variant!=4&&variant!=6&&variant!=8&&variant<10;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),low=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int proto=btf__add_func_proto(types,word);
  if(stacked)for(unsigned i=0;i<6;i++)btf__add_func_param(types,"first",word);
  btf__add_func_param(types,"value",low);
  int root=btf__add_func(types,"named32_root",BTF_FUNC_GLOBAL,proto),target=0;
  btf__add_decl_tag(types,stacked?"bpf:stack-args:8:0:0:8":variant==5||variant==6?"bpf:stack-args:0:0:8:8":"bpf:stack-args:0:0:0:8",root,-1);
  if(forward) {
   int target_proto=btf__add_func_proto(types,word);btf__add_func_param(types,"value",variant==7?low:word);
   target=btf__add_func(types,"named32_target",BTF_FUNC_GLOBAL,target_proto);
   btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",target,-1);
  }
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  if(forward) {
   if(variant==9)code.push_back(stack_insn(0xbc,1,1));
   code.insert(code.end(),{stack_insn(0x85,0,1,0,1),stack_insn(0x95),stack_insn(variant==7?0xbc:0xbf,0,1)});
  } else if(variant>=10) {
   code.push_back(variant==12?stack_insn(0xb4,2,0,0,7):stack_insn(0xbc,2,1));
   if(variant==11)code.push_back(stack_insn(0x04,2,0,0,1));
   code.insert(code.end(),{variant==12?stack_insn(0x5e,1,2,2):stack_insn(0x56,2,0,2,variant==11?1:0),
    stack_insn(0xbf,0,1),stack_insn(0x95),stack_insn(0xb7,0)});
  } else if(stacked)code.push_back(stack_insn(variant==3?0x61:0x79,0,14,16));
  else if(variant==5||variant==6)code={stack_insn(0x63,10,1,-8),stack_insn(variant==5?0x61:0x79,0,10,-8)};
  else code.push_back(stack_insn(variant==0?0xbc:0xbf,0,1,variant==2?32:0));
  code.push_back(stack_insn(0x95));
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=variant==9?3:2;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=forward?2:1;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"named32_contract","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(variant==1||variant==8||variant>=10)passed=passed&&std::strstr(log.data(),"native input has only its low 32 bits initialized");
  if(variant==4||variant==6)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  FILE *file=std::fopen((std::string(directory)+"/"+names[variant]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[variant],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned variant=0;variant<14;variant++) {
  const char *names[]={"bounded32_entry_low","bounded32_entry_wide","bounded32_stack_low",
   "bounded32_stack_padding","bounded32_forward","bounded32_unknown_bound",
   "bounded32_caller_upper_bits","bounded32_caller_exceeds","bounded32_stack_call",
   "bounded32_stack_exceeds","bounded32_stack_wide","bounded32_zero_wide",
   "bounded64_entry_wide","bounded32_widen"};
  bool stack_entry=variant==2||variant==3||variant==10,stack_call=variant==8||variant==9;
  bool call=(variant>=4&&variant<=9)||variant==13,constant=variant>=6&&variant<=9;
  bool expected=variant==0||variant==2||variant==4||variant==6||variant==8||variant==12;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),low=btf__add_int(types,"unsigned int",4,0);
  int proto=btf__add_func_proto(types,word);
  if(stack_entry)for(unsigned i=0;i<6;i++)btf__add_func_param(types,"prefix",word);
  if(!constant)btf__add_func_param(types,"value",variant==12?word:low);
  int root=btf__add_func(types,"bounded_root",BTF_FUNC_GLOBAL,proto),target=0;
  btf__add_decl_tag(types,stack_entry?"bpf:stack-args:8:0:0:8":stack_call?
   "bpf:stack-args:0:8:0:8":"bpf:stack-args:0:0:0:8",root,-1);
  if(!constant&&variant!=5)btf__add_decl_tag(types,variant==11?"arg:max:0":"arg:max:31",root,stack_entry?6:0);
  if(call) {
   int tp=btf__add_func_proto(types,word);
   if(stack_call)for(unsigned i=0;i<6;i++)btf__add_func_param(types,"prefix",word);
   btf__add_func_param(types,"value",variant==13?word:low);
   target=btf__add_func(types,"bounded_target",BTF_FUNC_GLOBAL,tp);
   btf__add_decl_tag(types,"arg:max:31",target,stack_call?6:0);
   btf__add_decl_tag(types,stack_call?"bpf:stack-args:8:0:0:8":"bpf:stack-args:0:0:0:8",target,-1);
  }
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  unsigned target_start=0;
  if(call) {
   if(stack_call) {
    for(unsigned i=0;i<6;i++)code.push_back(stack_insn(0xb7,i==5?12:1+i,0,0,0));
    code.push_back(stack_insn(0x62,11,0,0,variant==8?7:32));
   } else if(constant) {
    code.push_back(stack_insn(0x18,1,0,0,variant==6?7:32));
    code.push_back(stack_insn(0,0,0,0,0x12345678));
   }
   code.insert(code.end(),{stack_insn(0x85,0,1,0,1),stack_insn(0x95)});
   target_start=code.size();
   code.push_back(stack_call?stack_insn(0x61,0,14,16):stack_insn(0xbc,0,1));
  } else if(stack_entry)code.push_back(stack_insn(variant==2?0x61:0x79,0,14,16));
  else code.push_back(stack_insn(variant==0?0xbc:0xbf,0,1));
  code.push_back(stack_insn(0x95));
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=target_start;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=call?2:1;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"bounded_contract","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(variant==1||variant==11||variant==13)passed=passed&&std::strstr(log.data(),"native input has only its low 32 bits initialized");
  if(variant==3||variant==10)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  if(variant==5||variant==7||variant==9)passed=passed&&std::strstr(log.data(),"scalar exceeds declared global maximum");
  FILE *file=std::fopen((std::string(directory)+"/"+names[variant]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[variant],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned type=0;type<5;type++)for(unsigned kind=0;kind<7;kind++) {
  const char *type_names[]={"s8","u8","s16","u16","bool"};
  const char *kinds[]={"low","wide","bounds","bad_call","good_call","stack_padding","stack_call"};
  std::string name=std::string("subword_")+type_names[type]+"_"+kinds[kind];
  bool sign=type==0||type==2,stacked=kind>=5,call=kind==3||kind==4||kind==6;
  unsigned bits=type<2?8:type<4?16:1;
  unsigned hi=sign?(1U<<(bits-1))-1:(1U<<bits)-1;
  int lo=sign?-(1<<(bits-1)):0;
  bool expected=kind==0||kind==2||kind==4||kind==6;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0);
  int small=btf__add_int(types,type_names[type],type<2||type==4?1:2,
   type==4?BTF_INT_BOOL:sign?BTF_INT_SIGNED:0);
  int proto=btf__add_func_proto(types,word);
  if(!call) {
   if(stacked)for(unsigned i=0;i<6;i++)btf__add_func_param(types,"prefix",word);
   btf__add_func_param(types,"value",small);
  }
  int root=btf__add_func(types,"subword_root",BTF_FUNC_GLOBAL,proto),target=0;
  btf__add_decl_tag(types,kind==5?"bpf:stack-args:8:0:0:8":kind==6?
   "bpf:stack-args:0:8:0:8":"bpf:stack-args:0:0:0:8",root,-1);
  if(call) {
   int tp=btf__add_func_proto(types,word);
   if(stacked)for(unsigned i=0;i<6;i++)btf__add_func_param(types,"prefix",word);
   btf__add_func_param(types,"value",small);
   target=btf__add_func(types,"subword_target",BTF_FUNC_GLOBAL,tp);
   btf__add_decl_tag(types,stacked?"bpf:stack-args:8:0:0:8":"bpf:stack-args:0:0:0:8",target,-1);
  }
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  unsigned target_start=0;
  if(call) {
   int value=kind==3?hi+1:sign?lo:hi;
   if(stacked) {
    for(unsigned i=0;i<6;i++)code.push_back(stack_insn(0xb7,i==5?12:1+i));
    code.push_back(stack_insn(0x62,11,0,0,value));
   } else {
    code.push_back(stack_insn(0x18,1,0,0,value));
    code.push_back(stack_insn(0,0,0,0,0x12345678));
   }
   code.insert(code.end(),{stack_insn(0x85,0,1,0,1),stack_insn(0x95)});
   target_start=code.size();
   code.push_back(stacked?stack_insn(0x61,0,14,16):stack_insn(0xbc,0,1));
  } else if(kind==2) {
   if(sign)code.push_back(stack_insn(0xc6,1,0,3,lo));
   code.insert(code.end(),{stack_insn(sign?0x66:0x26,1,0,2,hi),stack_insn(0xbc,0,1),stack_insn(0x95),stack_insn(0x79,0,1)});
  } else code.push_back(kind==5?stack_insn(0x79,0,14,16):stack_insn(kind==0?0xbc:0xbf,0,1));
  code.push_back(stack_insn(0x95));
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=target_start;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=call?2:1;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"subword_contract","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(kind==1)passed=passed&&std::strstr(log.data(),"native input has only its low 32 bits initialized");
  if(kind==3)passed=passed&&std::strstr(log.data(),"lacks its native scalar extension");
  if(kind==5)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  FILE *file=std::fopen((std::string(directory)+"/"+name+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",name.c_str(),rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned kind=0;kind<8;kind++) {
  const char *names[]={"result32_wide","result32_forward","result32_normalized",
   "result32_signed","result32_spill_wide","result32_spill_low","result32_wide_copy","result64_wide"};
  bool expected=kind==1||kind==2||kind==3||kind==5||kind==7;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),low=btf__add_int(types,"int",4,BTF_INT_SIGNED);
  int proto=btf__add_func_proto(types,kind==1?low:word);
  int root=btf__add_func(types,"result_word_root",BTF_FUNC_GLOBAL,proto);
  btf__add_decl_tag(types,kind==4||kind==5?"bpf:stack-args:0:0:8:8":"bpf:stack-args:0:0:0:8",root,-1);
  int tp=btf__add_func_proto(types,kind==7?word:low);
  int target=btf__add_func(types,"result_word_target",BTF_FUNC_GLOBAL,tp);
  btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",target,-1);
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code={stack_insn(0x85,0,1)};
  if(kind==2||kind==3)code.push_back(stack_insn(kind==2?0xbc:0xbf,0,0,kind==3?32:0));
  if(kind==4||kind==5)code.insert(code.end(),{stack_insn(0x63,10,0,-8),stack_insn(kind==4?0x79:0x61,0,10,-8)});
  if(kind==6)code.push_back(stack_insn(0xbf,1,0));
  code.push_back(stack_insn(0x95));unsigned target_start=code.size();code[0].imm=target_start-1;
  code.insert(code.end(),{stack_insn(0xb7,0,0,0,7),stack_insn(0x95)});
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=target_start;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=2;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"result_word","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(kind==0||kind==6)passed=passed&&std::strstr(log.data(),"native input has only its low 32 bits initialized");
  if(kind==4)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  FILE *file=std::fopen((std::string(directory)+"/"+names[kind]+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",names[kind],rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned type=0;type<5;type++)for(unsigned kind=0;kind<13;kind++) {
  if(kind>=11&&type!=4)continue;
  const char *types_names[]={"s8","u8","s16","u16","bool"};
  const char *kinds[]={"forward","wide","word_copy","mask","signed","spill_padding",
   "spill_low","wide_mask","shift","wide_signed","short_shift","invalid_bool","upper_bool"};
  std::string name=std::string("small_result_")+types_names[type]+"_"+kinds[kind];
  unsigned bytes=type==2||type==3?2:1,bits=bytes*8;
  bool expected=kind==0||kind==3||kind==4||kind==6||kind==8||kind==12;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0);
  int small=btf__add_int(types,types_names[type],bytes,type==4?BTF_INT_BOOL:type==0||type==2?BTF_INT_SIGNED:0);
  int rp=btf__add_func_proto(types,kind==0||kind>=11?small:word);
  int root=btf__add_func(types,"small_result_root",BTF_FUNC_GLOBAL,rp);
  btf__add_decl_tag(types,kind==5||kind==6?"bpf:stack-args:0:0:8:8":"bpf:stack-args:0:0:0:8",root,-1);
  int tp=btf__add_func_proto(types,small),target=btf__add_func(types,"small_result_target",BTF_FUNC_GLOBAL,tp);
  btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",target,-1);
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code={stack_insn(0x85,0,1)};
  if(kind==2)code.push_back(stack_insn(0xbc,0,0));
  if(kind==3||kind==7)code.push_back(stack_insn(kind==3?0x57:0x54,0,0,0,kind==3?(type==4?1:(1U<<bits)-1):bytes==1?0xffff:-1));
  if(kind==4||kind==9)code.push_back(stack_insn(0xbf,0,0,kind==4?bits:32));
  if(kind==5||kind==6)code.insert(code.end(),{stack_insn(bytes==1?0x73:0x6b,10,0,-8),stack_insn(kind==5?0x79:bytes==1?0x71:0x69,0,10,-8)});
  if(kind==8||kind==10)code.insert(code.end(),{stack_insn(0x67,0,0,0,64-bits-(kind==10)),stack_insn(0xc7,0,0,0,64-bits-(kind==10))});
  code.push_back(stack_insn(0x95));unsigned target_start=code.size();code[0].imm=target_start-1;
  code.insert(code.end(),{stack_insn(0xb7,0,0,0,kind==11?2:kind==12?257:type==4?1:7),stack_insn(0x95)});
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=target_start;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=2;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"small_result","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(kind==1||kind==2||kind==7||kind==9||kind==10)passed=passed&&std::strstr(log.data(),"native input has only its low");
  if(kind==5)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  if(kind==11)passed=passed&&std::strstr(log.data(),"Boolean result is not zero or one");
  FILE *file=std::fopen((std::string(directory)+"/"+name+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",name.c_str(),rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned form=0;form<4;form++)for(unsigned kind=0;kind<9;kind++) {
  unsigned size=form==0?3:form==1?4:form==2?11:12;
  unsigned bytes=size>8?size-8:size,tail=size>8?3:0;
  const char *kinds[]={"wide","normalized","forward","spill_low","spill_padding","word_copy","right_shift","exhausted_shift","signed_shift"};
  std::string name="record_result_"+std::to_string(size)+"_"+kinds[kind];
  bool expected=kind==1||kind==2||kind==3||(kind==5&&bytes==4);
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),byte=btf__add_int(types,"unsigned char",1,0);
  int array=btf__add_array(types,word,byte,size),record=btf__add_struct(types,"result_record",size);
  btf__add_field(types,"bytes",array,0,0);
  int rp=btf__add_func_proto(types,kind==2?record:word),root=btf__add_func(types,"record_result_root",BTF_FUNC_GLOBAL,rp);
  btf__add_decl_tag(types,kind==3||kind==4?"bpf:stack-args:0:0:8:8":"bpf:stack-args:0:0:0:8",root,-1);
  int tp=btf__add_func_proto(types,record),target=btf__add_func(types,"record_result_target",BTF_FUNC_GLOBAL,tp);
  btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",target,-1);
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code={stack_insn(0x85,0,1)};
  if(kind==1)code.push_back(bytes==4?stack_insn(0xbc,tail,tail):stack_insn(0x57,tail,0,0,0xffffff));
  if(kind==3||kind==4)code.insert(code.end(),{stack_insn(0x6b,10,tail,-8),stack_insn(kind==3?0x69:0x79,0,10,-8)});
  else if(kind==5)code.push_back(stack_insn(0xbc,0,tail));
  else if(tail&&kind!=2)code.push_back(stack_insn(0xbf,0,tail));
  if(kind>=6)code.push_back(stack_insn(kind==8?0xc7:0x77,0,0,0,kind==7?bytes*8:8));
  code.push_back(stack_insn(0x95));unsigned start=code.size();code[0].imm=start-1;
  code.push_back(stack_insn(0xb7,0,0,0,7));if(size>8)code.push_back(stack_insn(0xb7,3,0,0,5));
  code.push_back(stack_insn(0x95));
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=start;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=2;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"record_result","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(kind==0||kind>=6||(kind==5&&bytes==3))passed=passed&&std::strstr(log.data(),"native input has only its low");
  if(kind==4)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  FILE *file=std::fopen((std::string(directory)+"/"+name+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",name.c_str(),rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned form=0;form<4;form++)for(unsigned stacked=0;stacked<2;stacked++)for(unsigned kind=0;kind<5;kind++) {
  if(stacked&&kind==4)continue;
  unsigned size=form==0?3:form==1?4:form==2?11:12,bytes=size>8?size-8:size;
  const char *kinds[]={"wide","normalized","spill_low","spill_padding","forward"};
  std::string name="record_argument_"+std::to_string(size)+(stacked?"_stack_":"_register_")+kinds[kind];
  bool expected=kind==1||kind==2||kind==4;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),byte=btf__add_int(types,"unsigned char",1,0);
  int array=btf__add_array(types,word,byte,size),record=btf__add_struct(types,"argument_record",size);
  btf__add_field(types,"bytes",array,0,0);
  auto prototype=[&](){int proto=btf__add_func_proto(types,word);
   if(stacked)for(unsigned i=0;i<7;i++)btf__add_func_param(types,"prefix",word);
   btf__add_func_param(types,"record",record);return proto;};
  int root=btf__add_func(types,"record_argument_root",BTF_FUNC_GLOBAL,prototype());
  unsigned incoming=stacked?8+((size+7)/8)*8:0;
  std::string frame="bpf:stack-args:"+std::to_string(incoming)+":0:"+std::to_string(kind==2||kind==3?8:0)+":8";
  btf__add_decl_tag(types,frame.c_str(),root,-1);
  int target=0;
  if(kind==4&&!stacked) {
   target=btf__add_func(types,"record_argument_target",BTF_FUNC_GLOBAL,prototype());
   btf__add_decl_tag(types,"bpf:stack-args:0:0:0:8",target,-1);
  }
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  unsigned tail=size>8?2:1,offset=24+(size>8?8:0);
  if(target)code.push_back(stack_insn(0x85,0,1,0,1));
  else if(stacked)code.push_back(stack_insn(kind==0?0x79:bytes==4?0x61:0x69,0,14,offset));
  else code.push_back(stack_insn(0xbf,0,tail));
  if(!target&&!stacked&&kind==1)code.push_back(bytes==4?stack_insn(0xbc,0,0):stack_insn(0x57,0,0,0,0xffffff));
  if(kind==2||kind==3)code.insert(code.end(),{stack_insn(0x6b,10,0,-8),stack_insn(kind==2?0x69:0x79,0,10,-8)});
  if(kind==3&&stacked)code[0]=stack_insn(0x71,0,14,offset+bytes);
  code.push_back(stack_insn(0x95));unsigned start=code.size();
  if(target) {
   code[0].imm=start-1;code.push_back(stack_insn(0xbf,0,tail));
   code.push_back(bytes==4?stack_insn(0xbc,0,0):stack_insn(0x57,0,0,0,0xffffff));code.push_back(stack_insn(0x95));
  }
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=start;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=target?2:1;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"record_argument","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(kind==0&&!stacked)passed=passed&&std::strstr(log.data(),"native input has only its low");
  if((kind==0&&stacked)||kind==3)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  FILE *file=std::fopen((std::string(directory)+"/"+name+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",name.c_str(),rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 if(native_entries)for(unsigned leading=0;leading<2;leading++)for(unsigned kind=0;kind<4;kind++) {
  bool caller=kind>=2,expected=kind==1||kind==2;
  std::string name=std::string("noclass_")+(leading?"leading_":"trailing_")+(kind==0?"padding":kind==1?"value":kind==2?"forward":"missing_value");
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 1;
  int word=btf__add_int(types,"unsigned long",8,0),record=btf__add_struct(types,"noclass_record",16);
  btf__add_field(types,"value",word,leading?64:0,0);
  btf__add_decl_tag(types,"bpf:abi-align:8",record,-1);
  auto prototype=[&](bool arguments){int proto=btf__add_func_proto(types,word);
   if(arguments) {for(unsigned i=0;i<7;i++)btf__add_func_param(types,"prefix",word);
    btf__add_func_param(types,"record",record);}return proto;};
  int root=btf__add_func(types,"noclass_root",BTF_FUNC_GLOBAL,prototype(!caller));
  btf__add_decl_tag(types,caller?"bpf:stack-args:0:24:0:8":"bpf:stack-args:24:0:0:8",root,-1);
  int target=0;if(caller) {target=btf__add_func(types,"noclass_target",BTF_FUNC_GLOBAL,prototype(true));
   btf__add_decl_tag(types,"bpf:stack-args:24:0:0:8",target,-1);}
  if(btf__load_into_kernel(types)){btf__free(types);return 1;}
  std::vector<bpf_insn> code;
  if(caller) {
   for(unsigned i=0;i<6;i++)code.push_back(stack_insn(0xb7,i==5?12:1+i,0,0,i+1));
   code.push_back(stack_insn(0x7a,11,0,0,7));
   if(kind==2)code.push_back(stack_insn(0x7a,11,0,leading?16:8,17));
   code.push_back(stack_insn(0x85,0,1,0,1));code.push_back(stack_insn(0x95));
  } else {
   code.push_back(stack_insn(0x79,0,14,24+((kind==0?!leading:leading)?8:0)));
   code.push_back(stack_insn(0x95));
  }
  unsigned start=code.size();
  if(caller) {code[start-2].imm=1;code.push_back(stack_insn(0x79,0,14,leading?32:24));code.push_back(stack_insn(0x95));}
  bpf_func_info info[2]{};info[0].type_id=root;info[1].type_id=target;info[1].insn_off=start;
  std::vector<char> log(1<<20);bpf_prog_load_opts options{};options.sz=sizeof(options);
  options.prog_flags=BPF_F_EBPFOS_COMPONENT;options.expected_attach_type=BPF_TRACE_REPLACE;
  options.prog_btf_fd=btf__fd(types);options.func_info=info;options.func_info_cnt=caller?2:1;
  options.func_info_rec_size=sizeof(info[0]);options.log_buf=log.data();options.log_size=log.size();options.log_level=2;
  int fd=bpf_prog_load(BPF_PROG_TYPE_TRACING,"noclass","GPL",code.data(),code.size(),&options);
  int rc=fd<0?fd:0;bool passed=(fd>=0)==expected&&!std::strstr(log.data(),"verifier bug");
  if(kind==0)passed=passed&&std::strstr(log.data(),"invalid read from stack");
  FILE *file=std::fopen((std::string(directory)+"/"+name+".verifier").c_str(),"w");
  if(!file)return 1;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  std::fprintf(csv,"%s,%d,%u,%u\n",name.c_str(),rc,expected,passed);
  errors+=!passed;if(fd>=0)close(fd);btf__free(types);
 }
 std::fclose(csv);return errors;
}
