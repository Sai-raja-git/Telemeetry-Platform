cmake_minimum_required(VERSION 3.14)
project(telemetry_device LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(CURL REQUIRED)

add_library(telemetry_client telemetry_client.cpp)
target_link_libraries(telemetry_client PUBLIC CURL::libcurl)
target_include_directories(telemetry_client PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

add_executable(telemetry_device main.cpp)
target_link_libraries(telemetry_device PRIVATE telemetry_client)

add_executable(telemetry_client_tests test_telemetry_client.cpp)
target_link_libraries(telemetry_client_tests PRIVATE telemetry_client)

enable_testing()
add_test(NAME telemetry_client_tests COMMAND telemetry_client_tests)
