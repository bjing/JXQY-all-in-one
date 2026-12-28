# Build and test with Docker

Run these commands from the repository root on Linux x86_64. You need Bash
and a working Docker installation; compilers, CMake, `patchelf`, SDL platform
headers, and the other development packages are installed inside the image.

```sh
# Build the game and run the full automated test suite.
bash linux/docker-build.sh --tests

# Build and run the dependency-free unit tests.
bash linux/docker-build.sh --unit-tests

# Build the Release game and updater.
bash linux/docker-build.sh

# Open a shell with the same build environment and cache locations.
bash linux/docker-build.sh --shell
```

If your Docker installation requires sudo, use
`sudo bash linux/docker-build.sh --tests`. The wrapper uses `SUDO_UID` and
`SUDO_GID` so generated files still belong to the invoking user.

The wrapper builds an Ubuntu 22.04 development image, then runs the existing
Linux build scripts against your checkout. The image build context contains
only the Dockerfile, package installer and entrypoint. Your current source
changes are available through a bind mount at `/workspace`, so you do not need
to commit them or rebuild source layers to test them. The bind mount uses
Docker's shared SELinux label (`:z`) for Fedora hosts.

Ubuntu 22.04 supplies a toolchain compatible with the locked FFmpeg 5.1.2
source. Its inline assembly has an
[upstream compatibility issue with binutils 2.41 and newer](https://ffmpeg.org/pipermail/ffmpeg-devel/2023-July/312177.html),
including Ubuntu 24.04's toolchain.

Full builds initialize the public Git submodules inside the container. They
build the locked SDL and FFmpeg versions using `linux/build-dependencies.sh`.
The first full build downloads and compiles those dependencies; later runs
reuse the downloads and completed dependency set. The standalone unit suite
does not initialize submodules or build the media dependencies. It runs the
existing logical resolution, pointer click, flat component, fish game and dice
game tests, plus the Docker launcher and dependency checker tests. If the
checkout also contains the Wayland display settings suite, that is included.

Container builds use separate directories from host builds:

| Contents | Host directory |
| --- | --- |
| Debug build and CTest logs | `build/docker/linux-tests/` |
| Release build | `build/docker/linux-release/` |
| Standalone unit build | `build/docker/unit-tests/` |
| Container SDL/FFmpeg dependencies | `build/docker/dependencies/linux/x86_64/` |
| Downloaded dependency sources | `build/docker/linux-dependencies/downloads/` |
| Game and runtime libraries | `bin/linux/` |
| Updater | `bin/updater/linux/` |

Builds write the normal game output directories. CMake caches and compiled
dependencies are separate because host and container toolchains can differ.

Compilation and test execution default to four parallel jobs. Override this
with `JXQY_BUILD_JOBS`:

```sh
JXQY_BUILD_JOBS=2 bash linux/docker-build.sh --tests
```

`JXQY_DOCKER_IMAGE` overrides the development image tag. Image layers are
cached by Docker; changing the package installer or Dockerfile rebuilds the
affected layers.

The full suite includes resource-dependent tests that require a complete
compatible game resource collection under `assets/`. The wrapper returns a nonzero status
when image creation, compilation, or testing fails.

To reuse an existing local collection, save its absolute directory path once
in `linux/docker-assets.local`. This ignored file contains one path on one
line, without quotes or a variable assignment. Start with
`linux/docker-assets.example` and replace the example path. The directory must
contain `resources.ini` and resource pack directories such as `common/`,
`jxqy2/`, `xjxqy/`, and `yycs/`.

The wrapper reads the saved path automatically, including when run with sudo:

```sh
sudo bash linux/docker-build.sh --tests
```

To override the saved path for one run, set `JXQY_ASSETS_DIR`:

```sh
JXQY_ASSETS_DIR="/path/to/game/assets" bash linux/docker-build.sh --tests

# When Docker requires sudo, set the variable after sudo:
sudo env JXQY_ASSETS_DIR="/path/to/game/assets" bash linux/docker-build.sh --tests
```

The collection is bind-mounted read-only at `/workspace/assets` using a shared
SELinux label. The source checkout's assets stay unchanged. Tests that require
additional MOD packs will still fail if those packs are absent, and unrelated
source contract failures still need investigation. The unit suite does not
require a game resource collection.

Before a full run, the container prints the selected host asset directory and
checks that basic game profiles and UI resources are readable inside the
container. It stops before building when they are absent. Setting the variable
before `sudo` may lose a one-off override through sudo's environment filtering;
the `sudo env` form above passes it explicitly. The saved file does not depend
on preserving environment variables through sudo.

The standalone unit tests do not open native Wayland or X11 windows. Passing
them does not establish that window settings work with your host compositor.

After a Release build, you can manually check the container-built game on
your host Wayland desktop without installing a compiler:

```sh
SDL_VIDEO_DRIVER=wayland bash './run(put this out of bin).sh'
```

This needs compatible Linux runtime libraries and game resources. Change and
save window settings, then check fullscreen and windowed transitions.

The launcher and cache-path checks can also be run without a container daemon:

```sh
python3 linux/test_docker_build.py
python3 linux/test_dependencies.py
```
