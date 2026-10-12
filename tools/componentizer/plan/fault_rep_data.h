// SPDX-License-Identifier: GPL-2.0-only
#pragma once
namespace koperation_data {
inline void emitFaultRepData(StringRef directory) {
  auto setup=nativeBytes("movq %rsi,%rcx\nmovq %rdx,%rsi");
  auto move=encode("rep movsb");
  if (move.size()!=1 || move.front().opcode!="MOVSB")
    report_fatal_error("REP fault recipe must contain one MOVSB");
  auto bytes=setup;
  bytes.append(move.front().bytes.begin(),move.front().bytes.end());
  unsigned fixup=bytes.size();
  auto output=nativeBytes("movq %rcx,%rax");
  bytes.append(output.begin(),output.end());
  std::string header=banner();
  header+="#define EBPFOS_FAULT_REP_MOVSB_NATIVE { "+cBytes(bytes)+" }\n";
  header+="#define EBPFOS_FAULT_REP_MOVSB_INSN "+std::to_string(setup.size())+"\n";
  header+="#define EBPFOS_FAULT_REP_MOVSB_FIXUP "+std::to_string(fixup)+"\n";
  for (unsigned type:{3U,14U}) {
    std::string semantics="fault-rep-movsb-v1:single-REP-MOVSB;DF=0;";
    semantics+="both-source-and-destination-typed-footprints=count;Linux-exception-type="+std::to_string(type)+";";
    semantics+="u64=remaining-count;forward-sequential-byte-accesses;source-flags-preserved";
    header+="#define EBPFOS_FAULT_REP_MOVSB_SHA256_"+std::to_string(type)+" { "+cBytes(digest(semantics))+" }\n";
  }
  // The ABI supplies a checked byte footprint, whereas MOVSQ consumes an
  // element count. SHR changes arithmetic flags; REP MOVS does not. Save the
  // current flags internally around that conversion, never caller-supplied
  // flag bits. Both stack operations finish before the faulting instruction.
  auto wordSetup=nativeBytes("movq %rsi,%rcx\npushfq\nshrq $3,%rcx\npopfq\nmovq %rdx,%rsi");
  auto wordMove=encode("rep movsq");
  if (wordMove.size()!=1 || wordMove.front().opcode!="MOVSQ")
    report_fatal_error("REP word fault recipe must contain one MOVSQ");
  auto wordBytes=wordSetup;
  wordBytes.append(wordMove.front().bytes.begin(),wordMove.front().bytes.end());
  unsigned wordFixup=wordBytes.size();wordBytes.append(output.begin(),output.end());
  header+="#define EBPFOS_FAULT_REP_MOVSQ_NATIVE { "+cBytes(wordBytes)+" }\n";
  header+="#define EBPFOS_FAULT_REP_MOVSQ_INSN "+std::to_string(wordSetup.size())+"\n";
  header+="#define EBPFOS_FAULT_REP_MOVSQ_FIXUP "+std::to_string(wordFixup)+"\n";
  for (unsigned type:{3U,14U}) {
    std::string semantics="fault-rep-movsq-v2:single-REP-MOVSQ;DF=0;";
    semantics+="both-source-and-destination-typed-footprints=byte-count;native-count=byte-count/8;";
    semantics+="Linux-exception-type="+std::to_string(type)+";u64=remaining-element-count;";
    semantics+="forward-sequential-qword-accesses;source-flags-preserved;internal-balanced-flags-save-around-count-conversion";
    header+="#define EBPFOS_FAULT_REP_MOVSQ_SHA256_"+std::to_string(type)+" { "+cBytes(digest(semantics))+" }\n";
  }
  write(directory,"koperation_fault_rep.generated.h",header);
}
} // namespace koperation_data
