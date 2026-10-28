cmake_minimum_required(VERSION 3.20)
project(BPFCompiler LANGUAGES C CXX)
find_package(LLVM 18.1 REQUIRED CONFIG)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
get_filename_component(PROJECT_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../../.." ABSOLUTE)
if(NOT EXISTS "${LLVM_BPF_SOURCE}/BPF.td")
  message(FATAL_ERROR "Set LLVM_BPF_SOURCE to the patched upstream LLVM BPF target directory")
endif()
find_program(LLVM_TABLEGEN NAMES llvm-tblgen-18 REQUIRED)
include_directories(SYSTEM ${LLVM_INCLUDE_DIRS})
include_directories("${LLVM_BPF_SOURCE}" "${CMAKE_CURRENT_BINARY_DIR}"
                    "${PROJECT_ROOT}/kernel/tools/lib")
add_definitions(${LLVM_DEFINITIONS})
add_compile_options(-fno-exceptions)
set(table_names AsmMatcher AsmWriter CallingConv DAGISel DisassemblerTables
                InstrInfo MCCodeEmitter RegisterInfo SubtargetInfo GlobalISel RegisterBank)
set(table_actions asm-matcher asm-writer callingconv dag-isel disassembler
                  instr-info emitter register-info subtarget global-isel register-bank)
file(GLOB_RECURSE table_sources "${LLVM_BPF_SOURCE}/*.td")
set(generated)
foreach(index RANGE 0 10)
  list(GET table_names ${index} name)
  list(GET table_actions ${index} action)
  set(output "${CMAKE_CURRENT_BINARY_DIR}/BPFGen${name}.inc")
  add_custom_command(OUTPUT "${output}"
    COMMAND "${LLVM_TABLEGEN}" "-gen-${action}" -I "${LLVM_BPF_SOURCE}"
            -I "${LLVM_INCLUDE_DIRS}" "${LLVM_BPF_SOURCE}/BPF.td" -o "${output}"
    DEPENDS ${table_sources} VERBATIM)
  list(APPEND generated "${output}")
endforeach()
file(GLOB_RECURSE target_sources "${LLVM_BPF_SOURCE}/*.cpp")
add_library(LLVMModifiedBPFTarget STATIC ${target_sources} ${generated})
llvm_map_components_to_libnames(core_libraries Analysis AsmPrinter CodeGen CodeGenTypes
  Core GlobalISel IPO IRReader MC MCParser Passes ScalarOpts SelectionDAG Support Target TargetParser TransformUtils)
add_executable(bpf-codegen "${PROJECT_ROOT}/tools/componentizer/whole_kernel/bpf_codegen.cpp")
target_link_libraries(bpf-codegen PRIVATE "-Wl,--start-group"
                      LLVMModifiedBPFTarget ${core_libraries} "-Wl,--end-group")
