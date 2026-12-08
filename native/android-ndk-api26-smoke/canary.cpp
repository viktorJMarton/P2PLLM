#include <string>
#if !defined(__ANDROID__) || !defined(__aarch64__) || __ANDROID_API__ != 26
#error unexpected NDK target
#endif
extern "C" int p2p_ndk_api26_canary(const char *text) {
    return static_cast<int>(std::string(text).size());
}
