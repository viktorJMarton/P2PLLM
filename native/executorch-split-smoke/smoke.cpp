#include <executorch/extension/module/module.h>
#include <executorch/extension/tensor/tensor.h>
#include <executorch/runtime/platform/runtime.h>
#include "fixture_bytes.h"

#include <array>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <string>
#include <utility>
#include <vector>
#include <sys/stat.h>
#include <unistd.h>

namespace {

class Fd {
 public:
  explicit Fd(int fd) : fd_(fd) {}
  ~Fd() { if (fd_ >= 0) ::close(fd_); }
  Fd(const Fd&) = delete;
  Fd& operator=(const Fd&) = delete;
  int get() const { return fd_; }
 private:
  int fd_;
};

template <size_t N>
bool checked(const std::string& path, const std::array<unsigned char, N>& expected) {
  Fd file(::open(path.c_str(), O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK));
  struct stat st {};
  if (file.get() < 0 || ::fstat(file.get(), &st) || !S_ISREG(st.st_mode)
      || st.st_size != static_cast<off_t>(N)) return false;
  std::array<unsigned char, N> actual{};
  size_t used = 0;
  while (used < N) {
    auto n = ::read(file.get(), actual.data() + used, N - used);
    if (n < 0 && errno == EINTR) continue;
    if (n <= 0) return false;
    used += static_cast<size_t>(n);
  }
  unsigned char extra = 0;
  auto n = ::read(file.get(), &extra, 1);
  return n == 0 && actual == expected;
}

template <size_t N>
bool write_exact(const std::string& path, const std::array<unsigned char, N>& bytes) {
  Fd file(::open(path.c_str(), O_WRONLY | O_CLOEXEC | O_NOFOLLOW | O_CREAT | O_EXCL, 0400));
  if (file.get() < 0) return false;
  size_t written = 0;
  while (written < N) {
    auto n = ::write(file.get(), bytes.data() + written, N - written);
    if (n < 0 && errno == EINTR) continue;
    if (n <= 0) return false;
    written += static_cast<size_t>(n);
  }
  return true;
}

class PrivateCopy {
 public:
  explicit PrivateCopy(const std::string& base) {
    directory = base + "/.verified-split-XXXXXX";
    if (::mkdtemp(directory.data()) == nullptr) directory.clear();
  }
  ~PrivateCopy() {
    if (!directory.empty()) {
      ::unlink((directory + "/toy.pte").c_str());
      ::unlink((directory + "/adapter.ptd").c_str());
      ::rmdir(directory.c_str());
    }
  }
  std::string directory;
};

int smoke(const std::string& base, const std::string& selection, bool arm_b) {
  using executorch::extension::Module;
  using executorch::extension::make_tensor_ptr;
  const auto& adapter = arm_b ? fixture_b : fixture_a;
  if (!checked(base + "/toy.pte", fixture_pte) || !checked(base + "/" + selection, adapter)) return 3;
  // Only copied *compiled-in* already matched bytes go to the parser, not the
  // original mutable staging paths. This is a fixed lab fixture, not user data.
  PrivateCopy verified(base);
  if (verified.directory.empty()) return 4;
  const auto model_path = verified.directory + "/toy.pte";
  const auto adapter_path = verified.directory + "/adapter.ptd";
  if (!write_exact(model_path, fixture_pte) || !write_exact(adapter_path, adapter)) return 4;

  executorch::runtime::runtime_init();
  Module module(model_path, adapter_path, Module::LoadMode::File);
  if (module.load_method("forward") != executorch::runtime::Error::Ok) return 5;
  constexpr std::array<std::array<float, 2>, 3> input{{{1, 2}, {3, -1}, {0, 0}}};
  constexpr std::array<std::array<float, 2>, 3> expected_a{{{3, 12}, {7, -12}, {1, -4}}};
  constexpr std::array<std::array<float, 2>, 3> expected_b{{{-1, 18}, {3, -6}, {-3, 2}}};
  for (size_t i = 0; i < input.size(); ++i) {
    auto values = std::vector<float>{input[i][0], input[i][1]};
    auto x = make_tensor_ptr({2}, std::move(values));
    auto result = module.forward(x);
    if (!result.ok() || result->size() != 1 || !(*result)[0].isTensor()) return 5;
    const auto tensor = (*result)[0].toTensor();
    if (tensor.dim() != 1 || tensor.size(0) != 2 || tensor.scalar_type() != executorch::aten::ScalarType::Float) return 5;
    const auto* out = tensor.const_data_ptr<float>();
    const auto& expected = arm_b ? expected_b[i] : expected_a[i];
    if (out[0] != expected[0] || out[1] != expected[1]) return 6;
  }
  return 0;
}
}  // namespace

int main(int argc, char** argv) {
  if (argc != 4) return 2;
  const std::string arm = argv[1], scenario = argv[2], base = argv[3];
  if ((arm != "a" && arm != "b") || base.empty() || base.front() != '/' || base.size() > 1024) return 2;
  const bool b = arm == "b";
  std::string read_name;
  if (scenario == "valid") read_name = b ? "adapter-b.ptd" : "adapter-a.ptd";
  else if (scenario == "wrong-valid") read_name = b ? "adapter-a.ptd" : "adapter-b.ptd";
  else if (scenario == "corrupt") read_name = "corrupt.ptd";
  else if (scenario == "missing") read_name = "missing.ptd";
  else return 2;
  const int code = smoke(base, read_name, b);
  std::puts(code == 0 ? "verified" : code == 3 ? "rejected_before_load" : "fixture_failed");
  return code;
}
