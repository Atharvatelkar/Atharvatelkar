# Profile checks

Run the offline suite from the repository root with Python 3.10 or later.

```sh
python -m unittest discover -s tests -v
```

The 13 tests cover GitHub API requests, pagination, error handling, dashboard updates and artwork. They check that each valid calendar has 365 real date slots, a failed refresh leaves the previous SVG intact, and the initial placeholder has no fabricated counts.

The artwork tests parse the SVG files, check the six project cards and 30 labelled skill icons, and match local README image references to the files on disk.

## Visual checks

- Preview the README at desktop and phone widths. The cards should wrap from two columns to one and all images should stay within the viewport.
- Enable reduced motion. Check that the still image replaces the animated banner and the decorative SVG motion stops.
- Open the five linked project cards and verify the destination repositories. Swiggy Campus has no external link.
- After publishing a dashboard change, verify the GitHub Actions run and the date in `generated/profile-dashboard.svg`. The offline tests use fixtures and do not contact GitHub.
