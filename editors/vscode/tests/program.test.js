"use strict";

// Finding the `beaconmc` program. Run by `npm test`.

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { test } = require("node:test");

const { findProgram, pathFolders, probe } = require("../lib/program");

/** A stand-in for the disk: only these files are programs. */
const only =
  (...files) =>
  (file) =>
    files.includes(file);

test("the program on the PATH is found, in the first folder that has it", () => {
  const env = { PATH: "/usr/bin:/home/me/.local/bin:/opt/tools" };
  const programs = only("/home/me/.local/bin/beaconmc", "/opt/tools/beaconmc");
  assert.equal(findProgram("", env, "linux", programs), "/home/me/.local/bin/beaconmc");
});

test("on Windows the program is beaconmc.exe and the PATH can be written Path", () => {
  const env = { Path: "C:\\Windows;C:\\Python312\\Scripts" };
  const programs = only("C:\\Python312\\Scripts\\beaconmc.exe");
  assert.equal(
    findProgram("", env, "win32", programs),
    "C:\\Python312\\Scripts\\beaconmc.exe",
  );
});

test("a PATH entry in quotes or with spaces around it still counts", () => {
  const env = { PATH: ' "C:\\My Tools" ;;C:\\Other' };
  assert.deepEqual(pathFolders(env, "win32"), ["C:\\My Tools", "C:\\Other"]);
  const programs = only("C:\\My Tools\\beaconmc.exe");
  assert.equal(findProgram("", env, "win32", programs), "C:\\My Tools\\beaconmc.exe");
});

test("a program in the folder the editor is in is not run", () => {
  // `.` and an empty entry both mean the current folder to a shell.
  const everything = () => true;
  assert.equal(findProgram("", { PATH: ".:bin::" }, "linux", everything), undefined);
  assert.equal(findProgram("", { PATH: ".;tools;" }, "win32", everything), undefined);
});

test("no PATH, or none with the program, gives nothing", () => {
  assert.equal(findProgram("", {}, "linux", only()), undefined);
  assert.equal(findProgram("", { PATH: "/usr/bin" }, "linux", only()), undefined);
  // On Linux `Path` is another variable.
  const programs = only("/usr/bin/beaconmc");
  assert.equal(findProgram("", { Path: "/usr/bin" }, "linux", programs), undefined);
});

test("a full path from the settings is used as it is", () => {
  const programs = only("/home/me/pack/.venv/bin/beaconmc");
  const env = { PATH: "/usr/bin" };
  assert.equal(
    findProgram("/home/me/pack/.venv/bin/beaconmc", env, "linux", programs),
    "/home/me/pack/.venv/bin/beaconmc",
  );
  assert.equal(findProgram("/nowhere/beaconmc", env, "linux", programs), undefined);
});

test("on Windows a full path may leave .exe out", () => {
  const programs = only("C:\\pack\\.venv\\Scripts\\beaconmc.exe");
  for (const wanted of [
    "C:\\pack\\.venv\\Scripts\\beaconmc",
    "C:\\pack\\.venv\\Scripts\\beaconmc.exe",
  ]) {
    assert.equal(findProgram(wanted, {}, "win32", programs), "C:\\pack\\.venv\\Scripts\\beaconmc.exe");
  }
});

test("a path from the settings that is not a full path is not used", () => {
  const everything = () => true;
  assert.equal(findProgram(".venv/bin/beaconmc", {}, "linux", everything), undefined);
  assert.equal(findProgram("beaconmc", { PATH: "/usr/bin" }, "linux", everything), undefined);
  assert.equal(findProgram(".venv\\Scripts\\beaconmc.exe", {}, "win32", everything), undefined);
});

test("only a file counts as a program, and elsewhere than Windows one that may be run", () => {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), "beacon-program-"));
  try {
    const name = process.platform === "win32" ? "beaconmc.exe" : "beaconmc";
    const env = { PATH: folder };
    assert.equal(findProgram("", env, process.platform), undefined);

    fs.mkdirSync(path.join(folder, name));
    assert.equal(findProgram("", env, process.platform), undefined);
    fs.rmdirSync(path.join(folder, name));

    fs.writeFileSync(path.join(folder, name), "", { mode: 0o644 });
    if (process.platform !== "win32") {
      assert.equal(findProgram("", env, process.platform), undefined);
      fs.chmodSync(path.join(folder, name), 0o755);
    }
    assert.equal(findProgram("", env, process.platform), path.join(folder, name));
  } finally {
    fs.rmSync(folder, { recursive: true, force: true });
  }
});

/** A stand-in for `child_process.execFile` that ends the way it is told to. */
const ending = (error, seen = []) =>
  function execFile(program, args, options, done) {
    seen.push({ program, args, options });
    done(error);
  };

test("a program is asked for the help of its language server", async () => {
  const seen = [];
  assert.equal(await probe("/usr/bin/beaconmc", ending(null, seen)), "ok");
  assert.equal(seen.length, 1);
  assert.equal(seen[0].program, "/usr/bin/beaconmc");
  assert.deepEqual(seen[0].args, ["lsp", "--help"]);
  assert.equal(seen[0].options.windowsHide, true);
  assert.ok(seen[0].options.timeout > 0);
});

test("a usage error means a version from before the language server", async () => {
  const error = Object.assign(new Error("Command failed"), { code: 2 });
  assert.equal(await probe("beaconmc", ending(error)), "too old");
});

test("a program that hangs or cannot be run gives the reason", async () => {
  const hung = Object.assign(new Error("Command failed"), { killed: true, code: null });
  assert.equal(await probe("beaconmc", ending(hung)), "it did not answer");
  const denied = Object.assign(new Error("spawn EACCES\n"), { code: "EACCES" });
  assert.equal(await probe("beaconmc", ending(denied)), "spawn EACCES");
});

test("a program that is not there is run for real, and gives the reason", async () => {
  // That `beaconmc lsp --help` ends with 0, and an unknown command with 2,
  // is tested with the real program: `tests/test_cli.py` in the main project.
  const missing = path.join(os.tmpdir(), "beacon-no-such-program");
  assert.match(await probe(missing), /ENOENT/);
});
