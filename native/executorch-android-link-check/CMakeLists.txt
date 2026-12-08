cmake_minimum_required(VERSION 3.24)
project(p2p_android_link_checks LANGUAGES C CXX)
option(P2P_XNNPACK_LINK_CHECK "Build the isolated XNNPACK delegate link probe" OFF)
option(P2P_OPTIMIZED_JNI_LINK_CHECK "Link the app JNI with the optimized Android runtime in the lab" OFF)
if(P2P_XNNPACK_LINK_CHECK AND P2P_OPTIMIZED_JNI_LINK_CHECK)
  message(FATAL_ERROR "Select only one native link check")
endif()


if(NOT P2P_ANDROID_CLANG OR NOT EXECUTORCH_SOURCE)
  message(FATAL_ERROR "Pinned Android toolchain and ExecuTorch source required")
endif()
find_package(Git REQUIRED)
function(require_git_pin link_checkout parent gitlink)
  if(NOT EXISTS "${link_checkout}/.git")
    message(FATAL_ERROR "Required Git checkout missing: ${gitlink}")
  endif()
  execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${link_checkout}" rev-parse HEAD
    RESULT_VARIABLE status OUTPUT_VARIABLE actual OUTPUT_STRIP_TRAILING_WHITESPACE)
  if(gitlink STREQUAL ".")
    set(expected 3b60683923245cf472b7323426920e15623ba361)
  else()
    execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${parent}" ls-tree HEAD -- "${gitlink}"
      RESULT_VARIABLE tree_status OUTPUT_VARIABLE entry OUTPUT_STRIP_TRAILING_WHITESPACE)
    if(NOT tree_status EQUAL 0 OR NOT entry MATCHES "^160000 commit ([a-f0-9]+)[\t ]")
      message(FATAL_ERROR "Expected pinned gitlink: ${gitlink}")
    endif()
    set(expected "${CMAKE_MATCH_1}")
  endif()
  # Used submodules are checked individually below; unrelated ones do not
  # block this probe. The current checkout itself must still be clean.
  execute_process(COMMAND "${GIT_EXECUTABLE}" -C "${link_checkout}" status --porcelain --untracked-files=normal --ignore-submodules=all
    RESULT_VARIABLE dirty_status OUTPUT_VARIABLE dirty OUTPUT_STRIP_TRAILING_WHITESPACE)
  if(NOT status EQUAL 0 OR NOT actual STREQUAL expected OR NOT dirty_status EQUAL 0 OR NOT dirty STREQUAL "")
    message(FATAL_ERROR "Mismatch or modified Git checkout: ${gitlink}")
  endif()
endfunction()
require_git_pin("${EXECUTORCH_SOURCE}" "" ".")
foreach(dir IN ITEMS third-party/gflags third-party/json third-party/flatbuffers
                     third-party/flatcc backends/xnnpack/third-party/FXdiv
                     backends/xnnpack/third-party/pthreadpool backends/xnnpack/third-party/cpuinfo)
  require_git_pin("${EXECUTORCH_SOURCE}/${dir}" "${EXECUTORCH_SOURCE}" "${dir}")
endforeach()
if(P2P_XNNPACK_LINK_CHECK OR P2P_OPTIMIZED_JNI_LINK_CHECK)
  foreach(dir IN ITEMS FP16 XNNPACK)
    set(gitlink "backends/xnnpack/third-party/${dir}")
    require_git_pin("${EXECUTORCH_SOURCE}/${gitlink}" "${EXECUTORCH_SOURCE}" "${gitlink}")
  endforeach()
endif()
if(NOT P2P_XNNPACK_LINK_CHECK)
  set(tokenizers "${EXECUTORCH_SOURCE}/extension/llm/tokenizers")
  require_git_pin("${tokenizers}" "${EXECUTORCH_SOURCE}" extension/llm/tokenizers)
  foreach(dir IN ITEMS abseil-cpp json pcre2 re2 sentencepiece)
    require_git_pin("${tokenizers}/third-party/${dir}" "${tokenizers}" "third-party/${dir}")
  endforeach()
endif()

if(P2P_OPTIMIZED_JNI_LINK_CHECK)
  foreach(dir IN ITEMS kernels/optimized/third-party/eigen third-party/ao third-party/pocketfft)
    require_git_pin("${EXECUTORCH_SOURCE}/${dir}" "${EXECUTORCH_SOURCE}" "${dir}")
  endforeach()
  # Keep the upstream-pinned archive mandatory and offline at configure time.
  # Never point the target at an arbitrary KleidiAI source directory or wheel.
  if(NOT EXISTS "${P2P_KLEIDIAI_ARCHIVE}" OR IS_DIRECTORY "${P2P_KLEIDIAI_ARCHIVE}")
    message(FATAL_ERROR "The pinned KleidiAI ZIP is required for the optimized JNI link check")
  endif()
  file(SHA256 "${P2P_KLEIDIAI_ARCHIVE}" kleidi_sha256)
  if(NOT kleidi_sha256 STREQUAL "b147799b94c51f5e57492930bfd9e5294fb7ffe44fee1dbcd3f8048adeedd5e3")
    message(FATAL_ERROR "KleidiAI ZIP digest mismatch")
  endif()
  set(kleidi_stage "${CMAKE_CURRENT_BINARY_DIR}/p2p-verified-kleidiai")
  file(REMOVE_RECURSE "${kleidi_stage}")
  file(MAKE_DIRECTORY "${kleidi_stage}")
  file(ARCHIVE_EXTRACT INPUT "${P2P_KLEIDIAI_ARCHIVE}" DESTINATION "${kleidi_stage}")
  set(KLEIDIAI_SOURCE_DIR "${kleidi_stage}/kleidiai-b87ef9c94f45f11c81a6b1fdaed1b2b45ea58c0c")
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(BUILD_TESTING OFF CACHE BOOL "" FORCE)
foreach(feature IN ITEMS PTHREADPOOL CPUINFO)
  set(EXECUTORCH_BUILD_${feature} ON CACHE BOOL "" FORCE)
endforeach()
foreach(feature IN ITEMS EXTENSION_DATA_LOADER EXTENSION_FLAT_TENSOR EXTENSION_MODULE
                         EXTENSION_NAMED_DATA_MAP EXTENSION_TENSOR EXTENSION_LLM
                         EXTENSION_LLM_RUNNER)
  if(P2P_XNNPACK_LINK_CHECK)
    set(EXECUTORCH_BUILD_${feature} OFF CACHE BOOL "" FORCE)
  else()
    set(EXECUTORCH_BUILD_${feature} ON CACHE BOOL "" FORCE)
  endif()
endforeach()
foreach(feature IN ITEMS KERNELS_OPTIMIZED KERNELS_QUANTIZED KERNELS_LLM)
  set(EXECUTORCH_BUILD_${feature} ${P2P_OPTIMIZED_JNI_LINK_CHECK} CACHE BOOL "" FORCE)
endforeach()
foreach(feature IN ITEMS PYBIND EXECUTOR_RUNNER SHARED)
  set(EXECUTORCH_BUILD_${feature} OFF CACHE BOOL "" FORCE)
endforeach()
if(P2P_XNNPACK_LINK_CHECK OR P2P_OPTIMIZED_JNI_LINK_CHECK)
  set(EXECUTORCH_BUILD_XNNPACK ON CACHE BOOL "" FORCE)
else()
  set(EXECUTORCH_BUILD_XNNPACK OFF CACHE BOOL "" FORCE)
endif()
if(P2P_XNNPACK_LINK_CHECK)
  set(EXECUTORCH_BUILD_PORTABLE_OPS OFF CACHE BOOL "" FORCE)
else()
  # The optimized registry uses the portable kernel implementations, not the
  # portable registration archive. Upstream gates both targets on this flag.
  set(EXECUTORCH_BUILD_PORTABLE_OPS ON CACHE BOOL "" FORCE)
endif()
if(P2P_OPTIMIZED_JNI_LINK_CHECK)
  set(EXECUTORCH_XNNPACK_ENABLE_KLEIDI ON CACHE BOOL "" FORCE)
  set(XNNPACK_ENABLE_KLEIDIAI ON CACHE BOOL "" FORCE)
  set(XNNPACK_ENABLE_ARM_SME2 ON CACHE BOOL "" FORCE)
endif()
if(P2P_XNNPACK_LINK_CHECK)
  # This is deliberately not the production tuning/dispatch configuration.
  # No optional external KleidiAI download; no forced accelerator selection.
  set(EXECUTORCH_XNNPACK_ENABLE_KLEIDI OFF CACHE BOOL "" FORCE)
  set(XNNPACK_ENABLE_KLEIDIAI OFF CACHE BOOL "" FORCE)
  set(XNNPACK_ENABLE_ARM_SME2 OFF CACHE BOOL "" FORCE)
endif()
set(EXECUTORCH_ENABLE_LOGGING OFF CACHE BOOL "" FORCE)
set(EXECUTORCH_ENABLE_EVENT_TRACER OFF CACHE BOOL "" FORCE)
add_subdirectory("${EXECUTORCH_SOURCE}" et-build EXCLUDE_FROM_ALL)

# The minimal lab toolchain labels CMake's platform Linux, but target clang
# defines __ANDROID__. Include cpuinfo's same pinned Android implementation
# that its upstream CMake would add with a complete Android NDK toolchain.
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
  target_sources(cpuinfo PRIVATE
    "${EXECUTORCH_SOURCE}/backends/xnnpack/third-party/cpuinfo/src/arm/android/properties.c")
endif()
# The source graph also declares an Abseil target named "log". Select Bionic's
# API-26 linker stub explicitly rather than accidentally linking that target.
find_library(P2P_ANDROID_LOG NAMES log REQUIRED NO_DEFAULT_PATH PATHS
  "$ENV{P2P_ANDROID_NDK_ROOT}/toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib/aarch64-linux-android/26")

if(P2P_XNNPACK_LINK_CHECK)
  add_library(p2p_xnnpack_delegate_link_check SHARED xnnpack_delegate_probe.cpp)
  # The registration constructor has no direct caller; keep its actual object.
  # The other lists match the pinned llama example's XNNPACK dependencies.
  target_link_libraries(p2p_xnnpack_delegate_link_check PRIVATE
    executorch xnnpack_backend XNNPACK xnnpack-microkernels-prod "${P2P_ANDROID_LOG}")
  target_link_options(p2p_xnnpack_delegate_link_check PRIVATE
    -Wl,--no-undefined -Wl,--exclude-libs,ALL
    "LINKER:-Map,${CMAKE_CURRENT_BINARY_DIR}/xnnpack-delegate-link.map")
  add_custom_target(check_p2p_xnnpack_delegate_link
    COMMAND "${CMAKE_COMMAND}" "-DNM=${CMAKE_NM}"
      "-DPROBE=$<TARGET_FILE:p2p_xnnpack_delegate_link_check>"
      -P "${CMAKE_CURRENT_SOURCE_DIR}/verify-xnnpack-symbols.cmake"
    DEPENDS p2p_xnnpack_delegate_link_check VERBATIM)
  return()
endif()

# The cached NDK compiler toolchain uses Android Bionic without a full SDK.
# This upstream runner chooses a static lib on Android.
set(ANDROID ON)
add_subdirectory("${EXECUTORCH_SOURCE}/examples/models/llama/runner" llama-runner EXCLUDE_FROM_ALL)
if(P2P_OPTIMIZED_JNI_LINK_CHECK)
  set(jni_target p2p_inference_optimized_link_check)
  # Mirror the pinned llama example's registries. The optimized registry
  # already includes fallback operators; the portable registry would duplicate
  # registrations. An ordinary archive reference is not sufficient.
  set(kernel_libraries optimized_kernels cpublas eigen_blas
      optimized_native_cpu_ops_lib quantized_kernels quantized_ops_lib xnnpack_backend XNNPACK
      xnnpack-microkernels-prod kleidiai)
  # Optimized, quantized and XNNPACK already export retention flags.
  # The custom LLM registrations need explicit retention here.
else()
  set(jni_target p2p_inference_portable_link_check)
  set(kernel_libraries "$<LINK_LIBRARY:WHOLE_ARCHIVE,portable_ops_lib>")
endif()
add_library(${jni_target} SHARED ../executorch-adapter/inference.cpp)
target_link_libraries(${jni_target} PRIVATE
  llama_runner extension_threadpool executorch ${kernel_libraries} "${P2P_ANDROID_LOG}")
if(P2P_OPTIMIZED_JNI_LINK_CHECK)
  include("${EXECUTORCH_SOURCE}/tools/cmake/Utils.cmake")
  executorch_target_whole_archive(${jni_target} custom_ops)
  set(jni_link_map "${CMAKE_CURRENT_BINARY_DIR}/optimized-jni-link.map")
  target_link_options(${jni_target} PRIVATE "LINKER:-Map,${jni_link_map}")
  add_custom_target(check_p2p_inference_optimized_link
    COMMAND "${CMAKE_COMMAND}" "-DNM=${CMAKE_NM}" "-DREADELF=${CMAKE_READELF}"
      "-DPROBE=$<TARGET_FILE:${jni_target}>" "-DLINK_MAP=${jni_link_map}"
      -P "${CMAKE_CURRENT_SOURCE_DIR}/verify-optimized-jni.cmake"
    DEPENDS ${jni_target} VERBATIM)
endif()
target_link_options(${jni_target} PRIVATE
  -Wl,--no-undefined -Wl,--no-as-needed -Wl,--exclude-libs,ALL -Wl,-Bsymbolic
  -Wl,--wrap=printf -Wl,--wrap=fprintf -Wl,--wrap=puts -Wl,--wrap=putchar)
