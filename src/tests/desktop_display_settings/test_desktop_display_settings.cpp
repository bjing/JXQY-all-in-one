// Unit-test the production settings method with deterministic SDL failures.
// Native compositor behavior is covered separately by --desktop-display-settings.
#include "Engine/LogicalResolutionPolicy.h"
#include "Engine/WindowTypes.h"

#include <cstring>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using SDL_DisplayID = unsigned;
struct SDL_Window {};
struct SDL_DisplayMode {};
constexpr unsigned SDL_WINDOW_MAXIMIZED = 1;

namespace
{
struct VideoProbe
{
    const char* driver = "wayland";
    int positionCalls = 0;
    int sizeCalls = 0;
    int fullscreenCalls = 0;
    int logCalls = 0;
    int failPositionCall = 0;
    int failFullscreenCall = 0;
    bool rejectPosition = false;
    bool failNextSize = false;
    bool fullscreen = false;
    unsigned flags = 0;
    int width = 800;
    int height = 600;
    std::vector<std::string> calls;
} video;

void require(bool condition, const char* message)
{
    if (!condition)
        throw std::runtime_error(message);
}
}

const char* SDL_GetCurrentVideoDriver() { return video.driver; }
int SDL_strcmp(const char* first, const char* second) { return std::strcmp(first, second); }
SDL_DisplayID resolveDesktopDisplayID(int) { return 1; }
int SDL_WINDOWPOS_CENTERED_DISPLAY(SDL_DisplayID) { return 0; }
bool SDL_SetWindowPosition(SDL_Window*, int, int)
{
    ++video.positionCalls;
    return !video.rejectPosition && video.positionCalls != video.failPositionCall;
}
bool SDL_SetWindowFullscreen(SDL_Window*, bool fullscreen)
{
    if (++video.fullscreenCalls == video.failFullscreenCall)
        return false;
    video.fullscreen = fullscreen;
    return true;
}
bool SDL_SyncWindow(SDL_Window*) { return true; }
unsigned SDL_GetWindowFlags(SDL_Window*) { return video.flags; }
bool SDL_RestoreWindow(SDL_Window*)
{
    video.calls.push_back("restore");
    video.flags = 0;
    return true;
}
bool SDL_SetError(const char*) { return false; }
bool SDL_SetWindowFullscreenMode(SDL_Window*, const SDL_DisplayMode*) { return true; }
bool SDL_SetWindowSize(SDL_Window*, int width, int height)
{
    video.calls.push_back("resize");
    ++video.sizeCalls;
    if (video.failNextSize)
    {
        video.failNextSize = false;
        return false;
    }
    video.width = width;
    video.height = height;
    return true;
}
bool SDL_GetClosestFullscreenDisplayMode(SDL_DisplayID, int, int, float, bool, SDL_DisplayMode*)
{
    return true;
}
bool SDL_GetWindowSize(SDL_Window*, int* width, int* height)
{
    *width = video.width;
    *height = video.height;
    return true;
}
const char* SDL_GetError() { return "simulated SDL failure"; }
struct GameLog
{
    static void write(const char*, const char*) { ++video.logCalls; }
};

struct EngineBase
{
    SDL_Window storage;
    SDL_Window* window = &storage;
    FullScreenMode _fullScreenMode = FullScreenMode::window;
    FullScreenSolutionMode _fullScreenSolutionMode = FullScreenSolutionMode::original;
    int requestedLogicalWidth = 800;
    int requestedLogicalHeight = 600;
    DesktopDisplaySettings getDesktopDisplaySettings()
    {
        DesktopDisplaySettings settings;
        settings.width = video.width;
        settings.height = video.height;
        settings.fullScreenMode = _fullScreenMode;
        settings.fullScreenSolutionMode = _fullScreenSolutionMode;
        return settings;
    }
    bool handleWindowSizeChanged(int, int) { return true; }
    void updateState() {}
    bool applyDesktopDisplaySettings(const DesktopDisplaySettings&);
};

#include "DesktopDisplaySettingsUnderTest.inc"

namespace
{
void waylandModes()
{
    for (auto mode : {FullScreenMode::window, FullScreenMode::windowFullScreen,
                     FullScreenMode::fullScreen})
    {
        video = {};
        video.rejectPosition = true; // Matches Wayland's unsupported positioning API.
        EngineBase engine;
        DesktopDisplaySettings settings;
        settings.fullScreenMode = mode;
        require(engine.applyDesktopDisplaySettings(settings), "Wayland settings must succeed");
        require(video.positionCalls == 0, "Wayland must skip both centering calls");
        require(video.logCalls == 0, "successful Wayland settings must not trigger rollback");
        require(engine._fullScreenMode == mode, "requested fullscreen mode must be applied");
        require(video.fullscreen == (mode != FullScreenMode::window), "native fullscreen state");
        require(engine.requestedLogicalWidth == settings.width
            && engine.requestedLogicalHeight == settings.height, "logical dimensions must update");
        require(video.sizeCalls == (mode == FullScreenMode::window ? 1 : 0),
            "windowed settings must still resize the window");
    }
}

void otherBackends()
{
    for (const char* backend : {"x11", "windows", "cocoa", static_cast<const char*>(nullptr)})
    {
        for (auto mode : {FullScreenMode::window, FullScreenMode::windowFullScreen,
                         FullScreenMode::fullScreen})
        {
            video = {};
            video.driver = backend;
            EngineBase engine;
            DesktopDisplaySettings settings;
            settings.fullScreenMode = mode;
            require(engine.applyDesktopDisplaySettings(settings), "other backends must succeed");
            require(video.positionCalls == (mode == FullScreenMode::window ? 2 : 1),
                "other backends must retain centering in each display mode");
        }
    }
}

void sizeFailureRollback()
{
    video = {};
    video.rejectPosition = true;
    video.failNextSize = true;
    EngineBase engine;
    require(!engine.applyDesktopDisplaySettings({}), "Wayland size failure must be reported");
    require(video.sizeCalls == 2 && video.logCalls == 1, "size failure must attempt rollback");
    require(video.positionCalls == 0, "Wayland rollback must also skip centering");
    require(video.width == 800 && video.height == 600
        && engine.requestedLogicalWidth == 800 && engine.requestedLogicalHeight == 600,
        "rollback must restore previous dimensions");
}

void fullscreenFailureRollback()
{
    video = {};
    video.rejectPosition = true;
    video.failFullscreenCall = 2;
    EngineBase engine;
    DesktopDisplaySettings settings;
    settings.fullScreenMode = FullScreenMode::windowFullScreen;
    require(!engine.applyDesktopDisplaySettings(settings), "fullscreen failure must be reported");
    require(video.fullscreenCalls == 3 && video.sizeCalls == 1 && video.logCalls == 1,
        "fullscreen failure must restore previous windowed settings");
    require(!video.fullscreen && engine._fullScreenMode == FullScreenMode::window,
        "fullscreen failure must retain the previous mode");
    require(video.positionCalls == 0, "fullscreen rollback must not position Wayland windows");
}

void positioningFailures()
{
    for (int failedCall : {1, 2})
    {
        video = {};
        video.driver = "x11";
        video.failPositionCall = failedCall;
        EngineBase engine;
        require(!engine.applyDesktopDisplaySettings({}), "either X11 centering failure must be reported");
        require(video.positionCalls == failedCall + 2 && video.logCalls == 1,
            "either centering failure must attempt rollback");
        require(video.width == 800 && video.height == 600, "X11 rollback restores dimensions");
    }
}

void maximizedWindow()
{
    video = {};
    video.rejectPosition = true;
    video.flags = SDL_WINDOW_MAXIMIZED;
    EngineBase engine;
    require(engine.applyDesktopDisplaySettings({}), "maximized Wayland window must resize");
    require(video.flags == 0 && video.calls == std::vector<std::string>{"restore", "resize"},
        "maximized window must restore before resizing");
}

void nullWindow()
{
    video = {};
    EngineBase engine;
    engine.window = nullptr;
    require(!engine.applyDesktopDisplaySettings({}), "null window must be rejected");
    require(video.positionCalls == 0 && video.fullscreenCalls == 0 && video.sizeCalls == 0,
        "null window must not invoke window operations");
}
}

int main()
{
    const struct Test { const char* name; void (*run)(); } tests[] = {
        {"Wayland windowed, borderless and exclusive fullscreen", waylandModes},
        {"centering on other backends and unknown driver", otherBackends},
        {"Wayland size failure rollback", sizeFailureRollback},
        {"Wayland fullscreen failure rollback", fullscreenFailureRollback},
        {"both X11 centering failures", positioningFailures},
        {"maximized Wayland window restoration", maximizedWindow},
        {"null window rejection", nullWindow},
    };
    bool passed = true;
    for (const auto& test : tests)
    {
        try
        {
            test.run();
            std::cout << "PASS: " << test.name << '\n';
        }
        catch (const std::exception& error)
        {
            passed = false;
            std::cerr << "FAIL: " << test.name << ": " << error.what() << '\n';
        }
    }
    return passed ? 0 : 1;
}
