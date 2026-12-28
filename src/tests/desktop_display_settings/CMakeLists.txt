cmake_minimum_required(VERSION 3.15)

# This suite can also be built on its own without SDL, game assets or CURL:
# cmake -S src/tests/desktop_display_settings -B /tmp/jxqy-display-tests
# cmake --build /tmp/jxqy-display-tests
# ctest --test-dir /tmp/jxqy-display-tests --output-on-failure
if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
    project(jxqy-desktop-display-settings-tests LANGUAGES CXX)
    enable_testing()
endif()

get_filename_component(JXQY_SOURCE_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../.." ABSOLUTE)
set(engine_source "${JXQY_SOURCE_ROOT}/src/Engine/EngineBase.cpp")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${engine_source}")
file(READ "${engine_source}" engine_text)

# Compile the production method against the SDL probes in the test fixture.
# Keep the method itself in EngineBase.cpp, with no copied implementation here.
string(FIND "${engine_text}" "bool EngineBase::applyDesktopDisplaySettings(" method_start)
string(FIND "${engine_text}" "\nvoid EngineBase::getScreenInfo" method_end)
if(method_start LESS 0 OR method_end LESS method_start)
    message(FATAL_ERROR "Cannot locate applyDesktopDisplaySettings in ${engine_source}")
endif()
math(EXPR method_length "${method_end} - ${method_start}")
string(SUBSTRING "${engine_text}" ${method_start} ${method_length} settings_method)
file(GENERATE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/DesktopDisplaySettingsUnderTest.inc"
    CONTENT "${settings_method}")

add_executable(jxqy-desktop-display-settings-unit-tests test_desktop_display_settings.cpp)
target_compile_features(jxqy-desktop-display-settings-unit-tests PRIVATE cxx_std_17)
target_include_directories(jxqy-desktop-display-settings-unit-tests PRIVATE
    "${JXQY_SOURCE_ROOT}/src" "${CMAKE_CURRENT_BINARY_DIR}")
add_test(NAME jxqy-desktop-display-settings-unit-tests
    COMMAND jxqy-desktop-display-settings-unit-tests)
set_tests_properties(jxqy-desktop-display-settings-unit-tests PROPERTIES
    LABELS "unit" TIMEOUT 30)
