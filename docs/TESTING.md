# Verification notes

## Latest automated run

- Command: `python -m pytest -q -p no:cacheprovider`
- Result: **42 passed** (clean project virtual environment)
- Runtime used for this run: **Python 3.12.16**
- Target compatibility: project instructions and dependencies are intended for **Python 3.11**. A Python 3.11 interpreter was not available in the build environment, so a Python 3.11 runtime install and test run could not be performed here.

## Requested issue checks

| Area | Verification |
| --- | --- |
| Sidebar logo and title | The SVG now has a 220 × 55 px intrinsic size with its full viewBox retained; an automated asset check and Streamlit page smoke test pass. |
| PDF number formatting | Number formatting has unit coverage. A generated report was extracted and checked for grouped values such as `50,000` and for absence of `5e+04`. |
| PDF finding heading | The report keeps its heading and first finding in one ReportLab `KeepTogether` block; an automated structure check passes. |
| PDF distribution | An automated selection check confirms `product` is preferred over `sale_id`; a rendered report showed a product distribution chart and a revenue histogram. |
| Memory display | Unit tests confirm small values use KB and values at/above 1 MB use MB. A rendered report showed `18.20 KB` for a small dataset. |
| Extreme-value trend | A test with a single 50,000 outlier and otherwise flat daily sales confirms that no trend claim is emitted. |
| Date consistency | Valid ISO date strings are not flagged; numeric-looking text still is flagged. |
| Missing-row cleaning | Core tests cover all-column removal and selected-column scope. A Streamlit integration test confirms blank scope removes all rows containing missing values and reports the remaining missing-cell count. |
| Identifier chart recommendations | Tests confirm ID-only fields do not produce automatic chart recommendations and are skipped in report chart selection. |
| Dark appearance | Streamlit AppTest switches to Dark and verifies the dark palette CSS renders without an application exception. This was not a browser pixel-by-pixel review. |
| Excel upload/export | XLSX upload parsing and XLSX export/read-back are round-trip tested with OpenPyXL. Legacy XLS and XLSM files were not separately round-trip tested in this run. |
| Undo and Reset | Streamlit integration tests remove duplicate rows, Undo to the previous DataFrame, repeat the operation, and Reset to the original DataFrame. |
| Empty and invalid uploads | Tests cover a zero-byte CSV, an unsupported extension, and malformed XLSX bytes with clear `ValueError` handling. |

## Practical limitations

- The Python 3.11 runtime itself still needs a local run on a machine with Python 3.11 installed. The app's automated run here used Python 3.12.16.
- Dark appearance was checked with Streamlit's app test harness and CSS assertions, not with screenshots from all browsers and screen sizes.
- Excel regression coverage specifically exercises `.xlsx`; `.xls` and `.xlsm` are accepted by the loader but were not independently round-trip tested.
