"use strict";

// Finding the `beaconmc` program and asking it whether it has a language server.
// Nothing here needs Visual Studio Code, so `npm test` can run it.

const childProcess = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

const PROGRAM = "beaconmc";

/** How long `beaconmc lsp --help` may take before it is given up on. */
const PROBE_TIMEOUT = 15000;

/**
 * The full path of the program to run, or `undefined` when there is none.
 *
 * `wanted` is the setting `beacon.server.path`. Empty means the `beaconmc`
 * on the PATH. Anything else has to be a full path.
 *
 * The folder the editor happens to be in is never searched, and neither is
 * a PATH entry that is not a full path. Otherwise a program called
 * `beaconmc` that someone put into a project would run when the project is
 * opened.
 */
function findProgram(wanted, env, platform, isProgram = isProgramFile) {
  const paths = platform === "win32" ? path.win32 : path.posix;
  // On Windows the program is `beaconmc.exe`, and it is usual to leave `.exe` out.
  const spellings = (name) =>
    platform === "win32" && paths.extname(name) === "" ? [name + ".exe", name] : [name];

  if (wanted !== "") {
    if (!paths.isAbsolute(wanted)) {
      return undefined;
    }
    return spellings(wanted).find((candidate) => isProgram(candidate, platform));
  }

  for (const folder of pathFolders(env, platform)) {
    if (!paths.isAbsolute(folder)) {
      continue;
    }
    for (const name of spellings(PROGRAM)) {
      const candidate = paths.join(folder, name);
      if (isProgram(candidate, platform)) {
        return candidate;
      }
    }
  }
  return undefined;
}

/** The folders of the PATH, in order. */
function pathFolders(env, platform) {
  // Windows writes the name as `Path` and takes any capitals.
  const key = Object.keys(env).find((name) =>
    platform === "win32" ? name.toUpperCase() === "PATH" : name === "PATH",
  );
  const value = key === undefined ? "" : (env[key] ?? "");
  return value
    .split(platform === "win32" ? ";" : ":")
    .map((folder) => folder.trim().replace(/^"(.*)"$/, "$1"))
    .filter((folder) => folder !== "");
}

function isProgramFile(file, platform) {
  try {
    if (!fs.statSync(file).isFile()) {
      return false;
    }
    if (platform !== "win32") {
      fs.accessSync(file, fs.constants.X_OK);
    }
    return true;
  } catch {
    return false;
  }
}

/**
 * Ask a `beaconmc` whether it has a language server, by running
 * `beaconmc lsp --help`. A version from before the language server ends
 * that with a usage error.
 *
 * The result is `"ok"`, `"too old"`, or the reason it could not be run.
 */
function probe(program, execFile = childProcess.execFile) {
  return new Promise((resolve) => {
    const options = { timeout: PROBE_TIMEOUT, windowsHide: true };
    execFile(program, ["lsp", "--help"], options, (error) => {
      if (!error) {
        resolve("ok");
      } else if (error.code === 2) {
        resolve("too old");
      } else if (error.killed) {
        resolve("it did not answer");
      } else {
        resolve(String(error.message || error).trim());
      }
    });
  });
}

module.exports = { PROGRAM, findProgram, pathFolders, probe };
