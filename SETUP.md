# Setup (5 minutes)

1. On GitHub create a **new public repo with the exact same name as your username**
   (e.g. username `mo-dev` -> repo `mo-dev`). GitHub shows a note "special repository" — that's the profile README.
2. Upload everything in this folder to it (keep the folders: `assets/`, `scripts/`, `.github/`).
3. Edit `config.json`: put your `username`, links, about lines, stack and projects.
4. Also replace `YOUR_GITHUB_USERNAME` / `YOUR_LINKEDIN` / email in `README.md`.
5. Repo -> **Settings -> Actions -> General -> Workflow permissions -> Read and write** -> Save.
6. **Actions** tab -> "Update profile cards" -> **Run workflow**. It fetches your real stats and redraws the cards (then daily).

Optional: to count private-repo contributions, create a classic token with `read:user`
and add it as a repo secret named `STATS_TOKEN`.

Run locally: `python scripts/generate.py` (no token = demo data).
