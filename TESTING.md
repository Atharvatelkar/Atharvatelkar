# Validation report

The repository was tested offline using Python's standard library.

- 10 automated tests passed: API payload and authorization header, repository pagination, metric calculation, 365 heatmap cells, initial empty state, partial-calendar rejection, repeated-cursor rejection, redacted API errors, unchanged SVG on failure, successful write and XML validation of the dashboard and four project cards.
- Workflow YAML parsed successfully; expected daily schedule, write permission and publish step were checked.
- A rendered synthetic-data dashboard and project card were visually inspected. The synthetic dashboard is not distributed.
- The delivered SVG contains six em dashes and no contribution cells until a real GitHub API response is retrieved.
- Live authenticated GitHub execution and actual GitHub Actions publishing have not been tested here. Run the workflow on GitHub to verify account access and publishing permissions.

Re-run the automated tests with:

```bash
python3 -m unittest discover -s tests -v
```

## Motion edition validation

- 11 automated tests pass, including the new motion-preservation test on refreshed dashboard SVGs and all project cards.
- The GIF contains 80 distinct timeline frames, loops indefinitely, and runs for 9.6 seconds per cycle. Frames at different times were decoded, compared, and visually inspected.
- Native SVG animations are present in the regenerated SVG and project cards; XML and existing API fixture checks pass.
- The local Chromium executable was unavailable, so live browser/GitHub rendering of the SVG animations was not verified. The banner GIF has been validated directly.
