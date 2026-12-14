# DataLens – Intelligent Data Analysis Dashboard

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Launch%20DataLens-6C63FF?style=for-the-badge&logo=streamlit&logoColor=white)](https://datalens-sujith.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)


DataLens is a local-first web dashboard that helps people inspect, clean, explore, visualize, and report on CSV and Excel datasets without writing analysis code. It combines transparent statistical checks with reversible cleaning actions and interactive Plotly charts.

> **Portfolio project:** DataLens is an educational and analytical aid. Automated quality flags are heuristics; review them against the meaning and rules of your data.

## 🚀 Live demo

**[Launch DataLens](https://datalens-sujith.streamlit.app)** · **[Source code](https://github.com/sai-sujith-24/DataLens)**

Try the dashboard directly in your browser without installing Python. Select one of the three synthetic sample datasets to explore the features immediately.

**Privacy note:** The public demo processes uploaded files on the hosted server. Use synthetic or non-sensitive data only. Run DataLens locally for private datasets.

## Problem statement

People often need to answer basic questions about a spreadsheet but lack a repeatable workflow for checking missing data, duplicates, unusual values, column types, and relationships. Manual spreadsheet review is easy to repeat inconsistently and difficult to turn into a clear report.

## Proposed solution

DataLens places dataset preview, quality review, cleaning, exploratory analysis, visualizations, rule-based insights, and exports in one guided interface. Files are processed in the running Python process; no paid API or external AI service is used.

## Features

- Upload CSV, XLSX, XLSM, or XLS files with Streamlit drag-and-drop; try three included synthetic examples.
- Preview a dataset and inspect its shape, inferred data types, examples, missing counts, unique counts, and memory use.
- Review missing cells, exact duplicate rows, 1.5×IQR numeric outliers, and likely numeric/date values stored as text.
- See the transparent quality heuristic and per-issue suggestions.
- Fill missing values with mean, median, mode, or a custom value; remove incomplete rows or duplicates; clip/remove IQR outliers; rename, remove, and convert columns.
- Undo the latest cleaning action or reset to the original data. Download cleaned CSV and Excel files.
- Explore summary statistics, frequency tables, simple filters, group-by summaries, and correlations.
- Build interactive bar, line, pie, scatter, histogram, box, and correlation heatmap charts; export a chart to standalone HTML.
- Generate conservative, rule-based findings and a PDF report with profile, statistics, data-quality analysis, findings, cleaning history, and static charts.
- Choose a light or dark visual treatment; no dataset is written to disk by the app.

## Technology stack

Python · Streamlit · Pandas · NumPy · Plotly · ReportLab · Matplotlib · OpenPyXL · pytest

Scikit-learn is not included because this release performs descriptive analysis and does not train predictive models. This keeps the analysis explainable and avoids adding an unnecessary dependency.

## System architecture

```mermaid
flowchart TD
    A[CSV or Excel upload] --> B[Streamlit user interface]
    S[Synthetic sample datasets] --> B
    B --> C[In-memory Pandas DataFrame]
    C --> D[Quality checks]
    C --> E[Cleaning operations]
    C --> F[Exploration and insights]
    F --> G[Plotly visualizations]
    E --> H[CSV and Excel exports]
    D --> I[ReportLab PDF report]
    F --> I
```

The app UI lives in `app.py`; reusable data functions live in the `datalens/` package. Uploaded files are read in memory and are not persisted by this app.

## Project structure

```text
DataLens/
├── app.py                       # Streamlit application and navigation
├── requirements.txt             # Runtime and test dependencies
├── README.md
├── CHANGELOG.md                 # Targeted improvements and fixes
├── LICENSE
├── .gitignore
├── .streamlit/config.toml        # Theme and upload-size configuration
├── assets/datalens-logo.svg
├── data/                         # Three deterministic synthetic CSV files
├── datalens/
│   ├── analysis.py               # Profiles, filters, statistics, correlations
│   ├── charts.py                 # Plotly chart factories and recommendations
│   ├── cleaning.py               # Copy-on-write cleaning operations
│   ├── insights.py               # Rule-based descriptive findings
│   ├── io.py                     # CSV / Excel loading and exports
│   ├── quality.py                # Data quality checks and scoring formula
│   ├── reports.py                # In-memory PDF report generation
│   └── samples.py                # Synthetic sample dataset generators
├── docs/
│   ├── TESTING.md                # Latest verification scope and limitations
│   ├── PROFESSIONAL_MATERIALS.md # LinkedIn, resume, demo and interview prep
│   └── screenshots/              # Replaceable screenshot placeholders
└── tests/                        # Automated unit and integration tests
```

## Installation

### Windows laptop using VS Code

1. Install Python 3.11 and VS Code. During Python setup, enable **Add Python to PATH**.
2. Clone the repository (or download and extract its ZIP), then open the project root containing `app.py` and `requirements.txt` in VS Code.

   ```powershell
   git clone https://github.com/sai-sujith-24/DataLens.git
   cd DataLens
   ```
3. Open **Terminal → New Terminal**. In PowerShell, create and activate a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation for this terminal, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` once, then activate again. Or use Command Prompt: `.venv\Scripts\activate.bat`.

4. Install the packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Start the dashboard:

   ```powershell
   streamlit run app.py
   ```

6. Streamlit opens the local app in your browser. Choose a demo dataset or select **Upload a file…** in the sidebar. Press `Ctrl+C` in the terminal to stop it.

### macOS / Linux

```bash
git clone https://github.com/sai-sujith-24/DataLens.git
cd DataLens
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

## Usage

1. Pick Business sales, Student performance, or E-commerce orders in the sidebar, or upload a CSV/Excel workbook.
2. Open **Dataset Overview** to check dimensions, types, memory use, and sample records.
3. Review **Data Quality**. The dashboard explains its heuristic and lists the columns behind each check.
4. In **Data Cleaning**, apply an operation and review the before/after preview. Use **Undo last** or **Reset all** if needed.
5. Use **Exploratory Analysis** to filter, group, inspect distributions, and read correlations. Build charts in **Visualizations**.
6. Review descriptive findings in **Intelligent Insights** and export files in **Download Reports**.

## Fix a NumPy / Pandas import error on Windows

If startup shows `numpy.dtype size changed, may indicate binary incompatibility`, Python is loading compiled packages built against incompatible NumPy versions. Use the project’s own clean virtual environment instead of an existing environment such as `archive` or a global Python installation. DataLens requires NumPy 2 or newer and Pandas 2.3 or newer, matching the current Streamlit / PyArrow stack and avoiding older Pandas binaries.

From the extracted project folder in PowerShell, stop any running Streamlit process with `Ctrl+C`. If `.venv` already exists and still has the error, remove only that project environment with `Remove-Item -Recurse -Force .venv`, then run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
.\.venv\Scripts\python.exe -c "import numpy, pandas; print('NumPy', numpy.__version__, '| Pandas', pandas.__version__)"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

In VS Code, use **Ctrl+Shift+P → Python: Select Interpreter** and select `.venv\Scripts\python.exe`. Running Streamlit through that same interpreter avoids accidentally starting the app with a different Python installation.

## Run tests

From the project folder with the virtual environment active:

```powershell
python -m pytest -q
```

Tests cover file parsing and exports, quality checks, cleaning, filtering and chart creation, synthetic data, rule-based insight generation, and PDF creation.

## Verification status

- The application was launched locally on Windows with Python 3.11 and deployed to Streamlit Community Cloud. Public access was checked in an incognito browser.
- A synthetic validation CSV containing 12 rows, 7 columns, 2 missing cells, 1 duplicate row and 1 extreme unit-price value was used to validate the updated analysis and PDF report. The report matched these expected counts.
- The updated project build reported 42 passing automated tests on Python 3.12.16. A complete Python 3.11 regression run and full cloud feature testing have not yet been confirmed.
- See [testing documentation](docs/TESTING.md) and [changelog](CHANGELOG.md) for the implementation and verification details.

## Deployment

The public deployment is available at [datalens-sujith.streamlit.app](https://datalens-sujith.streamlit.app). The following steps are for deploying your own copy.

### Streamlit Community Cloud (free tier)

1. Push the project to a GitHub repository. Community Cloud deploys from a repository you can administer.
2. Open [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. From your workspace, choose **Create app**, then select the repository, `main` branch, and `app.py` as the main file path. Select Python 3.11 in advanced settings if available.
4. Deploy. The app installs dependencies from the root `requirements.txt`; no secrets are needed.
5. After deployment, test the sample data and upload with non-sensitive data. Manage or delete the app through the Community Cloud workspace.

Streamlit describes Community Cloud as a free app deployment platform. Resource limits, availability, and deployment policies can change; use its current dashboard and documentation if the interface differs.

## Screenshots

## 📸 Application Screenshots

### Home Dashboard
![Home Dashboard](docs/screenshots/dashboard.png)

### Data Quality Analysis
![Data Quality](docs/screenshots/dataquality.png)

### Smart Data Cleaning
![Data Cleaning](docs/screenshots/datacleaning.png)

### Interactive Visualizations
![Visualizations](docs/screenshots/visualizations.png)

### Intelligent Insights
![Intelligent Insights](docs/screenshots/intelligentinsights.png)

### Dark Mode
![Dark Mode](docs/screenshots/darkmode.png)

## Limitations

- The quality score is a transparent prioritization heuristic, not a domain-independent certification.
- The outlier check uses the 1.5×IQR rule and can flag valid rare values; the app never removes outliers automatically.
- Correlation is pairwise linear association and does not establish causation.
- Files are processed in memory. Very large workbooks may exceed available memory or the hosting service's request limits; use the upload-size setting and platform limits as guidance.
- Streamlit reruns the app after UI actions; very large datasets can make interactions slower.
- PDF chart rendering requires Matplotlib. Reports include a maximum of 30 profile columns and 12 numeric summaries for readability.
- This release does not perform predictive modeling or provide domain-specific validation rules.
- In the public deployment, the server processes uploaded files during the session. Do not use sensitive data on an instance you do not control.

## Future enhancements

- User-defined validation rules and reusable cleaning recipes.
- Larger-data support with chunked CSV processing and background jobs.
- Optional date-aware trend summaries and selectable report sections.
- Accessibility review and deeper responsive layout checks.
- More automated UI tests across upload, cleaning, and export flows.

## License

Released under the MIT License. See [LICENSE](LICENSE).
