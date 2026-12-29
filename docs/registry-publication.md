# Official MCP registry publication

`server.json` is the reviewed public metadata. The GitHub Actions workflow publishes
it after a matching change reaches `main`, or through a manual run on `main`.
It uses the repository's short-lived GitHub OIDC identity. No personal token,
package publishing credential or Nativ API key is needed by the workflow.

Before publication it checks the already-released package's namespace ownership,
validates metadata with the official publisher and detects an existing matching
version. A changed record cannot overwrite the same immutable version. Afterward
it verifies the exact version and latest public record, including the connection
URL and API-key header. It never releases npm/PyPI packages or invokes
localisation operations.

The publisher is pinned to v1.8.8 with its release archive SHA-256. The checkout
action is pinned to the checked v5 commit. Review both pins when upgrading.

## Published package scope

The 9 November 2026 update lists verified PyPI `nativ-mcp` 0.5.0 and the hosted
Streamable HTTP endpoint. The existing npm 0.5.0 wrapper remains available through
the documented `npx` setup. Its published metadata lacks the `mcpName` property
required by the official registry, so it is omitted from this registry record.
Do not advertise a package whose ownership verification will fail. A future npm
release can add that property and be included in a new registry metadata version;
keep the wrapper's pinned Python version aligned with an actually published package.

This updates discovery metadata, not the running MCP service or client configs.
Previously published registry versions are retained.

References checked 9 November 2026:

- https://modelcontextprotocol.io/registry/github-actions
- https://modelcontextprotocol.io/registry/authentication
- https://modelcontextprotocol.io/registry/package-types
- https://github.com/modelcontextprotocol/registry/releases/tag/v1.8.8

## Listing enrichment

Registry metadata 0.5.1 adds Nativ’s display title, the existing public 180px brand icon and the MCP setup page. It still points to the verified Python 0.5.0 package. Registry metadata and package releases are independently versioned; this update does not change customer installs, credentials or the running service. The npm wrapper is added only after a new package with the matching `mcpName` ownership marker is actually published and verified.

## Wording update

Registry metadata 0.5.3 gives the listing a title and description that say what Nativ does, because directories and assistants search that text. `scripts/update_docs.py` keeps both fields equal to `src/nativ_mcp/catalog.py`.

Registry metadata 0.6.0 points to the released Python 0.6.0 package.

Registry metadata 0.6.1 points to the released 0.6.1 packages. It lists the npm launcher next to the Python package, for apps that start servers with `npx`. The launcher installs `uv` when it is missing. The API key is optional for the hosted server, because an app can ask people to sign in instead. This version was published after the live server had 0.6.1.

Registry metadata 0.6.4 points to the released 0.6.4 packages. The live server had 0.6.4 before this was published.

Registry metadata 0.6.5 points to the released 0.6.5 packages. The live server already sent whole lists before this was published.

## Sign-in without a key

People can sign in from their app instead of sending a key. On 26 December 2026 the whole sign-in worked in Claude with the live server. Claude Code 2.1.358, Codex 0.180.0, Grok Build 1.0.116 (terminal), Gemini CLI 0.74.1 and opencode 1.19.6 finished it with this server on a local machine, next to a stand-in for the Nativ API that uses the real rule for return addresses.

## Plugins

| Folder | Who installs it | Connects with |
| --- | --- | --- |
| `plugins/nativ` | People who add this repository as a marketplace in Claude Code | An API key, every tool |
| `plugins/nativ-directory` | People who find Nativ in Anthropic's plugin directory | Sign-in, 12 tools |
| `plugins/nativ-cursor` | People who use Grok Build, which was called Cursor until 30 November 2026 | An API key, every tool |
| `plugins/nativ-antigravity` | People who use Google Antigravity | An API key, every tool |

`agy plugin install https://github.com/Nativ-Technologies/nativ-mcp` reads the root of this repository. So `scripts/update_docs.py` copies the Antigravity settings to `.antigravity-plugin/plugin.json` and `mcp_config.json`. Both manifests pass Google's published schema. Nobody has installed the plugin in Antigravity yet.

Anthropic's directory does not accept plugins that generate images, video or audio with AI, that send an API key in a header, or that run programs outside their server. So its plugin uses `https://mcp.usenativ.com/claude/mcp`, and its skill has no terminal commands. The directory follows `main` and checks it every six hours. Raise the plugin's version when you change it.

## Releasing the packages

A GitHub release publishes `nativ-mcp` to PyPI and then to npm, through `.github/workflows/publish.yml`. PyPI and npm trust that workflow, so there are no tokens. The tag, `pyproject.toml` and `npm/package.json` must have the same version. Afterwards, set the new versions in `server.json`.
