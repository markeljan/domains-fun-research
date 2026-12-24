<p align="center"><img src="assets/logo.png" alt="" width="82"></p>

# domains.fun Research

Get a resale estimate, understand the evidence and explore who might use a domain. Search verified public listings without signing in. This plugin runs no local scripts, installs no hooks and needs no API key.

> Research roastclub.com as a fictional example. Explain the price range and its limitations, then suggest two audiences and a practical use for each.

[Try the public demo](https://domains.fun/agents#public) · [See the method](https://domains.fun/methodology) · [Read the skill](skills/domain-research/SKILL.md) · [View the API example](https://domains.fun/developers#plan)

## Install

Choose one option. Check the server address before enabling it. If you already use the public MCP server, add only the skill.

### GitHub Copilot CLI

```sh
copilot plugin marketplace add markeljan/domains-fun-research
copilot plugin install domains-fun-research@domains-fun
copilot mcp list
```

Look for `dfun (http)` under plugin servers.

### Google Antigravity

```sh
agy plugin install https://github.com/markeljan/domains-fun-research
agy plugin list --json
```

The Antigravity client reads [.antigravity-plugin/plugin.json](https://github.com/markeljan/domains-fun-research/blob/main/.antigravity-plugin/plugin.json) and [mcp_config.json](https://github.com/markeljan/domains-fun-research/blob/main/mcp_config.json) in the repository. For a single-client archive, [download the native plugin](https://domains.fun/downloads/domains-fun-antigravity.zip), extract it, then use `agy plugin validate --strict` on the extracted folder. In a mixed repository the validator can warn that two files for other clients are ignored.

### Kiro

Open **Powers → Add Custom Power → Import power from a repository URL**. Paste the following repository, review the capabilities and select **Install**.

```text
https://github.com/markeljan/domains-fun-research
```

### Other clients

The root [plugin.json](https://github.com/markeljan/domains-fun-research/blob/main/plugin.json), [mcp.json](https://github.com/markeljan/domains-fun-research/blob/main/mcp.json) and skill implement the [Agent Plugins 1.0 format](https://agent-plugins.org/). [Download the portable plugin](https://domains.fun/downloads/domains-fun-research.zip) if your client accepts a local folder. For Cursor, Grok Build, VS Code, Claude, ChatGPT and other clients that support a remote MCP connection, choose the client in [public setup](https://domains.fun/agents#public). Use Streamable HTTP with no authentication or extra headers.

### Just the skill

```sh
npx --ignore-scripts skills@1.12.2 add markeljan/domains-fun-research --skill domain-research
```

You can also [upload the single-skill ZIP](https://domains.fun/downloads/domain-research.zip) in a supported workspace. Your assistant needs the public MCP server or permission to send a JSON request to domains.fun.

## What goes where

The single server is [public.domains.fun/mcp](https://public.domains.fun/mcp). Its [official MCP Registry record](https://registry.modelcontextprotocol.io/v0.1/servers/fun.domains%2Fpublic/versions/latest) identifies the same endpoint.

| Tool | What it does |
| --- | --- |
| `appraise_domain` | Estimate a name in USD using comparable sales and reference data. |
| `buyer_ideas` | Suggest potential audiences and use cases. The ideas do not indicate buyer interest. |
| `find_listings` | Search public listings on domains.fun. |

The service receives the requested domain or search filters. The standalone skill can use [the plan endpoint](https://domains.fun/developers#plan) when no MCP connection is available. Use a public example for an unreleased project. Keep credentials, email addresses, private lists and notes out of prompts. Reference prices can be stale or missing. An actual offer may differ from the estimate. Check availability separately.

There is no access to your private workspace, registrar or payment account. These tools cannot publish listings, message a buyer, register a domain, change DNS or accept an offer. For your own portfolio, use the [separate OAuth connector](https://domains.fun/agents).

## Remove the plugin

Use the plugin manager in the client that installed it. In Copilot CLI, run `copilot plugin uninstall domains-fun-research@domains-fun`. In Antigravity use `agy plugin uninstall domains-fun-research`. Remove any separately installed skill on its own.

[Support](https://domains.fun/support) · [Privacy](https://domains.fun/privacy) · [Terms](https://domains.fun/terms) · [License](LICENSE) · [Checksums](https://domains.fun/downloads/SHA256SUMS)
