"use strict";

// Starting and stopping the language server, `beaconmc lsp`.
//
// Everything this needs from outside is handed in: Visual Studio Code's API,
// the client library, and the functions that find and run the program. That
// way `npm test` can run it with stand-ins, without an editor.

const SETTINGS = "beacon.server";

/** What the server is sent: Beacon source files, and a project's `beacon.toml`. */
const DOCUMENTS = [
  { scheme: "file", language: "beacon" },
  { scheme: "untitled", language: "beacon" },
  { scheme: "file", pattern: "**/beacon.toml" },
];

/** The files whose changes on disk the server is told about. */
const WATCHED = ["**/*.bcon", "**/beacon.toml", "**/data/**"];

const OPEN_SETTINGS = "Open Settings";
const TURN_OFF = "Turn Off";

const NOT_SHOWN = "so mistakes are not shown while you type";

/** What to tell someone when the program cannot be started. */
const messages = {
  notInstalled:
    `Beacon: the \`beaconmc\` program was not found, ${NOT_SHOWN}. ` +
    "Install it with `pip install beaconmc`. If it is installed somewhere that is not on " +
    "your PATH, such as a virtual environment, put its full path in the setting " +
    "`beacon.server.path`.",
  notThere: (wanted) =>
    `Beacon: the setting \`beacon.server.path\` is \`${wanted}\`, and there is no program ` +
    `there, ${NOT_SHOWN}. Give the full path of the \`beaconmc\` program, or empty the ` +
    "setting to use the one on your PATH.",
  tooOld: (program) =>
    `Beacon: \`${program}\` is a version from before the language server, ${NOT_SHOWN}. ` +
    "Update it with `pip install --upgrade beaconmc`, then run the command " +
    '"Beacon: Restart Language Server".',
  notRun: (program, reason) =>
    `Beacon: \`${program}\` could not be run, ${NOT_SHOWN}: ${reason}`,
  turnedOff:
    "Beacon: the language server is turned off. The setting `beacon.server.enabled` turns " +
    "it on.",
  failed: (reason) => `Beacon: the language server did not start: ${reason}`,
};

/**
 * The switch for the language server.
 *
 * `restart` stops the server if it runs and starts it again as the settings
 * say now. `stop` ends it. Calls wait for each other, so a setting that
 * changes twice in a row cannot leave two servers running.
 */
function createServerSwitch(deps) {
  const { vscode, LanguageClient, findProgram, probe, env, platform, home } = deps;
  let client;
  let watchers;
  let queue = Promise.resolve();

  function later(work) {
    queue = queue.then(work).catch((error) => {
      vscode.window.showErrorMessage(messages.failed(String(error?.message ?? error)));
    });
    return queue;
  }

  async function stopNow() {
    const old = client;
    client = undefined;
    if (old !== undefined) {
      try {
        await old.dispose();
      } catch {
        // A client that never started cannot be stopped. There is nothing to do.
      }
    }
  }

  /** Say why there is no server, with the ways out as buttons. */
  async function complain(message) {
    const choice = await vscode.window.showWarningMessage(message, OPEN_SETTINGS, TURN_OFF);
    if (choice === OPEN_SETTINGS) {
      await vscode.commands.executeCommand("workbench.action.openSettings", SETTINGS);
    } else if (choice === TURN_OFF) {
      const settings = vscode.workspace.getConfiguration(SETTINGS);
      await settings.update("enabled", false, vscode.ConfigurationTarget.Global);
    }
  }

  async function startNow(byHand) {
    const settings = vscode.workspace.getConfiguration(SETTINGS);
    if (!settings.get("enabled", true)) {
      if (byHand) {
        vscode.window.showInformationMessage(messages.turnedOff);
      }
      return;
    }

    const wanted = String(settings.get("path", "") ?? "").trim();
    const program = findProgram(wanted, env, platform);
    if (program === undefined) {
      // Not waited for: the message stays up until someone answers it.
      void complain(wanted === "" ? messages.notInstalled : messages.notThere(wanted));
      return;
    }
    const answer = await probe(program);
    if (answer !== "ok") {
      const message =
        answer === "too old" ? messages.tooOld(program) : messages.notRun(program, answer);
      void complain(message);
      return;
    }

    if (watchers === undefined) {
      watchers = WATCHED.map((pattern) => vscode.workspace.createFileSystemWatcher(pattern));
    }
    const started = new LanguageClient(
      "beacon",
      "Beacon",
      // The server finds every file by its full path, so where it runs does
      // not matter. The home folder is one that is not in anyone's way: a
      // program that runs in a project's folder keeps Windows from renaming it.
      { command: program, args: ["lsp"], options: { cwd: home } },
      { documentSelector: DOCUMENTS, synchronize: { fileEvents: watchers } },
    );
    client = started;
    await started.start();
  }

  return {
    restart(byHand = false) {
      return later(async () => {
        await stopNow();
        await startNow(byHand);
      });
    },
    stop() {
      return later(async () => {
        await stopNow();
        for (const watcher of watchers ?? []) {
          watcher.dispose();
        }
        watchers = undefined;
      });
    },
    /** Whether a server is running, for the tests. */
    get running() {
      return client !== undefined;
    },
  };
}

module.exports = {
  DOCUMENTS,
  SETTINGS,
  WATCHED,
  OPEN_SETTINGS,
  TURN_OFF,
  messages,
  createServerSwitch,
};
