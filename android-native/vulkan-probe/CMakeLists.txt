cmake_minimum_required(VERSION 3.22.1)
project(vf_vulkan_probe LANGUAGES CXX)

find_library(VULKAN_LIB vulkan REQUIRED)
find_library(LOG_LIB log REQUIRED)

add_library(vf_vulkan_probe SHARED vulkan_probe.cpp)
target_compile_features(vf_vulkan_probe PRIVATE cxx_std_17)
target_compile_options(vf_vulkan_probe PRIVATE -Wall -Wextra -Werror=return-type)
target_link_libraries(vf_vulkan_probe PRIVATE ${VULKAN_LIB} ${LOG_LIB})
