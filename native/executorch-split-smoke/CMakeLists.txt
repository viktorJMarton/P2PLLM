cmake_minimum_required(VERSION 3.24)
project(p2p_split_smoke LANGUAGES C CXX)

if(NOT EXECUTORCH_SOURCE OR NOT FIXTURE_HEADER_DIR)
  message(FATAL_ERROR "Pinned ExecuTorch source and generated fixture header are required")
endif()
if(NOT EXISTS "${FIXTURE_HEADER_DIR}/fixture-receipt.json")
  message(FATAL_ERROR "Generate the exact pinned fixture before building")
endif()
find_package(Git REQUIRED)
set(_source_pins
  ".|3b60683923245cf472b7323426920e15623ba361"
  "third-party/json|ac0133ea89a8fd730a9cc9649c5226a9995dc3e1"
  "third-party/gflags|a738fdf9338412f83ab3f26f31ac11ed3f3ec4bd"
  "third-party/flatbuffers|595bf0007ab1929570c7671f091313c8fc20644e"
  "third-party/flatcc|896db54787e8b730a6be482c69324751f3f5f117"
  "backends/xnnpack/third-party/FXdiv|b408327ac2a15ec3e43352421954f5b1967701d1")
foreach(entry IN LISTS _source_pins)
  string(REPLACE "|" ";" parts "${entry}")
  list(GET parts 0 relative)
  list(GET parts 1 expected)
  execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${EXECUTORCH_SOURCE}/${relative}" rev-parse HEAD
    RESULT_VARIABLE rc OUTPUT_VARIABLE revision OUTPUT_STRIP_TRAILING_WHITESPACE)
  if(NOT rc EQUAL 0 OR NOT revision STREQUAL expected)
    message(FATAL_ERROR "Pinned source does not match: ${relative}")
  endif()
endforeach()
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(BUILD_TESTING OFF CACHE BOOL "" FORCE)
foreach(feature IN ITEMS EXTENSION_DATA_LOADER EXTENSION_FLAT_TENSOR EXTENSION_MODULE
                         EXTENSION_NAMED_DATA_MAP EXTENSION_TENSOR PORTABLE_OPS)
  set(EXECUTORCH_BUILD_${feature} ON CACHE BOOL "" FORCE)
endforeach()
foreach(feature IN ITEMS PTHREADPOOL CPUINFO XNNPACK EXTENSION_LLM EXTENSION_LLM_RUNNER
                         KERNELS_OPTIMIZED KERNELS_QUANTIZED KERNELS_LLM PYBIND EXECUTOR_RUNNER)
  set(EXECUTORCH_BUILD_${feature} OFF CACHE BOOL "" FORCE)
endforeach()
set(EXECUTORCH_ENABLE_LOGGING OFF CACHE BOOL "" FORCE)
set(EXECUTORCH_ENABLE_EVENT_TRACER OFF CACHE BOOL "" FORCE)
add_subdirectory("${EXECUTORCH_SOURCE}" et-build EXCLUDE_FROM_ALL)
add_executable(p2p_split_smoke smoke.cpp standalone.cpp)
target_include_directories(p2p_split_smoke PRIVATE "${FIXTURE_HEADER_DIR}")
target_link_libraries(p2p_split_smoke PRIVATE executorch extension_module_static extension_tensor
                       portable_ops_lib)
if(P2P_ANDROID_CLANG)
  # This stand-alone lab binary is not JNI; keep the NDK C++ runtime inside it.
  target_link_options(p2p_split_smoke PRIVATE -static-libstdc++)
  target_link_libraries(p2p_split_smoke PRIVATE log)
endif()

option(P2P_BIONIC_USER_EMULATION "Build a separate static Bionic probe for QEMU user mode" OFF)
if(P2P_BIONIC_USER_EMULATION)
  if(NOT P2P_ANDROID_CLANG)
    message(FATAL_ERROR "Static Bionic emulation requires the pinned Android cross toolchain")
  endif()
  enable_language(ASM)
  add_executable(p2p_split_smoke_static smoke.cpp standalone.cpp static_bionic_tls.S)
  target_include_directories(p2p_split_smoke_static PRIVATE "${FIXTURE_HEADER_DIR}")
  target_link_libraries(p2p_split_smoke_static PRIVATE executorch extension_module_static
                        extension_tensor portable_ops_lib)
  target_link_options(p2p_split_smoke_static PRIVATE -static -Wl,--undefined=p2p_tls_align)
endif()

option(P2P_BUILD_SPLIT_JNI_LAB "Build the standalone Android synthetic JNI library" OFF)
if(P2P_BUILD_SPLIT_JNI_LAB)
  if(NOT P2P_ANDROID_CLANG)
    message(FATAL_ERROR "The synthetic JNI library requires the pinned Android cross toolchain")
  endif()
  # Not registered with Gradle or used by the production app. Hide the toy
  # fixture internals and linked static symbols from other native libraries.
  add_library(p2p_split_jni_lab SHARED smoke.cpp jni_lab.cpp)
  set_target_properties(p2p_split_jni_lab PROPERTIES CXX_VISIBILITY_PRESET hidden
                        VISIBILITY_INLINES_HIDDEN YES)
  target_include_directories(p2p_split_jni_lab PRIVATE "${FIXTURE_HEADER_DIR}")
  target_link_libraries(p2p_split_jni_lab PRIVATE executorch extension_module_static
                        extension_tensor portable_ops_lib log)
  target_link_options(p2p_split_jni_lab PRIVATE -static-libstdc++
                      -Wl,--exclude-libs,ALL -Wl,--no-undefined)
endif()
