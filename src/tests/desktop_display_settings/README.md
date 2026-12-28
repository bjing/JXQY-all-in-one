# Desktop display settings regression tests

The unit suite compiles `EngineBase::applyDesktopDisplaySettings` from
`src/Engine/EngineBase.cpp` against simulated SDL calls. CMake extracts the
method at configuration time and reconfigures when the source changes. The
fixture supplies the window state and engine callbacks; it does not copy the
settings implementation. This tests the production control flow without SDL
development packages, game assets, or a desktop session.

Build and run the suite independently:

```sh
cmake -S src/tests/desktop_display_settings -B /tmp/jxqy-display-tests
cmake --build /tmp/jxqy-display-tests
ctest --test-dir /tmp/jxqy-display-tests --output-on-failure
```

It is also registered as `jxqy-desktop-display-settings-unit-tests` in regular
desktop builds with `BUILD_TESTING=ON`. Checks use explicit failures, so they
remain active in Release builds.

The suite covers Wayland windowed, borderless and exclusive fullscreen modes;
centering on other backends and an unknown driver; size and fullscreen failure
rollback; failures of either X11 centering call; maximized window restoration;
and null windows.

The simulated SDL calls cannot validate compositor behavior. For that, a full
Linux build can enable `JXQY_ENABLE_LINUX_DESKTOP_WINDOW_TESTS=ON` alongside
`BUILD_TESTING=ON`. Build `jxqy-npc-targeting-tests`, then run:

```sh
ctest --test-dir build -R 'jxqy-desktop-display-settings-(wayland|x11)-tests' --output-on-failure
```

These opt-in tests require accessible Wayland and X11 sessions. Each test
requires its named backend and checks SDL's selected driver, then exercises
native resizing, maximized window restoration and borderless fullscreen
transitions. Run only the applicable test if a session supports one backend.
