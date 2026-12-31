# Coding Agent Usage Report

A small open-source tool that looks at how you use coding agents on your own computer and turns it into a one-page report. Kylon asks candidates to run it when they apply, because we hire people who already work with agents every day.

It runs entirely on your machine, makes no network requests, and never reads out what you typed or what the agent wrote. You look at the report first and send it yourself.

## What the report shows

- How many of the last 30 days you used coding agents, with a 90-day activity calendar
- Prompts, sessions and agent steps (tool calls), and how many prompts you typed versus sent from scripts or the SDK
- What the same usage would cost at public API list prices
- Which models answered, from frontier to light
- A task complexity score built from five signals: agent steps per prompt, long sessions, extended thinking, sub-agents and MCP tools, and context size
- Which agents are installed and how much your setup is customised (counts of skills, MCP servers and hooks)

Supported agents: Claude Code, Codex CLI, Cursor, Gemini CLI, Antigravity, Hermes, Pi, OpenClaw, OpenCode, Kimi Code, GLM, Windsurf, Cline, Roo Code and Amp. You can name others yourself; they are marked as self-reported.

## What it never includes

Prompts or responses, code, file paths, project or repository names, skill, MCP or plugin names, usernames, hostnames or email addresses. Prompt text is only checked in memory to tell a real prompt from a tool result or a system message, and is never stored. The whole tool is one Python file using only the standard library, so you can read it before you run it: [`scripts/scan_usage.py`](scripts/scan_usage.py).

## Run it

You need Python 3.9 or newer.

**With your coding agent.** Ask it: "Install the skill from https://github.com/KylonAI/coding-agent-usage-report and run it." For Claude Code you can also install it as a skill:

```bash
git clone https://github.com/KylonAI/coding-agent-usage-report ~/.claude/skills/coding-agent-usage-report
```

Then tell Claude Code to run the coding agent usage report. For Codex, clone it into `~/.codex/skills/` the same way.

**On its own.**

```bash
git clone https://github.com/KylonAI/coding-agent-usage-report
cd coding-agent-usage-report
python3 scripts/scan_usage.py --out-dir ./report
```

Add `--other-agents "Aider,Devin"` for agents it does not scan.

It writes `report/coding-agent-report.html` (open it in your browser) and the same numbers as `report/coding-agent-report.json`.

## Send it

Check the report first. Then, from the Gmail or Outlook address you applied with:

- If we emailed you asking for the report, reply to that email and attach `coding-agent-report.html`.
- Otherwise, use the Gmail or Outlook link the script prints. It opens an email to hr@kylon.io with the subject filled in; attach the HTML file, add your name and the role, and send.

## How the numbers are counted

The definitions are at the bottom of every report. In short: a prompt is a message sent to an agent by a person or a script, not counting tool results, sub-agent briefs or system messages; a resumed session is counted once; API-equivalent cost uses public list prices per model and is shown only as a measure of volume. Claude models are priced by family and version, with 5-minute and 1-hour cache writes at their own rates when the log records the split; a model the script has no list price for is marked with an asterisk and estimated.

## About Kylon

[Kylon](https://kylon.io/?utm_source=github&utm_medium=referral&utm_campaign=coding-agent-usage-report) is an AI-native workspace where people and agents work together as one team. See our open roles at [kylon.io/careers](https://kylon.io/careers?utm_source=github&utm_medium=referral&utm_campaign=coding-agent-usage-report).

## License

MIT. See [LICENSE](LICENSE).
