"""JVM-only contract tests for the actual lab instrumentation reporting code."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools import check_split_instrumentation_report as report


SOURCE = (Path(__file__).resolve().parents[1] /
          "native/executorch-split-smoke/android-instrumentation/java/org/p2pai/splitlab/"
          "FixtureInstrumentation.java")
JAVA = shutil.which("java")
JAVA_FILES = {
    "android/os/Bundle": """package android.os;
import java.util.HashMap;
public class Bundle extends HashMap<String, Object> {
    public void putString(String k, String v) { put(k, v); }
    public void putInt(String k, int v) { put(k, v); }
}""",
    "android/app/Activity": """package android.app;
public class Activity {
    public static final int RESULT_OK = -1, RESULT_CANCELED = 0;
}""",
    "android/content/res/AssetManager": """package android.content.res;
import java.io.*;
public class AssetManager {
    public InputStream open(String name) throws IOException {
        return new ByteArrayInputStream(new byte[name.endsWith(".pte") ? 1416 : 264]);
    }
}""",
    "android/content/Context": """package android.content;
import android.content.res.AssetManager;
import java.io.File;
public class Context {
    public AssetManager getAssets() { return new AssetManager(); }
    public File getCacheDir() { return new File(System.getProperty("lab.cache")); }
}""",
    "android/app/Instrumentation": """package android.app;
import android.content.Context;
import android.os.Bundle;
public class Instrumentation {
    public void onCreate(Bundle b) {}
    public void onStart() {}
    public void start() { onStart(); }
    public Context getTargetContext() { return new Context(); }
    private void raw(String prefix, Bundle b) {
        for (String key : new java.util.TreeSet<String>(b.keySet())) {
            System.out.printf("INSTRUMENTATION_%s: %s=%s%n", prefix, key, b.get(key));
        }
    }
    public void sendStatus(int n, Bundle b) {
        if (Boolean.getBoolean("lab.raw")) {
            raw("STATUS", b);
            System.out.printf("INSTRUMENTATION_STATUS_CODE: %d%n", n);
            return;
        }
        System.out.printf("CASE:%d:%s:%s:%s:%s:%s:%s%n", n,
            b.get("id"), b.get("class"), b.get("test"), b.get("numtests"),
            b.get("current"), b.get("stack"));
    }
    public void finish(int n, Bundle b) {
        if (Boolean.getBoolean("lab.raw")) {
            raw("RESULT", b);
            System.out.printf("INSTRUMENTATION_CODE: %d%n", n);
            return;
        }
        System.out.printf("END:%d:%s:%s:%s%n", n, b.get("status"),
            b.get("passed_cases"), b.get("failure_type"));
    }
}""",
    "org/p2pai/splitlab/NativeFixture": """package org.p2pai.splitlab;
import java.nio.file.*;
import java.io.IOException;
public class NativeFixture {
    public static int run(String root, int arm, int scenario) {
        String mode = System.getProperty("lab.mode");
        if (mode.equals("native_error")) throw new UnsatisfiedLinkError("sensitive path");
        if (mode.equals("cleanup_error")) {
            try { Files.write(Paths.get(root, "unowned"), new byte[0]); }
            catch (IOException e) { throw new RuntimeException(e); }
        }
        if (mode.equals("mismatch") && scenario == 1) return 7;
        return scenario == 0 ? 0 : 3;
    }
}""",
    "Probe": """public class Probe {
    public static void main(String[] args) {
        new org.p2pai.splitlab.FixtureInstrumentation().onCreate(new android.os.Bundle());
    }
}""",
}


@unittest.skipUnless(JAVA, "Java runtime with compiler module needed for JVM-only instrumentation check")
class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.classes = cls.root / "classes"
        cls.classes.mkdir()
        sources = []
        for name, source in JAVA_FILES.items():
            path = cls.root / (name + ".java")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source, encoding="utf-8")
            sources.append(path)
        subprocess.run(
            [JAVA, "-m", "jdk.compiler/com.sun.tools.javac.Main", "-source", "8", "-target", "8",
             "-d", cls.classes, SOURCE, *sources], check=True, capture_output=True, timeout=30)

    def simulate(self, name, raw=False):
        cache = self.root / (name + ("-raw" if raw else ""))
        cache.mkdir()
        result = subprocess.run(
            [JAVA, f"-Dlab.mode={name}", f"-Dlab.cache={cache}", f"-Dlab.raw={str(raw).lower()}",
             "-cp", self.classes, "Probe"],
            check=True, capture_output=True, text=True, timeout=10)
        return result.stdout.splitlines(), cache

    def assert_case(self, mode, outcome, problem, final):
        lines, cache = self.simulate(mode)
        identity = ("FixtureInstrumentation:org.p2pai.splitlab.FixtureInstrumentation:"
                    "syntheticSplitFixture:1:1")
        self.assertEqual(lines, [f"CASE:1:{identity}:null",
                                 f"CASE:{outcome}:{identity}:{problem}", final])
        return cache

    def test_exact_native_count_and_cleanup_precede_success(self):
        cache = self.assert_case("success", 0, "null", "END:-1:verified:8:null")
        self.assertEqual(list(cache.iterdir()), [])

    def test_mismatch_and_linkage_errors_cannot_report_success(self):
        self.assert_case("mismatch", -2, "fixture_mismatch", "END:0:fixture_mismatch:3:null")
        self.assert_case("native_error", -1, "lab_error", "END:0:lab_error:0:UnsatisfiedLinkError")

    def test_cleanup_error_after_eight_cases_cannot_report_success(self):
        cache = self.assert_case("cleanup_error", -1, "lab_error",
                                 "END:0:lab_error:8:DirectoryNotEmptyException")
        self.assertEqual(len(list(cache.glob("*/unowned"))), 1)

    def test_parser_consumes_wrapper_reports_but_rejects_cleanup_failure(self):
        for name in ("success", "cleanup_error"):
            lines, _ = self.simulate(name, raw=True)
            data = ("\n".join(lines) + "\n").encode("ascii")
            if name == "success":
                self.assertEqual(report.parse(data)["reported_passed_cases"], 8)
            else:
                with self.assertRaises(report.ReportError):
                    report.parse(data)
