<p align="center"><img src="assets/logo.png" alt="" width="82"></p>

# domains.fun Research

Check whether a site you deploy relies on a domain due for renewal. The optional local checker works without a login, a network connection or a package install. For public names, the separate research skill compares resale estimates, reported sales and buyer audiences.

## Run a local example

From the repository root with Python 3.10 or newer, run the included [example](skills/domain-deploy-check/SKILL.md).

```sh
cd skills/domain-deploy-check
python3 -IB scripts/check.py --inventory examples/registrar.csv --cname examples/CNAME --site example.org --as-of 2027-01-01 --within 30
```

Expect exit 1. The project on example.org is outside the window. The Pages site on docs.example.com uses a premium registration due in 11 days. Auto-renew is on, so verify the charge and payment method before release.

Replace the samples with a CNAME file or a package.json homepage and your registrar exports. Omit the fixed date for a current check. Keep inventories outside public repositories. The [Python helper](skills/domain-deploy-check/scripts/check.py) reads only the files you select. No hooks run at install. Use `--json` for a local build check. It exits 0 for a clear report, 1 when a site needs review and 2 for invalid input or a blocked export. Hostnames are hidden unless you add `--show-names`.

For a private import, `--import-csv` writes the registrations in the supplied files to a new CSV, excluding fields like contact details and notes. Different registrar records block export until you resolve them. No file is uploaded. The helper makes no DNS or ownership checks. Never assume a domain is unused based on the absence of a project match.

## Research a public name

> Research roastclub.com as a fictional example. Explain the price range and its limitations, then suggest two audiences and a practical use for each.

[Try the public demo](https://domains.fun/agents#public) · [See the method](https://domains.fun/methodology) · [Read the skill](skills/domain-research/SKILL.md) · [View the API example](https://domains.fun/developers#plan)

## Install

Choose one option. Check the server address before enabling it. If you already use the public MCP server, install only the skills you need.

### GitHub Copilot CLI

```sh
copilot plugin marketplace add markeljan/domains-fun-research
copilot plugin install domains-fun-research@domains-fun
copilot mcp list
```

Look for `dfun (http)` under plugin servers.

### Grok Build

Check the [plugin manifest](https://github.com/markeljan/domains-fun-research/blob/v1.1.1/.grok-plugin/plugin.json) and [server](https://github.com/markeljan/domains-fun-research/blob/v1.1.1/.mcp.json). Install directly from our GitHub release.

```sh
grok plugin install markeljan/domains-fun-research@v1.1.1
```

Review the source in the terminal. Confirm only if you trust it. If the CLI asks you to repeat the command with `--trust`, do so only after review. Then run `grok mcp list-tools dfun`. Expect the three tools below. Use `grok mcp doctor dfun` to check the plugin endpoint.

### Gemini CLI

For organizations using Gemini Code Assist Standard or Enterprise. Google moved individual free, Pro and Ultra users to [Antigravity CLI](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).

Review [gemini-extension.json](https://github.com/markeljan/domains-fun-research/blob/v1.1.1/gemini-extension.json) and the [skill](skills/domain-research/SKILL.md). The extension allows only the three public tools listed below. Use a new installation or keep your existing public server and add just the skill.

```sh
gemini extensions install https://github.com/markeljan/domains-fun-research --ref=v1.1.1
```

Review the prompt before accepting. Run `gemini extensions list` to check for the extension and both skills. Run `gemini mcp list` to check that `dfun` connects to `https://public.domains.fun/mcp`. This uses the GitHub source. The other clients’ ZIPs do not include the Gemini CLI manifest.

### Google Antigravity

```sh
agy plugin install https://github.com/markeljan/domains-fun-research
agy plugin list --json
```

The Antigravity client reads [.antigravity-plugin/plugin.json](https://github.com/markeljan/domains-fun-research/blob/main/.antigravity-plugin/plugin.json) and [mcp_config.json](https://github.com/markeljan/domains-fun-research/blob/main/mcp_config.json) in the repository. For a single-client archive, [download the native plugin](https://domains.fun/downloads/domains-fun-antigravity.zip), extract it, then use `agy plugin validate --strict` on the extracted folder. In a mixed repository the validator can warn that files for other clients are ignored.

### Kiro

Open **Powers → Add Custom Power → Import power from a repository URL**. Paste the following repository, review the capabilities and select **Install**.

```text
https://github.com/markeljan/domains-fun-research
```

### Other clients

The root [plugin.json](https://github.com/markeljan/domains-fun-research/blob/main/plugin.json), [mcp.json](https://github.com/markeljan/domains-fun-research/blob/main/mcp.json) and skills implement the [Agent Plugins 1.0 format](https://agent-plugins.org/). [Download the portable plugin](https://domains.fun/downloads/domains-fun-research.zip) if your client accepts a local folder. For Cursor, VS Code, Claude, ChatGPT and other clients that support a remote MCP connection, choose the client in [public setup](https://domains.fun/agents#public). Use Streamable HTTP with no authentication or extra headers.

### Individual skills

```sh
npx --ignore-scripts skills@1.12.2 add markeljan/domains-fun-research --skill domain-deploy-check
npx --ignore-scripts skills@1.12.2 add markeljan/domains-fun-research --skill domain-research
```

For public research alone you can also [upload the single-skill ZIP](https://domains.fun/downloads/domain-research.zip) in a supported workspace. Your assistant needs the public MCP server or permission to send a JSON request to domains.fun.

## What goes where

The single server is [public.domains.fun/mcp](https://public.domains.fun/mcp). Its [official MCP Registry record](https://registry.modelcontextprotocol.io/v0.1/servers/fun.domains%2Fpublic/versions/latest) identifies the same endpoint.

| Tool | What it does |
| --- | --- |
| `appraise_domain` | Estimate a name in USD using comparable sales and reference data. |
| `buyer_ideas` | Suggest potential audiences and use cases. The ideas do not indicate buyer interest. |
| `find_listings` | Search public listings on domains.fun. |

For public research the service receives the requested domain or search filters. Keep private exports out of prompts and use the Python helper directly when running locally. A remote assistant may process what you share with it. When no MCP connection is available, the standalone skill can send one domain to [the plan endpoint](https://domains.fun/developers#plan) at `https://domains.fun/api/v1/plan?evidence=summary`. Use a public example for an unreleased project. Keep credentials, email addresses, private lists and notes out of prompts. Reference prices can be stale or missing. An actual offer may differ from the estimate. Check availability separately.

There is no access to your private workspace, registrar or payment account. These tools cannot publish listings, message a buyer, register a domain, change DNS or accept an offer. For your own portfolio, use the [separate OAuth connector](https://domains.fun/agents).

## Remove the plugin

Use the plugin manager in the client that installed it. In Copilot CLI, run `copilot plugin uninstall domains-fun-research@domains-fun`. In Grok Build, run `grok plugin uninstall domains-fun-research`. In Gemini CLI, run `gemini extensions uninstall domains-fun-research`. In Antigravity use `agy plugin uninstall domains-fun-research`. Remove any separately installed skill on its own.

[Support](https://domains.fun/support) · [Privacy](https://domains.fun/privacy) · [Terms](https://domains.fun/terms) · [License](LICENSE) · [Checksums](https://domains.fun/downloads/SHA256SUMS)
