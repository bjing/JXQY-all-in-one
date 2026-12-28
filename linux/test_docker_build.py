#!/usr/bin/env python3
"""Exercise container launcher behavior without Docker or source downloads."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class DockerBuildTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="jxqy docker test ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.linux = self.root / "linux"
        self.linux.mkdir()
        source = Path(__file__).resolve().parent
        for name in ("docker-build.sh", "build.sh", "container-entrypoint.sh"):
            shutil.copy2(source / name, self.linux / name)
        shutil.copytree(source / "unit-tests", self.linux / "unit-tests")
        self.bin = self.root / "tools"
        self.bin.mkdir()
        self.log = self.root / "commands.jsonl"
        self.env = dict(os.environ, PATH=f"{self.bin}:{os.environ['PATH']}",
                        JXQY_COMMAND_LOG=str(self.log), SUDO_UID="1234", SUDO_GID="5678")
        for key in ("JXQY_DOCKER_IMAGE", "JXQY_BUILD_JOBS", "JXQY_BUILD_ROOT",
                    "JXQY_LINUX_DEPENDENCY_ROOT", "JXQY_ASSETS_DIR", "JXQY_ASSETS_SOURCE"):
            self.env.pop(key, None)
        for name in ("docker", "cmake", "ctest", "sudo", "git"):
            tool = self.bin / name
            tool.write_text("""#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
name = Path(sys.argv[0]).name
with open(os.environ['JXQY_COMMAND_LOG'], 'a') as log:
    log.write(json.dumps({'tool': name, 'args': sys.argv[1:], 'cwd': os.getcwd()}) + '\\n')
if name == 'cmake' and '-B' in sys.argv:
    if os.environ.get('JXQY_TEST_REQUIRE_CMAKE_SOURCE'):
        source = Path(sys.argv[sys.argv.index('-S') + 1])
        if not (source / 'CMakeLists.txt').is_file():
            print(f'CMake source directory is missing: {source}', file=sys.stderr)
            sys.exit(2)
    Path(sys.argv[sys.argv.index('-B') + 1]).mkdir(parents=True, exist_ok=True)
if name == 'docker' and sys.argv[1] == 'build':
    sys.exit(int(os.environ.get('JXQY_TEST_BUILD_EXIT', '0')))
if name == 'docker' and sys.argv[1] == 'run':
    sys.exit(int(os.environ.get('JXQY_TEST_RUN_EXIT', '0')))
""")
            tool.chmod(0o755)

    def commands(self):
        if not self.log.exists():
            return []
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def run_script(self, script, *arguments):
        return subprocess.run(["bash", str(self.linux / script), *arguments],
                              cwd=self.root, env=self.env, capture_output=True,
                              text=True, timeout=10)

    def test_modes_mount_checkout_and_preserve_host_ownership(self):
        for mode in (None, "--tests", "--unit-tests", "--shell"):
            with self.subTest(mode=mode):
                self.log.unlink(missing_ok=True)
                result = self.run_script("docker-build.sh", *([mode] if mode else []))
                self.assertEqual(result.returncode, 0, result.stderr)
                build, run = self.commands()
                self.assertEqual(build["args"][0], "build")
                self.assertEqual(build["args"][-1], str(self.linux))
                args = run["args"]
                self.assertEqual(args[0], "run")
                self.assertIn("--rm", args)
                self.assertIn("JXQY_BUILD_JOBS=4", args)
                self.assertIn(f"JXQY_ASSETS_SOURCE={self.root}/assets", args)
                self.assertEqual(args[args.index("--user") + 1], "1234:5678")
                self.assertEqual(args[args.index("--volume") + 1], f"{self.root}:/workspace:z")
                self.assertEqual(args[args.index("--workdir") + 1], "/workspace")
                self.assertEqual(args[-1], mode or "jxqy-linux-builder:ubuntu22.04")
                self.assertEqual("-i" in args, mode == "--shell")

    def test_build_failure_prevents_container_run(self):
        self.env["JXQY_TEST_BUILD_EXIT"] = "17"
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 17)
        self.assertEqual(len(self.commands()), 1)

    def test_container_failure_is_not_hidden(self):
        self.env["JXQY_TEST_RUN_EXIT"] = "9"
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 9)
        self.assertEqual(len(self.commands()), 2)

    def test_direct_invocation_uses_current_user(self):
        self.env.pop("SUDO_UID")
        self.env.pop("SUDO_GID")
        result = self.run_script("docker-build.sh", "--unit-tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.commands()[1]["args"]
        self.assertEqual(args[args.index("--user") + 1], f"{os.getuid()}:{os.getgid()}")

    def test_missing_docker_has_actionable_error(self):
        (self.bin / "docker").unlink()
        for name in ("bash", "dirname"):
            (self.bin / name).symlink_to(shutil.which(name))
        self.env["PATH"] = str(self.bin)
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Docker is required", result.stderr)
        self.assertEqual(self.commands(), [])

    def test_help_and_invalid_arguments_do_not_contact_docker(self):
        for arguments, expected in ((["--help"], 0), (["--invalid"], 2),
                                    (["--tests", "unexpected"], 2)):
            with self.subTest(arguments=arguments):
                result = self.run_script("docker-build.sh", *arguments)
                self.assertEqual(result.returncode, expected)
                self.assertEqual(self.commands(), [])

    def test_image_and_job_overrides_are_forwarded(self):
        self.env.update(JXQY_DOCKER_IMAGE="local-jxqy:test", JXQY_BUILD_JOBS="2")
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        build, run = self.commands()
        self.assertIn("local-jxqy:test", build["args"])
        self.assertIn("local-jxqy:test", run["args"])
        self.assertIn("JXQY_BUILD_JOBS=2", run["args"])

    def test_invalid_job_count_does_not_start_image_build(self):
        self.env["JXQY_BUILD_JOBS"] = "0"
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.commands(), [])

    def test_external_assets_are_mounted_read_only(self):
        assets = self.root / "installed game assets"
        assets.mkdir()
        (assets / "resources.ini").write_text("[ResourceCollection]\n")
        self.env["JXQY_ASSETS_DIR"] = str(assets)
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.commands()[1]["args"]
        self.assertIn(f"{assets}:/workspace/assets:ro,z", args)
        self.assertIn(f"JXQY_ASSETS_SOURCE={assets}", args)
        self.assertIn(f"{self.root}:/workspace:z", args)

    def test_invalid_assets_path_does_not_start_image_build(self):
        for path in (self.root / "missing assets", self.root):
            with self.subTest(path=path):
                self.env["JXQY_ASSETS_DIR"] = str(path)
                result = self.run_script("docker-build.sh", "--tests")
                self.assertEqual(result.returncode, 2)
                self.assertIn("JXQY_ASSETS_DIR", result.stderr)
                self.assertEqual(self.commands(), [])

    def test_saved_asset_path_is_used_without_environment_variables(self):
        assets = self.root / "installed game $(touch unexpected) assets"
        assets.mkdir()
        (assets / "resources.ini").write_text("fixture")
        (self.linux / "docker-assets.local").write_text(str(assets) + "\r\n")
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.commands()[1]["args"]
        self.assertIn(f"{assets}:/workspace/assets:ro,z", args)
        self.assertFalse((self.root / "unexpected").exists())

    def test_environment_overrides_saved_asset_path(self):
        (self.linux / "docker-assets.local").write_text("/missing/saved/assets\n")
        assets = self.root / "override assets"
        assets.mkdir()
        (assets / "resources.ini").write_text("fixture")
        self.env["JXQY_ASSETS_DIR"] = str(assets)
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"{assets}:/workspace/assets:ro,z", self.commands()[1]["args"])

    def test_empty_environment_value_disables_saved_asset_mount(self):
        (self.linux / "docker-assets.local").write_text("/missing/saved/assets\n")
        self.env["JXQY_ASSETS_DIR"] = ""
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        args = self.commands()[1]["args"]
        self.assertIn(f"JXQY_ASSETS_SOURCE={self.root}/assets", args)
        self.assertFalse(any(":/workspace/assets:" in arg for arg in args))

    def test_invalid_saved_path_does_not_start_image_build(self):
        (self.linux / "docker-assets.local").write_text("/missing/saved/assets\n")
        result = self.run_script("docker-build.sh", "--tests")
        self.assertEqual(result.returncode, 2)
        self.assertIn("linux/docker-assets.local", result.stderr)
        self.assertEqual(self.commands(), [])

    def test_container_build_paths_reach_cmake_and_ctest(self):
        (self.linux / "build-dependencies.sh").write_text("#!/bin/bash\nexit 0\n")
        self.env.update(JXQY_BUILD_ROOT=str(self.root / "container build"),
                        JXQY_LINUX_DEPENDENCY_ROOT=str(self.root / "container dependencies"),
                        JXQY_BUILD_JOBS="2")
        result = self.run_script("build.sh", "--tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        configure, build, test = self.commands()
        directory = str(self.root / "container build/linux-tests")
        args = configure["args"]
        self.assertEqual(args[args.index("-B") + 1], directory)
        self.assertIn(f"-DJXQY_LINUX_DEPENDENCY_ROOT={self.env['JXQY_LINUX_DEPENDENCY_ROOT']}", args)
        self.assertEqual(build["args"], ["--build", directory, "--parallel", "2"])
        self.assertEqual(test["tool"], "ctest")
        self.assertEqual(test["cwd"], directory)

    def test_unit_mode_works_without_the_wayland_branch(self):
        self.env.update(JXQY_BUILD_ROOT=str(self.root / "container build"),
                        JXQY_TEST_REQUIRE_CMAKE_SOURCE="1")
        self.assertFalse((self.root / "src/tests/desktop_display_settings").exists())
        result = self.run_script("container-entrypoint.sh", "--unit-tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        configure, build, test = self.commands()
        self.assertEqual(configure["args"][configure["args"].index("-S") + 1], "linux/unit-tests")
        directory = str(self.root / "container build/unit-tests")
        self.assertEqual(build["args"], ["--build", directory, "--parallel", "4"])
        self.assertEqual(test["args"], ["--test-dir", directory, "--output-on-failure", "-V"])

    def test_full_suite_stops_before_building_when_resources_are_missing(self):
        self.env.update(JXQY_BUILD_ROOT=str(self.root / "container build"),
                        JXQY_ASSETS_SOURCE="source checkout assets")
        result = self.run_script("container-entrypoint.sh", "--tests")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("source checkout assets", result.stdout)
        self.assertIn("/workspace/assets/jxqy2/game_profile.ini", result.stderr)
        self.assertIn("linux/docker-assets.local", result.stderr)
        self.assertEqual(self.commands(), [])

    def test_full_suite_runs_when_basic_resources_are_readable(self):
        self.env.update(JXQY_BUILD_ROOT=str(self.root / "container build"),
                        JXQY_BUILD_JOBS="2")
        for name in ("resources.ini", "common/fixture.ini", "jxqy2/game_profile.ini",
                     "jxqy2/mpc/ui/common/mouse.mpc", "jxqy2/ini/ui/state/state.menu.ini",
                     "xjxqy/game_profile.ini", "yycs/game_profile.ini"):
            path = self.root / "assets" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("fixture")
        (self.linux / "build-dependencies.sh").write_text("#!/bin/bash\nexit 0\n")
        result = self.run_script("container-entrypoint.sh", "--tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([command["tool"] for command in self.commands()],
                         ["git", "cmake", "cmake", "ctest"])


if __name__ == "__main__":
    unittest.main()
