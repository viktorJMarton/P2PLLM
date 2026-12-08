cmake_minimum_required(VERSION 3.24)

# Link evidence only; no model, Android loader or runtime code is executed.
execute_process(COMMAND "${READELF}" -h -d "${PROBE}"
  RESULT_VARIABLE status OUTPUT_VARIABLE elf)
if(NOT status STREQUAL "0" OR
   NOT elf MATCHES "Machine:[ \t]+AArch64" OR NOT elf MATCHES "Type:[ \t]+DYN" OR
   elf MATCHES "\\((RPATH|RUNPATH)\\)")
  message(FATAL_ERROR "Expected AArch64 shared object without runtime search paths")
endif()
string(REGEX MATCHALL "\\(NEEDED\\)[^\n]+" needed "${elf}")
set(allowed_needed liblog.so libc++_shared.so libm.so libdl.so libc.so)
foreach(entry IN LISTS needed)
  string(REGEX MATCH "\\[([^]]+)\\]" matched "${entry}")
  if(NOT matched OR NOT CMAKE_MATCH_1 IN_LIST allowed_needed)
    message(FATAL_ERROR "Unexpected ELF dependency: ${entry}")
  endif()
  list(APPEND seen_needed "${CMAKE_MATCH_1}")
endforeach()
if(NOT "libc.so" IN_LIST seen_needed OR NOT "libc++_shared.so" IN_LIST seen_needed)
  message(FATAL_ERROR "Missing expected Android C/C++ runtime dependencies")
endif()

execute_process(COMMAND "${NM}" -D --defined-only --format=posix "${PROBE}"
  RESULT_VARIABLE status OUTPUT_VARIABLE exports)
if(NOT status STREQUAL "0")
  message(FATAL_ERROR "Could not read the app JNI exports")
endif()
foreach(operation IN ITEMS generate cancel)
  if(NOT exports MATCHES "(^|\n)Java_org_p2pai_app_LocalInferenceNative_${operation} T ")
    message(FATAL_ERROR "Missing app JNI export: ${operation}")
  endif()
endforeach()

# These are actual ELF initializer contributions, not build dependencies or
# archive names appearing elsewhere in the linker invocation.
file(STRINGS "${LINK_MAP}" initializers REGEX "\\):\\(\\.init_array")
foreach(registry IN ITEMS optimized_native_cpu_ops_lib quantized_ops_lib custom_ops xnnpack_backend)
  string(FIND "${initializers}" "lib${registry}.a(" retained)
  if(retained LESS 0)
    message(FATAL_ERROR "Missing retained initializer from ${registry}")
  endif()
endforeach()
foreach(registry IN ITEMS portable_ops_lib optimized_portable_ops_lib)
  string(FIND "${initializers}" "lib${registry}.a(" duplicate)
  if(NOT duplicate LESS 0)
    message(FATAL_ERROR "Unexpected second ATen registry: ${registry}")
  endif()
endforeach()
# Require an actual groupwise 4-bit matrix multiply implementation, not
# just a shared constant or an input packing routine from the archive.
file(STRINGS "${LINK_MAP}" kleidi_sections
  REGEX "libkleidiai\\.a\\(kai_matmul_clamp_f32_qai8dxp[^)]*qsi4c32p[^)]*neon_dotprod_asm\\.S\\.o\\):\\(\\.text")
if(NOT kleidi_sections)
  message(FATAL_ERROR "No KleidiAI 8-bit/4-bit NEON dot-product kernel reached the final link")
endif()
message(STATUS "Optimized Android JNI link: exports, dependencies, registries and KleidiAI retained")
