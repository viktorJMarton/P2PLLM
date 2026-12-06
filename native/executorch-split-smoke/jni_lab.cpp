#include "fixture_probe.h"

#include <jni.h>
#include <mutex>

namespace {

class JniString {
 public:
  JniString(JNIEnv* env, jstring value)
      : env_(env), value_(value), chars_(env->GetStringUTFChars(value, nullptr)) {}
  ~JniString() {
    if (chars_) env_->ReleaseStringUTFChars(value_, chars_);
  }
  JniString(const JniString&) = delete;
  JniString& operator=(const JniString&) = delete;
  const char* get() const { return chars_; }

 private:
  JNIEnv* env_;
  jstring value_;
  const char* chars_;
};

}  // namespace

extern "C" JNIEXPORT jint JNICALL Java_org_p2pai_splitlab_NativeFixture_run(
    JNIEnv* env, jclass, jstring root, jint arm, jint scenario) {
  if (!root || arm < 0 || arm > 1 || scenario < 0 || scenario > 3 ||
      env->GetStringUTFLength(root) > 1024) return 2;
  const JniString path(env, root);
  if (!path.get()) return 4;  // JVM exception remains pending if allocation failed.
  static std::mutex probe_lock;
  const std::lock_guard<std::mutex> guard(probe_lock);
  return p2p_split_fixture_probe(path.get(), arm == 1, scenario);
}
