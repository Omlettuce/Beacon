"use strict";

// Starting and stopping the language server, with stand-ins for Visual Studio
// Code and for the client library. Run by `npm test`.

const assert = require("node:assert/strict");
const { test } = require("node:test");

const {
  DOCUMENTS,
  OPEN_SETTINGS,
  TURN_OFF,
  WATCHED,
  createServerSwitch,
  messages,
} = require("../lib/client");

/** Let what was started without being waited for run to its end. */
const settle = () => new Promise((resolve) => setImmediate(resolve));

/**
 * A stand-in for everything the switch is handed. `seen` records what it did.
 *
 * - `settings`: the values under `beacon.server`
 * - `program`: what looking for the program finds, `null` for nothing
 * - `answer`: what the program says when it is asked for its language server
 * - `choice`: the button pressed on a warning
 */
function world({ settings = {}, program = "/bin/beaconmc", answer = "ok", choice } = {}) {
  const seen = {
    clients: [],
    warnings: [],
    notes: [],
    errors: [],
    commands: [],
    updates: [],
    watchers: [],
    lookedFor: [],
    probed: [],
  };
  const stored = { enabled: true, path: "", ...settings };

  class LanguageClient {
    constructor(id, name, serverOptions, clientOptions) {
      Object.assign(this, { id, name, serverOptions, clientOptions });
      this.state = "new";
      seen.clients.push(this);
    }
    async start() {
      if (seen.failStart) {
        throw new Error(seen.failStart);
      }
      this.state = "running";
    }
    async dispose() {
      if (this.state !== "running") {
        throw new Error("Client is not running");
      }
      this.state = "stopped";
    }
  }

  const vscode = {
    ConfigurationTarget: { Global: 1 },
    window: {
      showWarningMessage: async (message, ...buttons) => {
        seen.warnings.push({ message, buttons });
        return choice;
      },
      showInformationMessage: async (message) => void seen.notes.push(message),
      showErrorMessage: async (message) => void seen.errors.push(message),
    },
    commands: {
      executeCommand: async (...args) => void seen.commands.push(args),
    },
    workspace: {
      getConfiguration: (section) => ({
        get: (key, fallback) => (section === "beacon.server" ? stored[key] : undefined) ?? fallback,
        update: async (key, value, target) => {
          seen.updates.push({ section, key, value, target });
          stored[key] = value;
        },
      }),
      createFileSystemWatcher: (pattern) => {
        const watcher = { pattern, disposed: false, dispose: () => (watcher.disposed = true) };
        seen.watchers.push(watcher);
        return watcher;
      },
    },
  };

  const deps = {
    vscode,
    LanguageClient,
    findProgram: (wanted, env, platform) => {
      seen.lookedFor.push({ wanted, env, platform });
      return program ?? undefined;
    },
    probe: async (found) => {
      seen.probed.push(found);
      return answer;
    },
    env: { PATH: "/bin" },
    platform: "linux",
    home: "/home/me",
  };
  return { seen, stored, server: createServerSwitch(deps) };
}

test("the server is started with the program that was found", async () => {
  const { seen, server } = world();
  await server.restart();

  assert.equal(server.running, true);
  assert.deepEqual(seen.lookedFor, [{ wanted: "", env: { PATH: "/bin" }, platform: "linux" }]);
  assert.deepEqual(seen.probed, ["/bin/beaconmc"]);
  const [client] = seen.clients;
  assert.equal(client.state, "running");
  assert.deepEqual([client.id, client.name], ["beacon", "Beacon"]);
  assert.deepEqual(client.serverOptions, {
    command: "/bin/beaconmc",
    args: ["lsp"],
    options: { cwd: "/home/me" },
  });
  assert.deepEqual(seen.warnings, []);
});

test("the client is not told how to talk, as it would then add an argument", async () => {
  // With `transport` set to stdio the library runs `beaconmc lsp --stdio`.
  const { seen, server } = world();
  await server.restart();
  assert.equal("transport" in seen.clients[0].serverOptions, false);
});

test("the server is sent Beacon files and beacon.toml, and told of changes on disk", async () => {
  const { seen, server } = world();
  await server.restart();

  const { documentSelector, synchronize } = seen.clients[0].clientOptions;
  assert.deepEqual(documentSelector, DOCUMENTS);
  assert.deepEqual(documentSelector, [
    { scheme: "file", language: "beacon" },
    { scheme: "untitled", language: "beacon" },
    { scheme: "file", pattern: "**/beacon.toml" },
  ]);
  assert.deepEqual(
    synchronize.fileEvents.map((watcher) => watcher.pattern),
    WATCHED,
  );
  assert.deepEqual(WATCHED, ["**/*.bcon", "**/beacon.toml", "**/data/**"]);
});

test("the path from the settings is what is looked for", async () => {
  const { seen, server } = world({ settings: { path: "  /opt/venv/bin/beaconmc  " } });
  await server.restart();
  assert.equal(seen.lookedFor[0].wanted, "/opt/venv/bin/beaconmc");
});

test("turned off, nothing is started and nothing is said", async () => {
  const { seen, server } = world({ settings: { enabled: false } });
  await server.restart();

  assert.equal(server.running, false);
  assert.deepEqual(seen.clients, []);
  assert.deepEqual(seen.lookedFor, []);
  assert.deepEqual([seen.warnings, seen.notes], [[], []]);
});

test("turned off, a restart by hand says why nothing happens", async () => {
  const { seen, server } = world({ settings: { enabled: false } });
  await server.restart(true);
  assert.deepEqual(seen.notes, [messages.turnedOff]);
});

test("a program that is not installed is a warning that says how to install it", async () => {
  const { seen, server } = world({ program: null });
  await server.restart();
  await settle();

  assert.equal(server.running, false);
  assert.deepEqual(seen.clients, []);
  assert.deepEqual(seen.probed, []);
  assert.deepEqual(seen.warnings, [
    { message: messages.notInstalled, buttons: [OPEN_SETTINGS, TURN_OFF] },
  ]);
  assert.match(messages.notInstalled, /pip install beaconmc/);
  assert.match(messages.notInstalled, /beacon\.server\.path/);
});

test("a path in the settings with no program there is named in the warning", async () => {
  const { seen, server } = world({ program: null, settings: { path: "/nowhere/beaconmc" } });
  await server.restart();
  await settle();

  assert.equal(seen.warnings.length, 1);
  assert.equal(seen.warnings[0].message, messages.notThere("/nowhere/beaconmc"));
  assert.match(seen.warnings[0].message, /`\/nowhere\/beaconmc`/);
});

test("a version from before the language server is a warning that says to update", async () => {
  const { seen, server } = world({ answer: "too old" });
  await server.restart();
  await settle();

  assert.equal(server.running, false);
  assert.deepEqual(seen.clients, []);
  assert.equal(seen.warnings[0].message, messages.tooOld("/bin/beaconmc"));
  assert.match(seen.warnings[0].message, /pip install --upgrade beaconmc/);
});

test("a program that cannot be run is a warning with the reason", async () => {
  const { seen, server } = world({ answer: "spawn EACCES" });
  await server.restart();
  await settle();

  assert.deepEqual(seen.clients, []);
  assert.equal(seen.warnings[0].message, messages.notRun("/bin/beaconmc", "spawn EACCES"));
});

test("the warning does not hold up the start: it stays until it is answered", async () => {
  const unanswered = new Promise(() => {});
  const { seen, server } = world({ program: null, choice: unanswered });
  await server.restart(); // would never come back if the warning were waited for
  assert.equal(server.running, false);
  assert.equal(seen.warnings.length, 1);
});

test("the button on a warning opens the settings of the server", async () => {
  const { seen, server } = world({ program: null, choice: OPEN_SETTINGS });
  await server.restart();
  await settle();
  assert.deepEqual(seen.commands, [["workbench.action.openSettings", "beacon.server"]]);
  assert.deepEqual(seen.updates, []);
});

test("the other button turns the server off for good", async () => {
  const { seen, stored, server } = world({ program: null, choice: TURN_OFF });
  await server.restart();
  await settle();
  assert.deepEqual(seen.updates, [
    { section: "beacon.server", key: "enabled", value: false, target: 1 },
  ]);
  assert.equal(stored.enabled, false);
  assert.deepEqual(seen.commands, []);
});

test("a restart stops the server that runs and starts a new one", async () => {
  const { seen, server } = world();
  await server.restart();
  await server.restart(true);

  assert.deepEqual(
    seen.clients.map((client) => client.state),
    ["stopped", "running"],
  );
  // The watchers are made once and handed to each client.
  assert.equal(seen.watchers.length, WATCHED.length);
  assert.equal(
    seen.clients[1].clientOptions.synchronize.fileEvents,
    seen.clients[0].clientOptions.synchronize.fileEvents,
  );
});

test("restarts that come together do not leave two servers running", async () => {
  const { seen, server } = world();
  await Promise.all([server.restart(), server.restart(), server.restart()]);
  assert.deepEqual(
    seen.clients.map((client) => client.state),
    ["stopped", "stopped", "running"],
  );
});

test("stop ends the server and lets go of the watchers", async () => {
  const { seen, server } = world();
  await server.restart();
  await server.stop();

  assert.equal(server.running, false);
  assert.equal(seen.clients[0].state, "stopped");
  assert.deepEqual(
    seen.watchers.map((watcher) => watcher.disposed),
    [true, true, true],
  );
  await server.stop(); // a second time is fine
});

test("a server that does not start is an error message, and a later restart still works", async () => {
  const { seen, server } = world();
  seen.failStart = "the program ended at once";
  await server.restart();
  assert.deepEqual(seen.errors, [messages.failed("the program ended at once")]);

  seen.failStart = undefined;
  await server.restart();
  assert.equal(seen.clients.at(-1).state, "running");
  assert.equal(seen.errors.length, 1);
});
