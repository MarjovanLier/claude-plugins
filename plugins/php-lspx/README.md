# php-lspx

Claude Code plugin providing PHP language support by fanning one LSP connection out to three language servers: [intelephense](https://intelephense.com/) for completion and typed hover, phpantom-lsp for navigation, semantic tokens and external analysers, and phpforge for ported PHP Hammer and EA Extended inspections.

## Description

Claude Code accepts only one language server per file type. To run several together, this plugin points Claude Code at `bin/lspfan`, a small multiplexer that starts every configured server, forwards each request to all of them, and merges the replies.

It replaces [lspx](https://github.com/thefrontside/lspx), which the plugin used until version 2.0.0. lspx hangs Claude Code indefinitely on `textDocument/hover` and `textDocument/documentSymbol`: it forwards server-to-client requests such as `workspace/configuration` and `client/registerCapability` to a client that never answers them, then waits forever for a merge that cannot complete, with no timeout. Claude Code's side of that is tracked in [issue #32595](https://github.com/anthropics/claude-code/issues/32595) and [issue #16360](https://github.com/anthropics/claude-code/issues/16360), both still unresolved.

## What lspfan does differently

- **Answers server-to-client requests itself.** A proxy sits in the middle, so it replies to `workspace/configuration` with one empty object per requested item and to `client/registerCapability` with `null`, rather than forwarding them to a client that ignores them.
- **Puts a deadline on every fan-out.** 5 seconds per request, 20 seconds for the handshake, both overridable with `LSPFAN_TIMEOUT` and `LSPFAN_INIT_TIMEOUT`. A slow or silent backend degrades the answer instead of hanging the editor.
- **Treats a failing backend as an abstention.** An error response, a crash, or a missed handshake drops that server from the fan-out. It never takes the process down.
- **Merges diagnostics per URI.** `publishDiagnostics` replaces the whole list for a file, so without merging the last server to publish would erase every other server's findings.

Merge rules: list results concatenate and deduplicate, completion items merge into one list, hover blocks stack separated by a rule, anything else takes the first non-null answer.

Set `LSPFAN_LOG=/path/to/file` to trace dispatch decisions.

## Features

- Code completion merged across servers (intelephense, phpantom-lsp)
- Typed hover, showing each server's view of the symbol
- Go to definition, find references, go to implementation, document symbols
- Import management (phpantom-lsp)
- PHP Hammer and EA Extended inspections with a fix-all code action (phpforge)
- Diagnostics merged from intelephense, phpantom-lsp and phpforge

phpactor was removed in version 3.0.0, and its refactoring and code generation actions went with it. Its diagnostics went too: phpactor ran the phpstan, psalm, mago, mago-lint and php-cs-fixer providers inside its own process, so this plugin no longer reports them.

## Supported File Extensions

| Extension | Language |
|-----------|----------|
| `.php`    | PHP      |
| `.phtml`  | PHP      |
| `.php3`   | PHP      |
| `.php4`   | PHP      |
| `.php5`   | PHP      |
| `.phps`   | PHP      |

## Requirements

`lspfan` needs only Python 3, which macOS and most Linux distributions already provide. Install it and the three servers onto your `PATH`:

```bash
# the multiplexer, shipped with this plugin
install -m 755 bin/lspfan ~/.local/bin/lspfan

# intelephense
npm install -g intelephense

# phpantom-lsp
brew install phpantom-lsp

# phpforge (local crate)
cargo install --path /path/to/phpforge
```

## Configuration

```json
{
  "php": {
    "command": "lspfan",
    "args": [
      "--lsp", "phpantom_lsp --stdio",
      "--lsp", "phpforge lsp",
      "--lsp", "intelephense --stdio"
    ],
    "extensionToLanguage": {
      ".php": "php",
      ".phtml": "php",
      ".php3": "php",
      ".php4": "php",
      ".php5": "php",
      ".phps": "php"
    },
    "transport": "stdio",
    "initializationOptions": {},
    "settings": {}
  }
}
```

Server order no longer matters, unlike under lspx where the last-listed server's reply could replace the others on completion and hover.

> Note: results appear once per answering server, so a class shows up in `documentSymbol` as many times as there are servers that implement it. That is inherent to fanning out.

## Schema Reference

The `.lsp.json` schema was extracted from Claude Code binary version 2.0.55.

To verify or update the schema for newer versions:

```bash
strings ~/.local/share/claude/versions/2.0.55/claude | grep -A 50 'extensionToLanguage'
```

### Available Fields

| Field | Required | Description |
|-------|----------|-------------|
| `command` | Yes | Path to LSP server executable |
| `args` | No | Command line arguments |
| `extensionToLanguage` | Yes | Map of file extensions to language IDs (min 1) |
| `transport` | No | `"stdio"` (default) or `"socket"` |
| `env` | No | Environment variables |
| `initializationOptions` | No | LSP initialisation options |
| `settings` | No | LSP workspace settings |
| `workspaceFolder` | No | Override workspace folder |
| `startupTimeout` | No | Timeout for server startup (ms) |
| `shutdownTimeout` | No | Timeout for server shutdown (ms) |
| `restartOnCrash` | No | Auto-restart on crash |
| `maxRestarts` | No | Maximum restart attempts |

## Author

Marjo van Lier <marjo.vanlier@gmail.com>
