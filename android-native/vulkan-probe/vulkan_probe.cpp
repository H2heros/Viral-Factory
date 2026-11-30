#include <jni.h>
#include <vulkan/vulkan.h>

#include <cstdint>
#include <sstream>
#include <string>
#include <vector>

static std::string json_escape(const char* value) {
    std::string out;
    if (value == nullptr) return out;
    for (const unsigned char c : std::string(value)) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (c >= 0x20) out += static_cast<char>(c);
        }
    }
    return out;
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_viralfactory_studio_VulkanProbe_nativeProbe(JNIEnv* env, jclass) {
    std::ostringstream json;
    VkApplicationInfo app{};
    app.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO;
    app.pApplicationName = "Viral Factory";
    app.applicationVersion = 1;
    app.pEngineName = "Viral Factory Vulkan Probe";
    app.engineVersion = 1;
    app.apiVersion = VK_API_VERSION_1_0;

    VkInstanceCreateInfo create{};
    create.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO;
    create.pApplicationInfo = &app;

    VkInstance instance = VK_NULL_HANDLE;
    const VkResult createResult = vkCreateInstance(&create, nullptr, &instance);
    if (createResult != VK_SUCCESS) {
        json << "{\"available\":false,\"stage\":\"vkCreateInstance\",\"vkResult\":"
             << static_cast<int>(createResult) << ",\"devices\":[]}";
        const std::string out = json.str();
        return env->NewStringUTF(out.c_str());
    }

    uint32_t count = 0;
    VkResult result = vkEnumeratePhysicalDevices(instance, &count, nullptr);
    if (result != VK_SUCCESS || count == 0) {
        vkDestroyInstance(instance, nullptr);
        json << "{\"available\":false,\"stage\":\"vkEnumeratePhysicalDevices\",\"vkResult\":"
             << static_cast<int>(result) << ",\"devices\":[]}";
        const std::string out = json.str();
        return env->NewStringUTF(out.c_str());
    }

    std::vector<VkPhysicalDevice> devices(count);
    result = vkEnumeratePhysicalDevices(instance, &count, devices.data());
    json << "{\"available\":" << (result == VK_SUCCESS ? "true" : "false")
         << ",\"deviceCount\":" << count << ",\"devices\":[";
    bool first = true;

    for (const VkPhysicalDevice device : devices) {
        if (!first) json << ",";
        first = false;

        VkPhysicalDeviceProperties props{};
        vkGetPhysicalDeviceProperties(device, &props);

        VkPhysicalDeviceMemoryProperties memory{};
        vkGetPhysicalDeviceMemoryProperties(device, &memory);

        VkPhysicalDeviceFeatures features{};
        vkGetPhysicalDeviceFeatures(device, &features);

        uint64_t deviceLocalBytes = 0;
        uint64_t allHeapBytes = 0;
        for (uint32_t i = 0; i < memory.memoryHeapCount; ++i) {
            const uint64_t bytes = memory.memoryHeaps[i].size;
            allHeapBytes += bytes;
            if ((memory.memoryHeaps[i].flags & VK_MEMORY_HEAP_DEVICE_LOCAL_BIT) != 0) {
                deviceLocalBytes += bytes;
            }
        }

        uint32_t queueCount = 0;
        vkGetPhysicalDeviceQueueFamilyProperties(device, &queueCount, nullptr);
        std::vector<VkQueueFamilyProperties> queues(queueCount);
        if (queueCount > 0) vkGetPhysicalDeviceQueueFamilyProperties(device, &queueCount, queues.data());
        bool computeQueue = false;
        bool graphicsQueue = false;
        for (const auto& queue : queues) {
            if (queue.queueCount == 0) continue;
            computeQueue = computeQueue || (queue.queueFlags & VK_QUEUE_COMPUTE_BIT) != 0;
            graphicsQueue = graphicsQueue || (queue.queueFlags & VK_QUEUE_GRAPHICS_BIT) != 0;
        }

        json << "{\"name\":\"" << json_escape(props.deviceName)
             << "\",\"vendorId\":" << props.vendorID
             << ",\"deviceId\":" << props.deviceID
             << ",\"deviceType\":" << static_cast<int>(props.deviceType)
             << ",\"apiVersion\":" << props.apiVersion
             << ",\"driverVersion\":" << props.driverVersion
             << ",\"deviceLocalHeapBytes\":" << deviceLocalBytes
             << ",\"allHeapBytes\":" << allHeapBytes
             << ",\"computeQueue\":" << (computeQueue ? "true" : "false")
             << ",\"graphicsQueue\":" << (graphicsQueue ? "true" : "false")
             << ",\"shaderFloat16\":" << (features.shaderFloat16 ? "true" : "false")
             << "}";
    }

    json << "]}";
    vkDestroyInstance(instance, nullptr);
    const std::string out = json.str();
    return env->NewStringUTF(out.c_str());
}
