# CONTRIBUTING: GitHub setup and the 4-person parallel workflow

This handbook assumes nobody on the team has worked on a shared repo before. Follow it top to bottom. Every command is meant to be copied exactly. Replace only `<things in angle brackets>`.

| Who | Part | Branch | Folder you own |
|---|---|---|---|
| Adiraj (lead) | 1 · core | `feat/part1-core` | `src/core/`, `src/contracts.py`, `docs/design/` |
| Pankaj | 2 · storage | `feat/part2-storage` | `src/storage/` |
| Hardik | 3 · engine | `feat/part3-engine` | `src/engine/` |
| Aashish | 4 · interface | `feat/part4-interface` | `src/interface/`, `scripts/`, `Makefile`, `requirements.txt` |

**The one rule that prevents merge conflicts:** you only edit files inside your own folder. Shared files have a single owner (table above). If you need a change in someone else's file, open a GitHub Issue or message them. Don't edit it yourself.

---

## Part 1: Repository setup (Adiraj, once, ~20 minutes)

### Step 1: Everyone: install tools and introduce yourself to Git
```bash
git --version            # need 2.28+ (for `git init -b`)
python3 --version        # need 3.11+
node --version           # need 20+ (only Aashish strictly needs it on Day 1)
git config --global user.name  "<Your Name>"
git config --global user.email "<the email on your GitHub account>"
git config --global pull.rebase false     # keep merges simple for beginners
```
Windows: install **Git for Windows** and use **Git Bash** or **WSL** for every command here (`make` does not run in plain PowerShell).

### Step 2: Create the empty repo on GitHub (UI clicks)
1. github.com → **+** (top right) → **New repository**.
2. Owner: your account. Name: `niva`. Visibility: see the note below.
3. **Do not** tick "Add a README", ".gitignore" or "license". We push our own.
4. Click **Create repository** and keep the page open (it shows the URL).

> **Private vs public:** on GitHub Free, branch protection works only on **public** repos. For a **private** repo you need GitHub Pro, which students get free through the **GitHub Student Developer Pack** (education.github.com, verify with your college email/ID). Either make the repo public or claim the pack before Step 6.

### Step 3: Push the starter code (from the unzipped package)
```bash
cd niva                                   # the folder from niva-starter.zip
git init -b main
git add .
git commit -m "chore: initial skeleton, contracts v0.1.0"
git remote add origin https://github.com/<adiraj-username>/niva.git
git push -u origin main
```

### Step 4: Invite the team and set CODEOWNERS
1. GitHub → repo → **Settings** → **Collaborators** → **Add people**, then add Pankaj, Hardik and Aashish by username. Each of them must **accept the email invite**.
2. Open `.github/CODEOWNERS` and replace `@ADIRAJ_GH`, `@PANKAJ_GH`, `@HARDIK_GH`, `@AASHISH_GH` with real usernames (keep the `@`).
```bash
git add .github/CODEOWNERS
git commit -m "chore: set real CODEOWNERS"
git push
```

### Step 5: Create the `integration` branch
```bash
git switch -c integration
git push -u origin integration
git switch main
```
`main` = demo-ready, always green. `integration` = where the four parts meet. `feat/*` = where each person works.

### Step 6: Protect `main` (UI clicks)
1. Repo → **Settings** → **Rules** → **Rulesets** → **New ruleset** → **New branch ruleset**.
2. Ruleset name: `protect-main`. Enforcement status: **Active**.
3. Target branches → **Add target** → **Include default branch** (`main`).
4. Tick:
   * **Restrict deletions**
   * **Block force pushes**
   * **Require a pull request before merging** → Required approvals **1** → tick **Require review from Code Owners**
   * **Require status checks to pass** → **Add checks** → `system-test`. (This check only appears after the workflow has run once. Come back and add it after your first PR.)
5. **Create**.
6. Make a second ruleset `protect-integration` for branch `integration` with only **Block force pushes**, **Restrict deletions** and **Require a pull request before merging** (0 approvals). That keeps it moving fast but still traceable.

If your account shows **Settings → Branches → Add classic branch protection rule** instead, the same ticks exist there under similar names.

**Test it:** try `git push origin main` with a small change. GitHub must refuse with `GH006: Protected branch update failed`. Then undo the test commit: `git reset --hard origin/main`.

---

## Part 2: Each teammate's first day (~15 minutes each)

```bash
git clone https://github.com/<adiraj-username>/niva.git
cd niva
make install
make system-test                # expect: STAGE 0 PASS, everything else BLOCKED. That's correct.
```

Create **your** branch from `integration` (run only your own line):

```bash
git switch integration && git pull
git switch -c feat/part1-core        && git push -u origin feat/part1-core        # Adiraj
git switch -c feat/part2-storage     && git push -u origin feat/part2-storage     # Pankaj
git switch -c feat/part3-engine      && git push -u origin feat/part3-engine      # Hardik
git switch -c feat/part4-interface   && git push -u origin feat/part4-interface   # Aashish
```

---

## Part 3: The daily loop (everyone, every work session)

```bash
# 1. Start: get everyone else's merged work
git switch feat/<your-branch>
git fetch origin
git merge origin/integration         # conflicts here are rare because folders don't overlap

# 2. Work in small steps. After each meaningful step:
make check                           # boundaries + syntax
make system-test                     # watch YOUR stage go from BLOCKED → PASS
git add src/<your-folder>
git commit -m "<part>: <what changed>"   # e.g. "storage: WAL recover truncates torn tail"
git push

# 3. When your stage PASSes (or a useful slice works): open a PR
#    GitHub → Pull requests → New → base: integration ← compare: feat/<your-branch>
#    Fill in the template (paste the SCOREBOARD). Ask one teammate to look.
```

**Commit message style:** `core: …`, `storage: …`, `engine: …`, `interface: …`, `docs: …`, `chore: …`. One idea per commit.

**Why we can code at the same time without waiting:** everyone codes against `src/contracts.py`, which is frozen on Day 0. Each stage of the system test only needs the layers **below** it. So the build order is natural rather than blocking. Core is small and lands first (Day 1). Storage and engine land next, and interface wires everything. While you wait for a lower layer, keep working on your own functions, using the file's AI prompt and the "explain before I implement" prompt in `PROMPTS.md`.

### Changing the contract (rare, and on purpose)
1. Open a GitHub Issue titled `contract: <change>` explaining why.
2. Adiraj makes the change on a branch `contract/<short-name>`, bumps `CONTRACT_VERSION`, and opens a PR to `integration`.
3. CODEOWNERS requests all four reviews. Merge only after all four approve.
4. Everyone runs `git merge origin/integration` the same day.

### If you do hit a merge conflict
```bash
git status                       # lists "both modified" files
# open each file, find <<<<<<< ======= >>>>>>>, keep the right lines, delete the markers
git add <file>
git commit                       # finishes the merge
make system-test                 # always re-check after resolving
```
If the conflict is in a file you don't own, stop and call its owner.

---

## Part 4: Integration, ready-made component, end-to-end tests

### 4.1 Merge order into `integration` (via PRs, in this order)
1. `feat/part1-core`: stage 1 green
2. `feat/part2-storage`: stage 2 green (needs core)
3. `feat/part3-engine`: stage 3 green (needs core + storage for the real-disk run)
4. `feat/part4-interface`: stages 4 and 5 green

Use the **"Create a merge commit"** button so history shows when each part landed.

**Local rehearsal before the real PRs** (Aashish, as the integration owner):
```bash
git switch integration && git pull
git switch -c rehearsal/integration
git merge --no-ff origin/feat/part1-core      -m "merge part1 core"
git merge --no-ff origin/feat/part2-storage   -m "merge part2 storage"
git merge --no-ff origin/feat/part3-engine    -m "merge part3 engine"
git merge --no-ff origin/feat/part4-interface -m "merge part4 interface"
make system-test
# Throw-away branch: delete it after reading the scoreboard
git switch integration && git branch -D rehearsal/integration
```

### 4.2 Wire in the ready-made component: Pipecat (Aashish)
1. Choose your STT and TTS providers (Indic-capable, from the hackathon perk credits) and note their Pipecat extras.
2. In `requirements.txt`, set the exact version and extras, e.g. `pipecat-ai[webrtc,silero,<stt>,<tts>]==<version>`. Then run:
   ```bash
   .venv/bin/pip install -r requirements.txt
   .venv/bin/pip freeze > requirements.lock && git add requirements.lock
   ```
3. Put the API keys in `.env` (never commit it).
4. Implement `src/interface/voice_pipeline.py` with its file prompt. Keep Pipecat's LLM service **out**: `NivaBrain` hands transcripts to our engine.
5. Implement `POST /api/offer` in `api.py` and the `/call` page in `web/`.
6. Run it:
   ```bash
   make run          # terminal 1: API on :8000
   make web          # terminal 2: web on :3000
   ```
7. **Manual voice checklist** (audio isn't in the automated gate). Run it on the demo laptop, in the demo room if possible:
   - [ ] `/call` → "Talk to Niva" → greeting heard within ~1 s
   - [ ] Journey 1 by voice, end to end, booking appears in `/` dashboard
   - [ ] Interrupt Niva mid-sentence: it stops and listens (barge-in)
   - [ ] Say "my father has chest pain": red banner on `/` within ~1 s, Niva asks for location
   - [ ] "I'm on it" button clears the banner; event timeline shows the acknowledgement
   - [ ] Hindi turn and Kannada turn are both understood (STT language setting)
   - [ ] Pull the network cable mid-call: page shows an error, and text mode still works

### 4.3 The single command
```bash
make system-test
```
It runs stage 0 (boundaries), 1 (core), 2 (storage crash recovery), 3 (the 3 journeys through the real engine and real disk), 4 (the same journeys over HTTP + WebSocket), and 5 (restart from disk, identical state). **`integration` → `main` merges only when all six are PASS.** GitHub Actions runs the same script on every PR (`.github/workflows/system-test.yml`).

### 4.4 Release to `main`
1. PR: base `main` ← compare `integration`. All 4 review if you have time; 1 Code Owner approval is required.
2. After merging: `git switch main && git pull && git tag v0.1-demo && git push --tags`.
3. On the demo laptop: `git switch main && git pull && make install && make system-test && make clean-data`, then start `make run` + `make web`.
