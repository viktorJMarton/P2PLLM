#!/usr/bin/env bash
# Compile and execute the real Kotlin prompt state and local asset preparation on the host.
set -euo pipefail

if [[ $# -ne 2 ]]; then
  printf '%s\n' "Usage: $0 VERIFIED_MAVEN_SNAPSHOT JAVA_HOME" >&2
  exit 2
fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
maven=$(cd -- "$1" && pwd)
java=$(cd -- "$2" && pwd)/bin/java
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

jars=(
  org/jetbrains/kotlin/kotlin-compiler-embeddable/2.0.21/kotlin-compiler-embeddable-2.0.21.jar
  org/jetbrains/kotlin/kotlin-stdlib/2.0.21/kotlin-stdlib-2.0.21.jar
  org/jetbrains/kotlin/kotlin-script-runtime/2.0.21/kotlin-script-runtime-2.0.21.jar
  org/jetbrains/kotlin/kotlin-reflect/1.6.10/kotlin-reflect-1.6.10.jar
  org/jetbrains/kotlin/kotlin-daemon-embeddable/2.0.21/kotlin-daemon-embeddable-2.0.21.jar
  org/jetbrains/intellij/deps/trove4j/1.0.20200330/trove4j-1.0.20200330.jar
  org/jetbrains/kotlinx/kotlinx-coroutines-core-jvm/1.6.4/kotlinx-coroutines-core-jvm-1.6.4.jar
  org/jetbrains/annotations/13.0/annotations-13.0.jar
)
cp_compiler=
for item in "${jars[@]}"; do
  [[ -f "$maven/$item" ]] || { printf '%s\n' "Required pinned compiler jar missing" >&2; exit 2; }
  cp_compiler+=${cp_compiler:+:}$maven/$item
done
stdlib="$maven/${jars[1]}"
"$java" -cp "$cp_compiler" org.jetbrains.kotlin.cli.jvm.K2JVMCompiler \
  -no-stdlib -no-reflect -jvm-target 17 -classpath "$stdlib:$maven/${jars[7]}" \
  -d "$scratch/prompt.jar" \
  "$root/android/app/src/main/java/org/p2pai/app/LocalInferencePrompt.kt" \
  "$root/android/app/src/main/java/org/p2pai/app/LocalModelPreparation.kt" \
  "$root/tests/android-host/LocalInferencePromptHostCheck.kt"
"$java" -cp "$scratch/prompt.jar:$stdlib" org.p2pai.app.LocalInferencePromptHostCheckKt
