"""Select the existing host build route without changing Termux policy."""

import os
from pathlib import Path
import platform
import subprocess
import sys
from datetime import datetime, timezone

from prepare_android_inference import NDK_RELATIVE
from linux_android_sdk import CheckError, preflight


def main():
    root = Path(__file__).resolve().parents[1]
    env = None
    if sys.platform == "linux" and platform.machine().lower() == "x86_64":
        try:
            sdk = str(preflight(root))
        except (CheckError, OSError, UnicodeError) as error:
            print(str(error) if type(error) is CheckError else "Could not read the pinned Linux Android SDK",
                  file=sys.stderr)
            return 2
        # Both packaging and Rust use the managed SDK, with the same NDK as JNI.
        ndk = str(root / NDK_RELATIVE)
        env = {**os.environ, "ANDROID_HOME": sdk, "ANDROID_SDK_ROOT": sdk,
               "ANDROID_NDK_HOME": ndk, "ANDROID_NDK_ROOT": ndk}

    # Missing inputs are a build blocker, not an apparently usable empty APK.
    run_id = datetime.now(timezone.utc).strftime("android-inference-%Y%m%dT%H%M%S%fZ")
    prepared = subprocess.run(
        [sys.executable, str(root / "tools/prepare_android_inference.py"),
         "--output", str(root / ".artifacts/checks" / run_id)],
        cwd=root, check=False,
    )
    if prepared.returncode:
        return prepared.returncode
    command = ([sys.executable, str(root / "tools/dev_env.py"), "android-build"]
               if os.name == "nt" else ["bash", str(root / "tools/build-android.sh")])
    return subprocess.run(command, cwd=root, env=env, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
