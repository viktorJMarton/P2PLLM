package org.p2pai.splitlab;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Context;
import android.content.res.AssetManager;
import android.os.Bundle;
import java.io.IOException;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;

/** Isolated synthetic test APK, not part of the production Android application. */
public final class FixtureInstrumentation extends Instrumentation {
    private static final String[] ASSETS = {
        "toy.pte", "adapter-a.ptd", "adapter-b.ptd", "corrupt.ptd"
    };
    private static final int[] SIZES = {1416, 264, 264, 264};
    // Each row is arm, scenario, expected return status.
    private static final int[][] CASES = {
        {0, 0, 0}, {1, 0, 0}, {0, 0, 0},
        {0, 1, 3}, {0, 2, 3}, {0, 3, 3}, {1, 1, 3}, {1, 3, 3}
    };

    @Override public void onCreate(Bundle ignored) {
        super.onCreate(ignored);
        start();
    }

    private static void stage(AssetManager assets, Path root) throws IOException {
        for (int i = 0; i < ASSETS.length; i++) {
            byte[] expectedSize = new byte[SIZES[i]];
            try (InputStream source = assets.open(ASSETS[i])) {
                int filled = 0;
                while (filled < expectedSize.length) {
                    int count = source.read(expectedSize, filled, expectedSize.length - filled);
                    if (count < 1) throw new IOException("truncated_fixture");
                    filled += count;
                }
                if (source.read() != -1) throw new IOException("oversize_fixture");
            }
            Files.write(root.resolve(ASSETS[i]), expectedSize);
        }
    }

    private static void clean(Path root) throws IOException {
        for (String asset : ASSETS) Files.deleteIfExists(root.resolve(asset));
        // Unexpected files fail cleanup rather than expanding the deletion scope.
        Files.delete(root);
    }

    // One named instrumentation case contains all eight native assertions.
    // These are Android instrumentation status codes, not Activity result codes.
    private void sendCaseStatus(int code, String problem) {
        Bundle test = new Bundle();
        test.putString("id", "FixtureInstrumentation");
        test.putInt("numtests", 1);
        test.putInt("current", 1);
        test.putString("class", FixtureInstrumentation.class.getName());
        test.putString("test", "syntheticSplitFixture");
        if (problem != null) test.putString("stack", problem);
        sendStatus(code, test);
    }

    @Override public void onStart() {
        sendCaseStatus(1, null);
        Bundle report = new Bundle();
        int passed = 0;
        String status = "not_run";
        try {
            Context target = getTargetContext();
            Path root = Files.createTempDirectory(target.getCacheDir().toPath(), "synthetic-ptd-");
            try {
                stage(target.getAssets(), root);
                for (int[] row : CASES) {
                    int actual = NativeFixture.run(root.toString(), row[0], row[1]);
                    if (actual != row[2]) {
                        report.putInt("unexpected_exit", actual);
                        break;
                    }
                    passed++;
                }
                status = passed == CASES.length ? "verified" : "fixture_mismatch";
            } finally {
                clean(root);
            }
        } catch (IOException | RuntimeException | LinkageError failure) {
            status = "lab_error";
            report.putString("failure_type", failure.getClass().getSimpleName());
        }
        report.putString("status", status);
        report.putInt("passed_cases", passed);
        boolean verified = "verified".equals(status);
        // Emit success only after removal of all owned cache entries succeeded.
        sendCaseStatus(verified ? 0 : ("fixture_mismatch".equals(status) ? -2 : -1),
                verified ? null : status);
        finish(verified ? Activity.RESULT_OK : Activity.RESULT_CANCELED, report);
    }
}
