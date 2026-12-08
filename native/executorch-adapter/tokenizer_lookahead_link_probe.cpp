// Standalone synthetic link control. Not packaged or called by the Android app.
#include <pytorch/tokenizers/pcre2_regex.h>

extern "C" int p2p_tokenizer_lookahead_link_probe() {
  tokenizers::Pcre2Regex regex;
  if (regex.compile("a(?=b)") != tokenizers::Error::Ok) return 1;
  const auto matches = regex.find_all("ab ac");
  return matches.size() == 1 && matches[0].start == 0 && matches[0].end == 1 ? 0 : 2;
}
