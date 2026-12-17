# AI-Based Task Scheduling Planner

CPE 551 Final Project, Fall 2026

## Project Video

https://www.youtube.com/watch?v=eaGqFL9zMKM

## Project Description

Students get assignments from many classes, and Canvas only shows when things are due, not when to work on them. Our planner gets a student's assignments from Canvas, estimates how long each one takes, puts them in order of what's due first, and creates a weekly study schedule using the student's free time.

Students can't get Canvas API tokens, so we use the **Canvas Calendar Feed** link that every student has (Canvas → Calendar → Calendar Feed).

### What it does
- Imports assignments from a Canvas Calendar Feed (.ics). It keeps only assignments and converts due dates to local time.
- Uses sample data if no Canvas link is given, so the program always runs.
- Estimates study hours and sorts assignments by priority.
- Lets the student add class times and study times for each day of the week.
- Creates a study schedule that only uses study time and never goes past a due date, and shows it as a chart.
- Website: edit hours, mark assignments as done, and see each assignment's description.
- Optional AI study estimates and an "Ask AI" assistant (needs an OpenAI API key; everything else works without it).

## Project Structure

```
ai-study-planner/
├── main.ipynb               # Main program
├── src/
│   ├── models.py            # Assignment class
│   ├── canvas_data.py       # Loads assignments from Canvas or the sample CSV
│   ├── workload_analyzer.py # Estimates hours and sorts by priority
│   ├── schedule_generator.py# Booking, WeeklyAvailability, schedule and chart
│   ├── ai_estimator.py      # Optional AI estimates
│   └── planner_assistant.py # Optional AI assistant
├── api/main.py              # Backend for the website (FastAPI)
├── frontend/                # Website (React)
├── data/                    # Sample data
├── tests/                   # pytest tests
└── requirements.txt         # Python libraries
```

**How it connects:** `main.ipynb` uses the modules in `src/`. `load_assignments()` makes `Assignment` objects → `WorkloadAnalyzer` adds hours and priority → `create_schedule()` puts them into the study times in `WeeklyAvailability` → `plot_schedule()` draws the chart. The website uses the same modules through `api/main.py`.

## Data

- **Real data:** the student's own Canvas Calendar Feed link. It is not saved in this repository.
- **Sample data:** `data/sample_assignments.csv` and `data/sample_calendar.ics` are made-up assignments. **They were created with the help of an AI tool** and have no real student information.

## Requirements

- Python 3.13 (3.12 or 3.14 also work)
- Libraries (in `requirements.txt`): `icalendar`, `matplotlib`, `fastapi`, `uvicorn`, `pytest`
- To run the notebook: `notebook` and `ipykernel`
- Jupyter kernel: Python 3 from the project's `.venv`
- For the website only: Node.js 18 or newer

## How to Run

### 1. Download the project
```bash
git clone https://github.com/Urvin28/ai-study-planner.git
cd ai-study-planner
```

### 2. Install

**Mac (Terminal):**
```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install notebook ipykernel
```

**Windows (PowerShell):**
```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install notebook ipykernel
```
If Windows blocks the second line, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

### 3. Run the notebook

**In VS Code:** open the project folder, open `main.ipynb`, click **Select Kernel** (top right), choose `.venv`, then click **Run All**.

**Or in the browser:** run `jupyter notebook main.ipynb`, then click **Run → Run All Cells**.

You will see the weekly availability, the assignments in priority order, the study schedule, a chart of the schedule, and examples of error handling.

### 4. Run the tests
```bash
python -m pytest -q
```

### 5. Run the website (optional)

Live site: https://ai-study-planner-1-er3c.onrender.com/ (the first load can take about a minute)

To run it on your computer, open two terminals:

**Terminal 1 (backend), in the project folder with `.venv` active:**
```bash
uvicorn api.main:app --port 8000
```

**Terminal 2 (frontend):**
```bash
cd frontend
npm install
npm run dev
```
Then open the link it shows (usually http://localhost:5173).

**On the website:** create a profile → click **Refresh Canvas feed**, paste your Canvas feed link, and click **Import assignments** → click the calendar to add class and study times → click **Generate Study Schedule**.

For the AI features, set your key before starting the backend: `export OPENAI_API_KEY="your-key"` (Mac) or `$env:OPENAI_API_KEY="your-key"` (Windows).

## Project Requirements

### Part 1
1. **Classes with a relationship:** `WeeklyAvailability` holds `Booking` objects (composition) in `schedule_generator.py`. Also `Assignment` and `WorkloadAnalyzer`.
2. **Functions:** `load_assignments()`, `load_from_feed()`, `load_from_csv()`, `create_schedule()`, `plot_schedule()`
3. **Advanced libraries:** `matplotlib` (schedule chart) and `icalendar` (reads the Canvas feed)
4. **Exception handling:** `ValueError` for bad dates, hours and bookings; `FileNotFoundError` for a missing file; `TypeError` for invalid bookings. **Tests:** in the `tests/` folder.
5. **Data I/O:** reads the CSV file and Canvas `.ics` feeds
6. **Loops and if statements:** in `load_from_feed()` and `create_schedule()`
7. **Mutable and immutable types:** lists, dicts and sets; strings, numbers and tuples
8. **`__str__` and operator overload:** `Assignment.__str__` and `Assignment.__eq__`; also `Booking.__str__` and `WeeklyAvailability.__len__`
9. **Docstrings and comments:** in the classes and functions
10. **`__name__`:** `if __name__ == "__main__":` in `canvas_data.py`

### Part 2
1. **List comprehension:** e.g. in `planner_assistant.py`
2. **Built-in modules:** `csv`, `datetime`, `json`, `re`, `urllib`
3. **Lambda and filter:** `lambda` sort keys and `filter()`
4. **getattr():** used to read assignment descriptions

### Grading Rubric
- **Program correctness:** the notebook and website run and give a study schedule; bad input (dates, hours, bookings, missing files) is handled with clear error messages; tests check the main logic.
- **Code structure:** the main program is `main.ipynb`; classes and functions are in modules in `src/`.
- **Names and formatting:** descriptive names that follow Python style (e.g. `load_assignments`, `WeeklyAvailability`).
- **Documentation:** docstrings and comments in the code, and this README.
- **Logical flow:** load data → analyze workload → create schedule → show chart.
- **Video:** project pitch followed by a live demo (see **Project Video** above).

## Group Members

| Name | Email | Stevens ID |
|---|---|---|
| Amy Arias | aariasra@stevens.edu | 20023749 |
| Urvin Chandpra | ksavage@stevens.edu | 20015376 |
| Kailyn Savage | uchandpa@stevens.edu | 20049113 |

## Contributions

- **Amy Arias (Canvas Data & Integration):** `Assignment` class, loading assignments from the Canvas feed and CSV, sample data and tests, React setup and assignment list, website deployment.
- **Urvin Chandpra (Workload Analysis & AI):** `WorkloadAnalyzer`, AI estimates, AI assistant, backend API.
- **Kailyn Savage (Scheduling & Notebook):** `Booking`, `WeeklyAvailability`, study schedule and chart, `main.ipynb`.