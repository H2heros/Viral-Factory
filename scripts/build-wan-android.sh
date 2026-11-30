#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENGINE="$ROOT/engine/wan/stable-diffusion.cpp"
ANDROID_NDK_HOME="${ANDROID_NDK_HOME:-$ANDROID_HOME/ndk/28.2.13676358}"
SYSROOT="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/sysroot"

if [[ ! -f "$ENGINE/CMakeLists.txt" ]]; then
  echo "Missing stable-diffusion.cpp submodule. Run: git submodule update --init --recursive engine/wan/stable-diffusion.cpp" >&2
  exit 2
fi
if [[ ! -f "$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" ]]; then
  echo "Android NDK not found at $ANDROID_NDK_HOME" >&2
  exit 2
fi

VULKAN_LIB="$(find "$SYSROOT/usr/lib/aarch64-linux-android" -name libvulkan.so -type f | sort -V | head -n 1)"
if [[ -z "$VULKAN_LIB" ]]; then
  echo "Android NDK Vulkan system stub libvulkan.so not found" >&2
  exit 2
fi
GLSLC="$(command -v glslc || true)"
if [[ -z "$GLSLC" ]]; then
  echo "Host glslc is required to compile Vulkan shaders" >&2
  exit 2
fi
SPIRV_HEADERS_DIR="$(find /usr -name SPIRV-HeadersConfig.cmake -type f -printf '%h\n' 2>/dev/null | head -n 1)"
if [[ -z "$SPIRV_HEADERS_DIR" ]]; then
  echo "SPIRV-Headers CMake package not found; install the spirv-headers package" >&2
  exit 2
fi
if [[ ! -f /usr/include/vulkan/vulkan.hpp ]]; then
  echo "Vulkan-Hpp not found at /usr/include/vulkan/vulkan.hpp; install libvulkan-dev" >&2
  exit 2
fi
# Debian/Ubuntu packages may place SPIR-V headers outside the CMake package
# directory. Resolve the real include root instead of assuming one layout.
SPIRV_HEADER="$(find /usr/include /usr/local/include -path '*/spirv/unified1/spirv.hpp' -type f -print -quit 2>/dev/null)"
if [[ -z "$SPIRV_HEADER" ]]; then
  echo "SPIR-V C++ header not found (expected spirv/unified1/spirv.hpp); inspect the spirv-headers package contents" >&2
  dpkg -L spirv-headers 2>/dev/null | grep -E 'spirv.hpp
BUILD="$ROOT/build/wan-android-arm64-vulkan"
cmake -S "$ENGINE" -B "$BUILD" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a \
  -DANDROID_PLATFORM=android-28 \
  -DANDROID_STL=c++_static \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CXX_FLAGS="-I$HOST_VULKAN_HEADERS" \
  -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=BOTH \
  -DVulkan_INCLUDE_DIR="$HOST_VULKAN_HEADERS" \
  -DVulkan_LIBRARY="$VULKAN_LIB" \
  -DVulkan_GLSLC_EXECUTABLE="$GLSLC" \
  -DSPIRV-Headers_DIR="$SPIRV_HEADERS_DIR" \
  -DSD_VULKAN=ON \
  -DSD_WEBP=ON \
  -DSD_WEBM=ON \
  -DGGML_OPENMP=OFF \
  -DGGML_NATIVE=OFF

cmake --build "$BUILD" --target sd-cli --parallel "${BUILD_JOBS:-2}"
BIN="$BUILD/bin/sd-cli"
test -s "$BIN"
file "$BIN"
readelf -h "$BIN" | grep -E 'Class:|Machine:'
mkdir -p "$ROOT/artifacts"
cp "$BIN" "$ROOT/artifacts/sd-cli-android-arm64-vulkan"
sha256sum "$ROOT/artifacts/sd-cli-android-arm64-vulkan"
 || true
  exit 2
fi
SPIRV_INCLUDE_ROOT="${SPIRV_HEADER%/spirv/unified1/spirv.hpp}"

HOST_VULKAN_HEADERS="$ROOT/build/host-vulkan-headers"
mkdir -p "$HOST_VULKAN_HEADERS"
cp -a /usr/include/vulkan "$HOST_VULKAN_HEADERS/"
if [[ -d /usr/include/vk_video ]]; then
  cp -a /usr/include/vk_video "$HOST_VULKAN_HEADERS/"
fi
cp -a "$SPIRV_INCLUDE_ROOT/spirv" "$HOST_VULKAN_HEADERS/"
test -f "$HOST_VULKAN_HEADERS/spirv/unified1/spirv.hpp"

BUILD="$ROOT/build/wan-android-arm64-vulkan"
cmake -S "$ENGINE" -B "$BUILD" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_HOME/build/cmake/android.toolchain.cmake" \
  -DANDROID_ABI=arm64-v8a \
  -DANDROID_PLATFORM=android-28 \
  -DANDROID_STL=c++_static \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CXX_FLAGS="-I$HOST_VULKAN_HEADERS" \
  -DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=BOTH \
  -DVulkan_INCLUDE_DIR="$HOST_VULKAN_HEADERS" \
  -DVulkan_LIBRARY="$VULKAN_LIB" \
  -DVulkan_GLSLC_EXECUTABLE="$GLSLC" \
  -DSPIRV-Headers_DIR="$SPIRV_HEADERS_DIR" \
  -DSD_VULKAN=ON \
  -DSD_WEBP=ON \
  -DSD_WEBM=ON \
  -DGGML_OPENMP=OFF \
  -DGGML_NATIVE=OFF

cmake --build "$BUILD" --target sd-cli --parallel "${BUILD_JOBS:-2}"
BIN="$BUILD/bin/sd-cli"
test -s "$BIN"
file "$BIN"
readelf -h "$BIN" | grep -E 'Class:|Machine:'
mkdir -p "$ROOT/artifacts"
cp "$BIN" "$ROOT/artifacts/sd-cli-android-arm64-vulkan"
sha256sum "$ROOT/artifacts/sd-cli-android-arm64-vulkan"
