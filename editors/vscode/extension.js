"use strict";

// What Visual Studio Code runs when a Beacon file is opened. The colours need
// no code: they come from the grammar. This starts the language server,
// `beaconmc lsp`, which finds mistakes, jumps to declarations and completes
// names. `lib/client.js` does the work.

const os = require("node:os");
const vscode = require("vscode");
const { LanguageClient } = require("vscode-languageclient/node");

const { SETTINGS, createServerSwitch } = require("./lib/client");
const { findProgram, probe } = require("./lib/program");

let server;

async function activate(context) {
  server = createServerSwitch({
    vscode,
    LanguageClient,
    findProgram,
    probe,
    env: process.env,
    platform: process.platform,
    home: os.homedir(),
  });

  context.subscriptions.push(
    vscode.commands.registerCommand("beacon.restartServer", () => server.restart(true)),
    vscode.workspace.onDidChangeConfiguration((event) => {
      if (event.affectsConfiguration(SETTINGS)) {
        void server.restart();
      }
    }),
    // A folder's own `beacon.server.path` only counts once the folder is trusted.
    vscode.workspace.onDidGrantWorkspaceTrust(() => void server.restart()),
  );
  await server.restart();
}

function deactivate() {
  return server?.stop();
}

module.exports = { activate, deactivate };
