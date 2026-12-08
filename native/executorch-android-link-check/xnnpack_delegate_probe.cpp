#include <executorch/backends/xnnpack/runtime/XNNPACKBackend.h>
#include <executorch/runtime/backend/interface.h>

// Link-only consumer; this is not JNI and does not load or execute a model.
extern "C" bool p2p_check_xnnpack_registry() {
  return executorch::runtime::get_backend_class(
             executorch::backends::xnnpack::xnnpack_backend_key) != nullptr;
}
