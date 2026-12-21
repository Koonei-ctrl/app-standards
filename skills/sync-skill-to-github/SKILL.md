---
name: "sync-skill-to-github"
description: "Whenever anyone creates, edits or updates a Koonei skill in Claude (a skill that lives in Koonei-ctrl/app-standards/skills), push the new version to that GitHub repo in the same chat."
---

# Sync a changed skill to GitHub

The repo `Koonei-ctrl/app-standards` keeps a copy of the team's skills in `skills/<skill-name>/`. Claude doesn't notify GitHub when a skill is saved, so whoever changes a skill in Claude also updates GitHub in the same chat.

Skills kept in the repo (add new ones here when they're added to the repo):
appstore-payment, email-autocomplete, monorepo-review, project-resources-figma, tonnys-webapp-auto-qa, syntrix-events-check, koonei-product-factory-v2.

## When to run

Run this when, in this chat, a skill that is in the list above (or already exists in the repo's `skills/` folder) was:
- changed through a skill proposal card or a packaged `.skill` file, or
- newly created and the person says it belongs in app-standards.

Run it as soon as the person says they saved the change (or saved it from the card). If they haven't said so, ask in one line: "Saved it? I'll push the same version to GitHub." Do not push a version they didn't save.

## Steps

1. **Get the final files.** Use the exact final content of the skill from this chat: the full SKILL.md after all edits, plus every other file of the skill. For files not changed in this chat, take them from the account copy on disk (`find /root/.claude/skills -path '*/<skill-name>/*' -type f`) or keep the repo's version. Never rebuild a file from memory or from a truncated tool result.
2. **Attach and clone.** Call `add_repo` (owner `Koonei-ctrl`, repo `app-standards`, access `push`) and clone as it instructs, with `--no-single-branch`.
3. **Pick the branch.**
   - If branch `add-koonei-product-factory` exists and isn't merged into main yet (`git merge-base --is-ancestor origin/add-koonei-product-factory origin/main` fails), commit there.
   - Otherwise create `skill-update/<skill-name>-<YYYYMMDD>` from `origin/main`.
   - Never push to `main`.
4. **Write the skill.** Make `skills/<skill-name>/` match the final version exactly: changed and new files written, removed files deleted. Don't touch other skills.
   - `koonei-product-factory-v2` is versioned: also add the previous SKILL.md under `history/` and a `CHANGELOG.md` entry, following what's already there.
5. **README.** If the skill is new, or its `description` changed, update its row in README's "The skills" table and its short section. Otherwise leave the README alone.
6. **Secret check.** Scan the changed files for real keys (actual Stripe, GitHub, Atlassian, AWS values; pattern names like `sk_live_` written as text are fine). If one is found, don't push. Tell the person.
7. **Commit and push.** If `git status` shows no change, say GitHub is already up to date and stop. Otherwise commit `Update <skill-name> skill: <one-line what changed>` and push with `git -c push.negotiate=true push origin <branch>`.
8. **Pull request.** On a `skill-update/...` branch, open a PR into `main` titled `Update <skill-name> skill`, listing what changed. Don't merge it.
9. **Tell the person** in one or two lines: what was pushed, the branch, and the PR link if one was opened.