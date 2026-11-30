package com.viralfactory.studio;

public final class VulkanProbe {
    static {
        System.loadLibrary("vf_vulkan_probe");
    }
    private VulkanProbe() {}

    public static native String nativeProbe();
}
