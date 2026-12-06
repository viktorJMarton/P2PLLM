#include "fixture_probe.h"

#include <cstdio>
#include <string>

int main(int argc, char** argv) {
  if (argc != 4) return 2;
  const std::string arm = argv[1], scenario = argv[2];
  if (arm != "a" && arm != "b") return 2;
  const int probe = scenario == "valid" ? 0 : scenario == "wrong-valid" ? 1 :
      scenario == "corrupt" ? 2 : scenario == "missing" ? 3 : -1;
  const int code = p2p_split_fixture_probe(argv[3], arm == "b", probe);
  if (code != 2) {
    std::puts(code == 0 ? "verified" : code == 3 ? "rejected_before_load" : "fixture_failed");
  }
  return code;
}
