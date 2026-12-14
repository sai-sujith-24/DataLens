# DataLens — portfolio and interview notes

Use these materials as a starting point. Describe only the features you have personally run and can explain.

## LinkedIn project announcement

I built **DataLens — Intelligent Data Analysis Dashboard**, a Python web app that helps people inspect and explore CSV and Excel data without writing analysis code.

The app brings together dataset previews, data-quality checks, reversible cleaning operations, interactive Plotly charts, statistical insights, and downloadable CSV, Excel, and PDF reports. I also added three synthetic sample datasets so someone can try the workflow immediately.

This project helped me practice modular Python development, Pandas and NumPy analysis, Streamlit UI design, data visualization, PDF generation, exception handling, and automated testing. The quality score and outlier checks are transparent heuristics, and the insights explain their limits rather than presenting correlation as causation.

**Tech:** Python, Streamlit, Pandas, NumPy, Plotly, ReportLab, OpenPyXL, pytest.

GitHub: [add your repository link]

## Resume bullets

- Built **DataLens**, a modular Streamlit dashboard for CSV and Excel analysis with interactive Plotly visualizations, data profiling, and downloadable CSV, Excel, and PDF reports.
- Implemented reversible dataset-cleaning workflows for missing values, duplicate records, IQR-based outlier handling, column operations, and type conversion using Pandas.
- Developed explainable quality checks and rule-based statistical insights, then added automated tests for core analysis, cleaning, exports, sample data, and report generation.

## GitHub repository description

A local-first Streamlit dashboard for CSV/Excel profiling, reversible data cleaning, interactive visualization, statistical insights, and PDF reporting.

## Suggested GitHub topics

`python` · `streamlit` · `data-analysis` · `data-visualization` · `pandas` · `plotly` · `data-cleaning` · `reportlab` · `dashboard` · `portfolio-project`

## 60-second demonstration script

> Hi, this is DataLens, a data-analysis dashboard I built with Python and Streamlit. I’ll start with the synthetic business-sales dataset. The overview shows the dataset size, types, memory use, and a row preview. In Data Quality, DataLens flags missing values, duplicates, possible IQR outliers, and columns that may have inconsistent types. The scoring formula is visible, so the number is explainable. In Data Cleaning, I can fill missing values or remove duplicates, compare the original and current previews, and undo the latest action. Next, I can group revenue by region or create an interactive chart. The insights page summarizes patterns using descriptive statistics and explicitly says that correlation does not establish causation. Finally, I can download the cleaned file or generate a PDF report. The app processes the data in memory and uses no external AI API.

## Common interview questions and answers

### 1. Why did you build this project?

I wanted to make the first steps of exploratory data analysis usable through a guided interface. The user can inspect and improve a spreadsheet without knowing the Pandas API, while the code keeps those operations reusable and testable.

### 2. How is the code organized?

`app.py` handles Streamlit navigation and user interaction. The `datalens` package separates file I/O, cleaning, quality checks, exploratory analysis, charts, insights, sample data, and PDF creation. Tests exercise the core functions outside the UI.

### 3. How do you calculate the data-quality score?

It begins at 100 and subtracts normalized rates: missing cells have a 40% weight, duplicate rows 30%, numeric IQR outlier cells 20%, and likely type inconsistencies 10%. The app displays the formula and calls it a heuristic because organizations define quality differently.

### 4. How do you detect outliers?

For each numeric column with enough observations, I calculate Q1 and Q3, then use the Tukey 1.5×IQR bounds. Users can clip values to those bounds or remove rows containing them. Flags are candidates for review, since rare values can be valid.

### 5. How do you avoid destructive cleaning?

Cleaning functions return modified copies. The app saves the previous working DataFrame before a change, allowing one-step undo, and retains the original DataFrame for a full reset.

### 6. How do you avoid misleading insights?

Insights use descriptive quantities such as counts, ranges, medians, category frequencies, and Pearson correlation. They use cautious language, state that correlation is not causation, and do not claim a predictive or causal relationship.

### 7. How do you protect uploaded data?

The app reads uploads into memory, does not persist them, and does not call an external analytics or AI API. A hosted Streamlit server still processes uploads, so deployment access and data sensitivity remain the deployer's responsibility.

### 8. What would you improve next?

I would add user-defined validation rules, chunked processing for larger CSVs, more UI-level tests, and accessible keyboard and screen-reader checks. I would preserve the explainability of the current quality checks.

### 9. Why is scikit-learn not used?

This version answers descriptive-analysis questions and does not train a model. Adding scikit-learn without a real modeling task would increase dependencies without improving the current workflow.

### 10. What are the main limitations?

The app runs in memory, IQR is a general-purpose rule rather than domain truth, correlations are descriptive, and Streamlit reruns can slow down with large datasets. Public deployments should not be treated as private storage.

## Beginner-friendly project explanation

Think of DataLens as a helpful spreadsheet assistant. First, Streamlit shows a webpage and lets a person select a sample file or upload a CSV/Excel file. Pandas reads the file into a table in memory. The overview page shows the table's size and columns.

The quality module checks for blank cells, repeated rows, unusual numeric values, and text columns that look mostly like numbers or dates. It combines these signals into a clearly explained score. The cleaning module changes a copy of the table, so the original is available for reset and the previous version can be restored with Undo.

The analysis module calculates summaries, counts, groups, filters, and correlations. Plotly turns selected columns into interactive charts. The insights module turns selected statistics into plain-language sentences. Finally, the export module writes cleaned data to CSV/Excel bytes and uses ReportLab to assemble a PDF report. The app does not need a paid service or internet API to analyze the data.
