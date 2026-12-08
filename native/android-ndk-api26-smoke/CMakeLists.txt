cmake_minimum_required(VERSION 3.24)
project(android_ndk_api26_canary LANGUAGES CXX)
if(NOT ANDROID OR NOT ANDROID_ABI STREQUAL "arm64-v8a" OR NOT ANDROID_PLATFORM_LEVEL STREQUAL "26")
    message(FATAL_ERROR "expected Android arm64-v8a/API 26")
endif()
add_library(ndk_api26_canary SHARED canary.cpp)
target_compile_features(ndk_api26_canary PRIVATE cxx_std_17)
target_link_options(ndk_api26_canary PRIVATE -Wl,--no-undefined)
# The NDK adds -g even in Release; normalize test source/build debug paths.
target_compile_options(ndk_api26_canary PRIVATE
    "-ffile-prefix-map=${CMAKE_BINARY_DIR}=/build"
    "-ffile-prefix-map=${CMAKE_SOURCE_DIR}=/src")
