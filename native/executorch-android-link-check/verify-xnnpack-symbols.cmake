# Link evidence only. A constructor/kernel symbol does not prove execution.
execute_process(COMMAND "${NM}" --defined-only --format=posix "${PROBE}"
  RESULT_VARIABLE status OUTPUT_VARIABLE symbols)
if(NOT status STREQUAL "0")
  message(FATAL_ERROR "Could not read the unstripped delegate link probe")
endif()
foreach(symbol IN ITEMS p2p_check_xnnpack_registry _GLOBAL__sub_I_XNNPACKBackend.cpp
                        xnn_create_runtime_v3
                        xnn_qd8_f32_qb4w_gemm_minmax_ukernel_1x16c4__neondot)
  string(REPLACE "." "\\." pattern "${symbol}")
  if(NOT symbols MATCHES "(^|\n)${pattern} [Tt] ")
    message(FATAL_ERROR "Missing defined XNNPACK probe symbol: ${symbol}")
  endif()
endforeach()
message(STATUS "XNNPACK registry constructor, runtime and dot-product kernel retained")
