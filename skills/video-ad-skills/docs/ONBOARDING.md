# Editor onboarding

Two things a new editor does once, then a routine for every video. No GitHub experience needed: Claude does the installing. If you have no GitHub account yet, create one from the invitation email first (it arrives as "muhammadali-koonei invited you to Video-ads-skill").

## 1. Paste this into Claude Code (Code tab, any folder)

```text
We now use a shared skills repo: https://github.com/muhammadali-koonei/Video-ads-skill
Set this machine up for it:
1. If the GitHub CLI (gh) is missing, install it. If I am not logged in, run gh auth login with the browser (device code) and wait for me to finish in the browser.
2. If ~/.claude/skills already exists and is not this repo, move it to ~/.claude/skills_old_<date>. Then git clone the repo into ~/.claude/skills.
3. Run the one-time setup the skills need (effects/scripts/setup.sh and anything README.md lists), and tell me which keys I still need to add and where (never inside the repo).
4. From now on, before every video: git pull in ~/.claude/skills, read ad-router/DEFAULTS.md, then the brief. Brief > DEFAULTS.md > client memory > skill text.
Report what you did and what is still missing.
```

Claude installs `gh`, opens the browser for the device login, clones the repo, runs the setup, and lists the keys to add. If something needs a password or a key, Claude asks you; it never types them itself.

## 2. One context file per SaaS project

1. In the Claude app: Projects → the organisation's shared projects → the SaaS project → ask "give me the context.md file for this project".
2. Make a folder for that project on your computer and save the file there as `context.md`.
3. Open that folder in the Code tab and run `/context-saver context.md`. It saves the project facts to that folder's memory, lists the Figma links (screens, logo, outro), and stamps the rule that the video brief always wins.

## 3. Every video

```text
cd ~/.claude/skills && git pull
```

Then in the Code tab, in the project folder: `/ad-router` and paste the brief. The router reads `DEFAULTS.md` first, then the brief.

Video walkthrough: `docs/` in this repo lists the current one; ask Muhammad Ali for the link.
