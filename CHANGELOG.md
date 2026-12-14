# Changelog

## Unreleased — targeted reliability and presentation fixes

- Sized the inline sidebar logo to fit the available width so the full DataLens wordmark stays visible.
- Added shared number and memory formatters. Reports and dashboard memory indicators show KB for small datasets, and report statistics use comma grouping instead of compact scientific notation.
- Kept the Key findings heading and its first finding together across PDF page breaks.
- Changed the PDF categorical chart selection to prefer product, region, category, or segment fields, and ignore identifier columns. Numeric PDF charts also skip identifier fields.
- Switched date trend comparisons to medians, reducing the influence of isolated extreme values, and explained that limitation in the insight text.
- Recognized strongly date-like text columns during quality checks to avoid false type inconsistency flags.
- Added identifier detection to automatic chart recommendations and chart defaults.
- Clarified missing-row cleaning feedback by reporting how many missing cells remain after the chosen removal scope.
- Expanded automated coverage for dark-theme rendering, Excel round trips, empty and malformed uploads, missing-row removal, chart recommendations, PDF layout helpers, Undo, and Reset.

See [docs/TESTING.md](docs/TESTING.md) for verification scope and environment details.
