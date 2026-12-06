# AquaGuard AI
## Smart Underground Water Pipeline Monitoring and Leak Detection System

AquaGuard AI is a software-only Streamlit web application that demonstrates how underground water pipelines can be monitored. Virtual sensors produce incoming flow, outgoing flow, pressure and vibration readings for three pipeline zones. The application calculates water loss, flags unusual readings with demonstration rules, raises alerts, and stores every reading and alert permanently in a SQLite database.

**Important limitation.** All readings are simulated. An alert means the sample data crossed a demonstration threshold. It does not confirm a real underground leak or locate a physical pipe defect. Real deployment would require physical sensors, calibration, field testing and validated thresholds.

---

## 1. Project files

| File | Purpose |
|---|---|
| `app.py` | Main Streamlit application: page navigation, the seven pages, and button actions. |
| `simulator.py` | Virtual sensor simulator: sample zone values, input cleaning, random readings. |
| `detection.py` | Water-loss calculation, demonstration thresholds, detection rules, alert category. |
| `database.py` | SQLite storage: creates tables, saves and loads readings and alerts, saves review status. |
| `alerts.py` | Alert cards, review buttons, alert filters and alert CSV export. |
| `dashboard.py` | Summary cards, zone status cards, tables and Plotly charts. |
| `requirements.txt` | The four Python libraries the project needs. |
| `.streamlit/config.toml` | The blue, white and light-grey colour theme. |
| `aquaguard.db` | The SQLite database. It is created automatically the first time the app runs. |

The `.streamlit` folder starts with a dot. It must stay inside the `AquaGuard_AI` folder for the theme to load.

---

## 2. Installation on Windows

1. **Install Python.** Download it from https://www.python.org/downloads/. On the first installer screen, tick **"Add python.exe to PATH"**, then click **Install Now**.
2. **Install VS Code.** Download it from https://code.visualstudio.com/ and install it with the default options.
3. **Install the Python extension.** In VS Code, open Extensions (`Ctrl + Shift + X`), search for **Python**, and install the extension published by Microsoft.
4. **Open the project.** Extract the ZIP file. In VS Code, choose **File > Open Folder** and select the `AquaGuard_AI` folder.
5. **Open a terminal.** Choose **Terminal > New Terminal**.
6. **Optional: create a virtual environment.** A virtual environment keeps this project's libraries separate from other projects.
   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```
   If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.
7. **Install the libraries.**
   ```powershell
   py -m pip install -r requirements.txt
   ```
   This command installs Streamlit, Pandas, NumPy and Plotly. If `py` is not recognised, replace `py` with `python`.

---

## 3. Running the application locally

```powershell
py -m streamlit run app.py
```

- Streamlit starts a local web server and prints an address, usually `http://localhost:8501`.
- The browser normally opens automatically. If it does not, open that address manually.
- To stop the application, click inside the terminal and press `Ctrl + C`.
- To restart it, run the same command again. All readings and alerts are still there because they are stored in `aquaguard.db`.

On the very first run, the database is empty. The application therefore saves the three sample readings (Zone A, Zone B and Zone C) so that every page has data to show.

---

## 4. Website pages

| Page | What it shows and does |
|---|---|
| Home / Overview | Logo, project description, total zones, normal zones, suspicious zones, total water difference, latest monitoring information, zone status cards, quick navigation buttons. |
| Virtual Sensor Simulator | Zone dropdown, inputs for incoming flow, outgoing flow, pressure and vibration, a live preview of the calculation, and the **Generate Readings**, **Generate Random Readings** and **Reset Readings** buttons. Every generated reading is analysed and saved in SQLite. A protected maintenance section can delete all records after a confirmation tick. |
| Live Monitoring Dashboard | Summary cards, a coloured status card per zone with the last updated time, a table of the latest readings, and four comparison charts (flow, water loss, pressure, vibration) with threshold lines. |
| Leak Detection | The formulas, the demonstration rules, the step-by-step calculation for each zone, the detection status and reasons, and the zones requiring investigation. |
| Alerts and Notifications | Alert counts, suspicious zones, a filter for All, Pending or Reviewed alerts, one card per alert with time, water loss, readings and reasons, and buttons to mark one or all alerts as reviewed. The review status is saved in SQLite. |
| Historical Data and Reports | Stored readings from SQLite, a zone filter, a water-loss trend chart, all readings, suspicious readings, alert history, and CSV downloads for readings, suspicious readings and alerts. |
| About the Project | Purpose, module roles, limitations, thresholds and future enhancements. |

---

## 5. Calculations and detection rules

- Water Difference = Incoming Flow - Outgoing Flow
- Water Loss (%) = ((Incoming Flow - Outgoing Flow) / Incoming Flow) x 100
- If incoming flow is 0, the loss is shown as 0% to avoid division by zero, and the zone is flagged for review.
- If outgoing flow is higher than incoming flow, the loss is shown as 0% and the values are flagged for checking.

Demonstration thresholds (unchanged from the original project):

| Rule | A reading is flagged when |
|---|---|
| Water loss | above 10% |
| Pressure | below 40 on the demo scale |
| Vibration | above 35 on the demo scale |

A reading with no reasons is **Normal**. A reading with one reason is a **Warning**. A reading with two or more reasons is **Critical**. These thresholds are learning examples, not engineering standards.

---

## 6. Database

- The tables `readings` and `alerts` are created automatically with `CREATE TABLE IF NOT EXISTS`, which never removes existing data.
- Every generated reading is inserted into `readings`. A suspicious reading also inserts exactly one row into `alerts`, so page refreshes never create duplicate alerts.
- **Mark as reviewed** updates the `reviewed` column, so the status remains after a restart.
- **Reset Readings** adds the sample readings again as new records. It does not delete history.
- Records are deleted only through **Delete all stored records**, which stays disabled until the confirmation box is ticked.
- To start completely fresh, the application can be stopped and `aquaguard.db` deleted. A new database is created on the next run.

---

## 7. Testing

### Quick self-tests (no website needed)

```powershell
py detection.py
py simulator.py
```

`detection.py` checks the project's sample cases and should print `PASS` four times.

### Sample test cases

| Zone | Incoming | Outgoing | Pressure | Vibration | Expected result |
|---|---|---|---|---|---|
| Zone A | 100 | 98 | 55 | 12 | 2.0% loss, Normal, no alert |
| Zone B | 100 | 70 | 32 | 45 | 30.0% loss, Suspicious (Critical), alert created |
| Zone C | 100 | 99 | 58 | 10 | 1.0% loss, Normal, no alert |
| Any | 0 | 0 | 50 | 10 | 0.0% loss, Suspicious (Warning), no crash |

### Functional checks carried out on this version

An automated test ran `app.py` with stand-in versions of Streamlit and Plotly against a real SQLite database. All 58 checks passed. They covered the following:

- **Pages and buttons:** all seven pages rendered, every button was linked to a working action, and the quick navigation buttons opened the correct pages.
- **Calculations and alerts:** zone selection, manual input, the live preview and saving to SQLite worked. Water loss was correct for the sample cases. Suspicious readings created alerts and normal readings did not.
- **Unusual input:** zero incoming flow, outgoing flow higher than incoming flow, and invalid values (negative, text, out of range) were handled without a crash.
- **Random readings and reset:** random readings worked for one zone and for all zones. Reset kept the earlier history.
- **Alert review:** single and bulk review worked, and the review status stayed saved after a restart.
- **History and exports:** history, the zone filter, the trend chart and all three CSV downloads worked.
- **Restart:** readings, alerts and review status were all present after a full restart with a new session.
- **Deleting records:** the delete button stayed disabled until the confirmation box was ticked.

Visual layout, colours and chart appearance should be checked in a browser after installation.

---

## 8. Common errors and fixes

| Error | Fix |
|---|---|
| `'py' is not recognized` or `'python' is not recognized` | Reinstall Python with "Add python.exe to PATH" ticked, or try the other command (`py` or `python`). |
| `No module named 'streamlit'` (or plotly, pandas, numpy) | Run `py -m pip install -r requirements.txt` in the same terminal, with the virtual environment active if one is used. |
| `File does not exist: app.py` | The terminal is in the wrong folder. Open the `AquaGuard_AI` folder in VS Code and open a new terminal. |
| `database is locked` | Close any other program that has `aquaguard.db` open, such as a database viewer, then refresh the page. |
| Theme colours do not appear | Check that the `.streamlit` folder with `config.toml` is inside `AquaGuard_AI`, then restart the app. |
| `Port 8501 is already in use` | Another copy of the app is running. Close that terminal or press `Ctrl + C` in it. |

---

## 9. Modifications made to the original code

**Bugs fixed**
1. **Alert review not shown until restart (`alerts.py`, `app.py`).** "Mark as reviewed" saved to SQLite, but the page kept showing an old copy of the alerts held in session memory. Alerts are now read from the database on every page view, and the button uses `on_click`, so the change appears immediately.
2. **Database connections never closed (`database.py`).** `with get_connection() as conn` commits but does not close the connection, which can lock the file on Windows. A new `open_db()` helper commits and always closes the connection.
3. **Random-reading message never visible (`app.py`).** The message was erased by an immediate `st.rerun()`. Messages are now stored and shown after the page redraws.
4. **Reset deleted all records (`app.py`).** The reset button called `clear_database()`. **Reset Readings** now saves the sample readings as new records and keeps history. Deletion moved to a separate, confirmation-protected button.
5. **Stale data across sessions (`app.py`).** Latest readings, history and alerts were loaded once per browser session. They are now loaded from SQLite on every page view.
6. **Possible crash if a zone had no saved reading (`app.py`).** Start-up now seeds a sample reading for any zone that is missing, not only when the whole database is empty.
7. **Duplicate cards on the Overview page.** The summary cards appeared twice. Each page now shows them once.
8. **Reasons exported as Python list text in CSV.** Reasons are now joined into readable text.

**Features added**
- A separate **Leak Detection** page with step-by-step calculations, rules and zones requiring investigation.
- The **Home / Overview** page now shows the total water difference, the latest monitoring information and quick navigation.
- The simulator now has the three required buttons in one row, an option to randomise one zone or all zones, random values copied into the inputs, and a live calculation preview.
- Alerts now show a Warning or Critical category, pending or reviewed status, a filter, sensor readings and a "Mark all pending as reviewed" button.
- History now includes a water-loss trend chart, a suspicious-readings view, an alert history view, a zone filter and three CSV exports.
- The interface has a logo banner, styled cards, coloured zone cards, threshold lines on charts and a blue theme in `.streamlit/config.toml`.

**Functions added (existing functions kept)**
- `simulator.py`: `ZONES`, `LIMITS`, `clean_values()`, which safely limits invalid inputs.
- `detection.py`: threshold constants, `calculate_water_loss()`, `get_severity()`. `analyse_reading()` keeps the same rules and results.
- `database.py`: `open_db()`, `load_suspicious_readings()`, `mark_all_alerts_reviewed()`, `count_records()`. `load_alerts()` now also returns the reading's flow, pressure and vibration. `row_to_reading()` now includes the reading id. The table structure is unchanged, so an existing `aquaguard.db` keeps working.
- `dashboard.py`: the dashboard was split into reusable functions for cards, tables and charts. `show_dashboard()` is kept.
- `alerts.py`: `filter_alerts()`, `alerts_csv()`. `show_alerts()` now takes a filter instead of the unused second argument.
- `requirements.txt`: Streamlit minimum raised from 1.32 to 1.50, because newer Streamlit versions replace the `use_container_width` option used in the original code. No new libraries were added.
