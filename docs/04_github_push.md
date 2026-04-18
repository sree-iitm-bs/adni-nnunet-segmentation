# Step 4 — Pushing this repo to GitHub

A complete, copy-paste-able guide assuming you've never done this before.

## A. One-time setup (5 min)

If you don't have a GitHub account, sign up at https://github.com/.

Install git on your machine:

```bash
# Ubuntu / WSL
sudo apt install -y git

# macOS
brew install git
```

Set your identity (use the same email as your GitHub account):

```bash
git config --global user.name  "Senthilkumar"
git config --global user.email "v.senthil@live.in"
```

## B. Authenticate with GitHub (pick one)

### Option 1 — HTTPS + Personal Access Token (easiest)

1. https://github.com/settings/tokens → **Generate new token (classic)**.
2. Scopes: tick `repo` (and `workflow` if you want CI). Expiration: 90 days is fine.
3. Copy the token. **You'll never see it again.**
4. When git asks for a password later, paste the token.

### Option 2 — SSH (more setup once, less typing later)

```bash
ssh-keygen -t ed25519 -C "v.senthil@live.in"     # accept defaults
cat ~/.ssh/id_ed25519.pub
```
Copy the printed public key, paste it at https://github.com/settings/keys.

## C. Create the GitHub repo

1. https://github.com/new
2. **Repository name**: `adni-nnunet-segmentation`
3. **Visibility**: Public (your code, no data) is fine. **Do NOT** check "Initialize with README" — we already have one.
4. Click **Create repository**.
5. Note the URL — either `https://github.com/<you>/adni-nnunet-segmentation.git` or `git@github.com:<you>/adni-nnunet-segmentation.git` for SSH.

## D. Push your local copy

From inside the project folder:

```bash
cd adni-nnunet-segmentation

# Initialise git (first time only)
git init -b main

# Confirm .gitignore is excluding data — should print nothing alarming
git status

# Stage everything that's NOT in .gitignore
git add .

# Sanity check what you're about to commit
git status
git ls-files | grep -E '\.nii|\.dcm|ADNIMERGE' && \
    echo "❌ STOP — data files are about to be committed. Fix .gitignore." || \
    echo "✅ No data files staged"

# First commit
git commit -m "Initial commit: nnUNetv2 ADNI segmentation pipeline"

# Connect to GitHub (use the URL from step C)
git remote add origin https://github.com/<your-username>/adni-nnunet-segmentation.git

# Push
git push -u origin main
```

If you used HTTPS, git will prompt for username (your GitHub handle) and password (the **token** from step B, not your account password).

## E. Verify

Open `https://github.com/<your-username>/adni-nnunet-segmentation` in your browser. You should see:

- The README rendered with the badges and folder map
- All your scripts under `adni_nnunet/`
- The notebook in `notebooks/`
- **No `data/`, `nnUNet_raw/`, or `*.nii.gz` files** — if you see any, immediately:
  ```bash
  git rm -r --cached data/ nnUNet_raw/ predictions/   # untrack
  git commit -m "Remove data files from tracking"
  git push
  ```
  Then check `.gitignore` again.

## F. Updating later

Whenever you change code:

```bash
git add -A
git commit -m "Describe what changed"
git push
```

## G. Things that will trip you up

| Problem | Fix |
|---------|-----|
| `Permission denied (publickey)` | SSH key not added to GitHub. Re-run step B option 2. |
| `Authentication failed` | Use a Personal Access Token, not your GitHub password. |
| Push rejected (`large file`) | A file > 100 MB sneaked in (probably a model checkpoint). `git rm --cached path/to/file && git commit && git push`. Add it to `.gitignore`. |
| Accidentally pushed ADNI data | https://github.com/newren/git-filter-repo to remove from history, then **rotate any tokens and email ADNI ASAP**. |
| `fatal: refusing to merge unrelated histories` | You initialised the GitHub repo with a README. Re-create it without the README, or run `git pull origin main --allow-unrelated-histories`. |

## H. Bonus: badges on the README

After pushing, replace the placeholder badge URLs in `README.md` with your real ones — the GitHub Actions lint badge auto-updates once CI runs.
