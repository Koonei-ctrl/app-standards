---
name: context-saver
description: Save a client's context.md (exported from the Claude.ai project "give me the context.md file for this project") into this folder's memory the right way - client facts only, brief-always-wins rule attached, Figma links and screens extracted, outro and glossary noted. Use when the user attaches or points at a context.md, says "/context-saver", "save this context", "remember this project", or starts work on a new client folder.
---

# Context saver: context.md -> client memory, the right way

The context.md comes from Claude.ai: Projects -> the organisation's shared projects -> the SaaS project -> ask "give me the context.md file for this project", download it, put it in the client folder on this machine. This skill turns it into memory that the ad skills can use without it ever overriding a brief.

## What it does (one command)
`python3 ~/.claude/skills/context-saver/scripts/save_context.py <path/to/context.md> [--client <name>]`

1. Copies the file to `<client folder>/context.md` (the folder you are working in) if it is not already there.
2. Extracts what the ad skills need: client name, product one-liner, language(s), brand colours and fonts, Figma links, outro notes, glossary and spelling rules, claims that are allowed or banned, pricing lines.
3. Writes ONE memory file `<client>-context.md` into this folder's memory (`~/.claude/projects/<folder-slug>/memory/`) with type `project`, and adds the index line to `MEMORY.md`. If the file exists it is replaced (the context.md is the source of truth, not the old memory).
4. Stamps the rule at the top of the memory: **the pasted brief always wins over this context; this context wins over nothing in DEFAULTS.md (process rules); it only supplies client facts.**
5. Prints a summary: what was found, every Figma link (the frames step uses them for real screens and the outro), and what is missing (no Figma link, no outro, no glossary) so the user can add it to the context.md.

## Rules
- Client facts only go to memory: brand, claims, pricing, glossary, links, team, status. Never process rules; those live in `~/.claude/skills/ad-router/DEFAULTS.md`.
- Precedence (from DEFAULTS.md): brief > DEFAULTS.md > this client memory > the skill's own text.
- Re-run the command whenever the context.md changes; it replaces the memory, it does not append.
- One context per client folder. A second client gets its own folder and its own run.
- Never put API keys, passwords or test-account credentials from the context into memory; the script drops lines that look like secrets and says so.

## After saving
Tell the user in three lines: the memory file written, the Figma links found, what is missing. Then continue with whatever they asked (usually `/ad-router` with a brief).
