package com.viralfactory.studio;

import android.app.ActivityManager;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.PowerManager;
import android.os.StatFs;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import org.json.JSONObject;

import java.io.File;
import java.util.Locale;

@CapacitorPlugin(name = "ViralFactoryDevice")
public class ViralFactoryDevicePlugin extends Plugin {
    @PluginMethod
    public void probe(PluginCall call) {
        JSObject result = new JSObject();
        Context context = getContext();

        result.put("manufacturer", Build.MANUFACTURER);
        result.put("model", Build.MODEL);
        result.put("device", Build.DEVICE);
        result.put("hardware", Build.HARDWARE);
        result.put("board", Build.BOARD);
        result.put("androidRelease", Build.VERSION.RELEASE);
        result.put("sdkInt", Build.VERSION.SDK_INT);
        result.put("supportedAbis", String.join(",", Build.SUPPORTED_ABIS));

        ActivityManager manager = (ActivityManager) context.getSystemService(Context.ACTIVITY_SERVICE);
        ActivityManager.MemoryInfo memory = new ActivityManager.MemoryInfo();
        manager.getMemoryInfo(memory);
        result.put("totalRamBytes", memory.totalMem);
        result.put("availableRamBytes", memory.availMem);
        result.put("lowMemory", memory.lowMemory);

        File files = context.getFilesDir();
        StatFs stat = new StatFs(files.getAbsolutePath());
        result.put("availableStorageBytes", stat.getAvailableBytes());
        result.put("totalStorageBytes", stat.getTotalBytes());

        PackageManager pm = context.getPackageManager();
        result.put("vulkanFeatureDeclared", pm.hasSystemFeature("android.hardware.vulkan.level"));
        result.put("vulkanVersionFeatureDeclared", pm.hasSystemFeature("android.hardware.vulkan.version"));

        if (Build.VERSION.SDK_INT >= 29) {
            PowerManager power = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
            result.put("thermalStatus", power.getCurrentThermalStatus());
        } else {
            result.put("thermalStatus", -1);
        }

        try {
            String nativeJson = VulkanProbe.nativeProbe();
            JSONObject vulkan = new JSONObject(nativeJson);
            result.put("vulkan", JSObject.fromJSONObject(vulkan));
        } catch (Throwable error) {
            result.put("vulkan", new JSObject());
            result.put("vulkanProbeError", error.getClass().getSimpleName() + ": " + String.valueOf(error.getMessage()));
        }

        result.put("probeVersion", "0.1.0");
        result.put("note", "Capability probe only. It does not yet prove that the Wan model or its Vulkan kernels run correctly on this device.");
        call.resolve(result);
    }
}
