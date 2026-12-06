package org.p2pai.splitlab;

/** Opt-in synthetic diagnostic; not packaged in the Android application. */
public final class NativeFixture {
    static {
        System.loadLibrary("p2p_split_jni_lab");
    }

    private NativeFixture() {}

    /** arm: 0=A, 1=B. scenario: 0=valid, 1=wrong valid, 2=corrupt, 3=missing. */
    public static native int run(String appPrivateRoot, int arm, int scenario);
}
