cmake_minimum_required(VERSION 3.20)
project(BPFCompiler LANGUAGES C CXX)
find_package(LLVM 18.1 REQUIRED CONFIG)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
get_filename_component(PROJECT_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../../.." ABSOLUTE)
include("${PROJECT_ROOT}/tools/toolchain/targets.cmake")
function(bpf_backend)
# The installed LLVM SDK supplies the core; only its pinned upstream BPF
# target is fetched and rebuilt. An explicit patched source directory still
# supports offline builds.
if(NOT LLVM_BPF_SOURCE OR LLVM_BPF_SOURCE STREQUAL "auto")
  set(upstream "${CMAKE_CURRENT_BINARY_DIR}/upstream")
  set(LLVM_BPF_SOURCE "${CMAKE_CURRENT_BINARY_DIR}/native-BPF")
  if(TRUE)
  file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/upstream-files.txt" upstream_files)
  foreach(name IN LISTS upstream_files)
    if(NOT EXISTS "${upstream}/${name}")
      get_filename_component(parent "${upstream}/${name}" DIRECTORY)
      file(MAKE_DIRECTORY "${parent}")
      # Match CMake's upstream downloader recovery for transient transport errors.
      foreach(attempt RANGE 0 5)
        file(DOWNLOAD "https://raw.githubusercontent.com/llvm/llvm-project/llvmorg-18.1.3/llvm/lib/Target/BPF/${name}"
             "${upstream}/${name}" STATUS status)
        list(GET status 0 error)
        if(NOT error MATCHES "^(6|7|8|15|28)$" OR attempt EQUAL 5)
          break()
        endif()
        message(STATUS "Retry upstream BPF/${name}: ${status}")
      endforeach()
      if(error)
        file(REMOVE "${upstream}/${name}")
        message(FATAL_ERROR "Cannot fetch upstream BPF/${name}: ${status}")
      endif()
    endif()
  endforeach()

  endif()
  # The patched target is rebuilt from upstream whenever a patch is newer than
  # the last application (audit 2026-11-07 F06): the patches apply in a new
  # staging folder, and files whose bytes changed replace their old copies,
  # so unchanged sources keep their times and Ninja rebuilds only what a patch
  # changed. Nothing is deleted.
  set(patch_names native-abi.patch enum-forward.patch stack-args.patch unreachable-exit.patch bit-counts.patch native-varargs.patch native-call-clobbers.patch native-word-memory.patch native-sequences.patch backend-errors.patch constant-pools.patch)
  set(patch_files)
  foreach(name IN LISTS patch_names)
    list(APPEND patch_files "${CMAKE_CURRENT_SOURCE_DIR}/${name}")
  endforeach()
  set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${patch_files}
               "${CMAKE_CURRENT_SOURCE_DIR}/upstream-files.txt")
  set(applied "${LLVM_BPF_SOURCE}/.patches-applied")
  set(stale FALSE)
  if(NOT EXISTS "${applied}")
    set(stale TRUE)
  else()
    foreach(file IN LISTS patch_files)
      if("${file}" IS_NEWER_THAN "${applied}")
        set(stale TRUE)
      endif()
    endforeach()
  endif()
  if(stale)
    string(TIMESTAMP stamp "%Y%m%dT%H%M%S" UTC)
    set(staging "${CMAKE_CURRENT_BINARY_DIR}/native-BPF-staging-${stamp}")
    file(MAKE_DIRECTORY "${staging}")
    file(COPY "${upstream}/" DESTINATION "${staging}")
    foreach(name IN LISTS patch_names)
      execute_process(COMMAND patch --batch -p5 -i "${CMAKE_CURRENT_SOURCE_DIR}/${name}"
                      WORKING_DIRECTORY "${staging}" RESULT_VARIABLE error)
      if(error)
        message(FATAL_ERROR "Cannot apply upstream BPF ${name}")
      endif()
    endforeach()
    file(MAKE_DIRECTORY "${LLVM_BPF_SOURCE}")
    file(GLOB_RECURSE staged RELATIVE "${staging}" "${staging}/*")
    foreach(name IN LISTS staged)
      get_filename_component(parent "${LLVM_BPF_SOURCE}/${name}" DIRECTORY)
      file(MAKE_DIRECTORY "${parent}")
      file(COPY_FILE "${staging}/${name}" "${LLVM_BPF_SOURCE}/${name}" ONLY_IF_DIFFERENT)
    endforeach()
    file(TOUCH "${applied}")
  endif()
endif()
if(NOT EXISTS "${LLVM_BPF_SOURCE}/BPF.td")
  message(FATAL_ERROR "Set LLVM_BPF_SOURCE to the patched upstream LLVM BPF target directory")
endif()
find_program(LLVM_TABLEGEN NAMES llvm-tblgen-18 REQUIRED)
set(backend_includes "${LLVM_BPF_SOURCE}" "${CMAKE_CURRENT_BINARY_DIR}"
                     "${PROJECT_ROOT}/kernel/tools/lib"
                     "${PROJECT_ROOT}/tools/componentizer")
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
add_library(LLVMModifiedBPFTarget STATIC EXCLUDE_FROM_ALL ${target_sources} ${generated})
set_source_files_properties("${LLVM_BPF_SOURCE}/BPFNativeSequence.cpp" PROPERTIES
                           COMPILE_DEFINITIONS LLVM_BPF_NATIVE_X86)
llvm_map_components_to_libnames(core_libraries Analysis AsmPrinter CodeGen CodeGenTypes
  Core GlobalISel IPO IRReader MC MCParser Passes ScalarOpts SelectionDAG Support Target TargetParser TransformUtils
  X86AsmParser X86Desc X86Info)
add_executable(bpf-codegen EXCLUDE_FROM_ALL "${PROJECT_ROOT}/tools/componentizer/whole_kernel/bpf_codegen.cpp")
target_include_directories(bpf-codegen PRIVATE "${PROJECT_ROOT}/kernel/tools/lib"
                           "${PROJECT_ROOT}/kernel/tools/include/uapi")
target_link_libraries(bpf-codegen PRIVATE "-Wl,--start-group"
                      LLVMModifiedBPFTarget ${core_libraries} "-Wl,--end-group"
                      "${CMAKE_CURRENT_BINARY_DIR}/libbpf-native/libbpf.a" elf z zstd)
target_compile_options(LLVMModifiedBPFTarget PRIVATE -O3)
target_compile_definitions(LLVMModifiedBPFTarget PRIVATE NDEBUG)
target_compile_options(bpf-codegen PRIVATE -O3)
target_compile_definitions(bpf-codegen PRIVATE NDEBUG)
foreach(target LLVMModifiedBPFTarget bpf-codegen)
  set_property(TARGET ${target} PROPERTY CXX_EXTENSIONS ON)
  target_include_directories(${target} SYSTEM PRIVATE ${LLVM_INCLUDE_DIRS})
  target_include_directories(${target} PRIVATE ${backend_includes})
  target_compile_definitions(${target} PRIVATE ${LLVM_DEFINITIONS})
  target_compile_options(${target} PRIVATE -fno-exceptions)
endforeach()
add_dependencies(bpf-codegen libbpf-native)
set_target_properties(bpf-codegen PROPERTIES RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")

endfunction()
bpf_backend()
