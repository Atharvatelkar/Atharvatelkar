# Setup — Atharvatelkar GitHub profile

## 1. Upload the repository

1. Extract the ZIP. The folder inside is named `Atharvatelkar`.
2. Log into GitHub as **Atharvatelkar** and create a **public** repository named exactly `Atharvatelkar` (matching your username). If it already exists, back it up first and update it rather than making another repository.
3. Upload the contents of the extracted folder, including the hidden `.github` directory. The repository root must contain `README.md` and not an extra nested folder. The terminal method below is recommended because it includes hidden files.
4. Keep `main` as your default branch (the workflow also supports `master`).

### Terminal method — new empty repository only

In a terminal opened in the extracted **Atharvatelkar** folder, run:

```bash
git init -b main
git add .
git commit -m "Create executive GitHub profile"
git remote add origin https://github.com/Atharvatelkar/Atharvatelkar.git
git push -u origin main
```

If the repository already exists or has commits, instead clone it into a separate folder, copy the extracted contents into that clone, review the changes with `git status`, then commit and push normally. Do not force-push.

For browser upload: use Add file > Upload files; if the browser's folder picker skips `.github`, create `.github/workflows/update-dashboard.yml` using Add file > Create new file and copy the workflow contents.

## 2. Enable automatic live updates

1. Open the new repository on GitHub, then **Actions**.
2. Enable workflows if GitHub prompts you.
3. Select **Update GitHub dashboard** > **Run workflow** > choose the default branch > **Run workflow**.
4. Watch the run. Upon success, the bot commits the updated SVG and your profile renders the actual metrics.
5. The job is scheduled daily at 02:23 UTC (07:53 IST); GitHub may delay scheduled jobs. It also runs on changes to generator/tests/workflow on main or master. GitHub may disable scheduled jobs after prolonged public-repository inactivity; re-enable them from Actions when necessary.

The workflow uses the repository's automatic `GITHUB_TOKEN` and requests only `contents: write` for the dashboard commit. No personal access token or manually entered credentials are necessary if this token has sufficient API access. If committing is denied, check repository Settings > Actions > General and any branch protection or rulesets. Do not disable important protections just to make the job work.

### Optional fallback for API authentication

If GitHub's repository token cannot retrieve the user/calendar via GraphQL, create a personal access token with the minimum permissions needed to **read public information**. Use a short expiry; never grant broad private repository access just for this dashboard. If using a classic token, public data generally requires no additional scopes. Do not enable `read:user` or private-repository access just to make the dashboard work.

In the profile repository go to **Settings > Secrets and variables > Actions > New repository secret** and enter:

- Name: `PROFILE_READ_TOKEN`
- Secret: your token value

The workflow uses this optional token for API reads only. The standard repository token still handles the Git commit. A private-data-capable token could make nonpublic aggregate statistics visible on your public profile, so avoid one.

Never put credentials in README, SVG, a committed file, a shell command argument, or a screenshot. The generator reads environment variables and suppresses raw API error bodies. Revoke a token immediately if you accidentally publish it.

## 3. Understand the metrics

- **Public repos:** all public, non-fork, user-owned repositories returned by GitHub; not just the first 100. The profile repository itself is included.
- **Stars earned:** sum of stars on those public repositories.
- **Followers:** GitHub account follower count.
- **Contributions:** sum of the actual daily counts in the requested 365 UTC calendar days, including the current day.
- **Commits / Pull requests:** GitHub contribution counts during the same query window, subject to GitHub's contribution rules. These are not all-time event totals.
- **Heatmap:** one cell per actual calendar day, colored according to the API's contribution level; the initial SVG displays no sample counts.
- GitHub visibility rules and the API token affect returned activity. No raw repository names or private repository records are written. Automation commits use a bot identity, not yours.

If the API fails, returns partial data, or returns an incomplete calendar, the job fails without overwriting the last valid dashboard. The SVG shows its last successful refresh date (UTC).

## 4. Personalize

Edit `README.md` for your LinkedIn or other links. The four project cards are intentionally not linked to guessed repository URLs. After verifying the exact public links, wrap each card in an HTML anchor, for example:

```html
<a href="https://github.com/Atharvatelkar/YOUR-VERIFIED-REPOSITORY">
  <img src="assets/swiggy-campus.svg" alt="Swiggy Campus" width="100%">
</a>
```

Keep the project taglines accurate. For work sold or delivered to a company (including MedPath), confirm you have permission before sharing proprietary source, branding, data or assets. The card is only a portfolio description, not a redistribution of that code.

## 5. Test locally (Python 3.10+)

No third-party Python packages are required.

```bash
python3 -m unittest discover -s tests -v
```

For a blank initial SVG:

```bash
python3 scripts/generate_dashboard.py --placeholder
```

Do not run the placeholder command after a live refresh unless you deliberately want to clear displayed statistics.

For live local generation, set `GITHUB_TOKEN` as an environment variable securely (or `PROFILE_READ_TOKEN` if needed), then run:

```bash
python3 scripts/generate_dashboard.py --login Atharvatelkar
```

On Windows, use `py -3` instead of `python3` if needed. The default output is `generated/profile-dashboard.svg`.

### References

- [GitHub profile README](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme)
- [GitHub GraphQL user fields](https://docs.github.com/en/graphql/reference/users)
- [GitHub Actions token authentication](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token)
- [Workflow scheduling](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#schedule)

## Motion edition

- The banner is a pre-rendered, looping 80-frame GIF. Its orbit, sweep and three rotating taglines work without scripts or third-party endpoints.
- The dashboard and project cards use native SVG animations for moving gold accents and a traveling outline across the live contribution calendar. The actual counts and heatmap colors remain unchanged by animation.
- The dashboard's motion is regenerated by the existing daily workflow. No new secrets or workflow dependencies are needed.
- The README has a still banner fallback for browsers/renderers honoring the reduced-motion picture source; SVG decorative motion is hidden via a reduced-motion media query. Rendering support can vary across viewers.
- Optional banner regeneration: install Pillow locally and run `python3 scripts/create_motion_banner.py`. This is not required for the daily workflow. Both the animated GIF and still PNG are included.
