---
name: "project-resources-figma"
description: "Create or update resources.md in the attached Claude project with a Figma link, and post the same link as a comment on the project's Jira epic."
---

# Project resources + Figma link

Use when the user wants a `resources.md` in the attached Claude project with a Figma link, or asks to "add the Figma link" to the project resources and the epic.

## 1. Get the Figma link
- Look in the current chat first (user messages, earlier tool results). If a `figma.com` link is there, use it and do NOT ask.
- Only if no Figma link is in the chat, ask the user for it (one short question) and wait.
- Keep the URL exactly as given. In the link text use the file name from the URL or the user's wording (e.g. "Unbooze – Brand Kit").

## 2. Create or update `claude/resources.md` in the project
- `project_read` `claude/resources.md`. If it exists, keep its content and add the link under a `## Design` heading (create the heading if missing). Do not add the link twice.
- If it does not exist, create it with `project_write` (path `claude/resources.md`):

```
# Resources

## Design
- [<Figma file name>](<figma url>)
```
- Write the full file back with `project_write` (there is no in-place patch).

## 3. Add the link to the epic's Jira comments
- Find the epic key and site in the project docs (`project_search` for "Jira epic", or read `claude/00_status.md` / `claude/05_jira_epic_description.md`). Typical form: key `SF-1234`, site `<name>.atlassian.net`. If no epic is recorded, ask the user for the key.
- Load the Atlassian tools with ToolSearch if needed (`listJiraIssueComments`, `addOrEditJiraIssueComment`).
- Call `listJiraIssueComments` on the epic. If a comment already contains the same Figma URL, do NOT add another; say it is already there.
- Otherwise call `addOrEditJiraIssueComment` with `cloudId` = site hostname, `issueIdOrKey` = epic key, and a markdown comment such as:
  `Figma link for <Project>: [<Figma file name>](<figma url>)`

## 4. Finish
Reply in one or two sentences: resources.md created/updated, and whether the epic comment was added or already existed (with the epic key). No recap of steps.