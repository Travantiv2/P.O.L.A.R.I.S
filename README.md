# P.O.L.A.R.I.S

### Personal Organizer for Learning, Activities, Routines, and Independent Scheduling

**Navigate Your Potential.**

## About

P.O.L.A.R.I.S is a personal desktop application I'm developing with Python and Qt.

P.O.L.A.R.I.S is a personal organizer designed to give you full control over your time by keeping your study goals, daily habits, and day-to-day activities in one place.

The name describes both what you organize and how you manage it:

- **Learning:** Courses, study blocks, and skill-building.
- **Activities:** One-off tasks, projects, and appointments.
- **Routines:** Recurring daily or weekly habits.
- **Independent Scheduling:** Decide how these parts fit into your day, at your own pace and on your own terms.

Like the North Star, P.O.L.A.R.I.S is intended to be a steady point of reference for what you're learning, doing, and building into a routine, helping you plan without feeling scattered.

The idea is to create a place where users can manage their daily tasks, organize their schedules, keep track of personal goals, and monitor their progress over time.

P.O.L.A.R.I.S should feel like a blend of the calm, capable assistant presence of J.A.R.V.I.S./E.D.I.T.H., the immersive futuristic interface style of *Sword Art Online*, and the progression and milestone energy of *Solo Leveling*. The goal is to make planning feel focused, responsive, and rewarding—not like managing another spreadsheet.

Eventually, I'd like to build features such as personal statistics, achievements, experience points, intelligent scheduling, and an assistant that can help users stay organized.

I also want the application to prioritize privacy, with personal information stored locally on the user's computer.

For now, the focus is on building the application one step at a time and getting the fundamentals right.

## Main Goals

Some of the things I plan to work on include:

- **Personal Profile:** A place to manage basic user information and preferences.
- **Task Management:** Create, organize, and complete everyday tasks.
- **Scheduling:** Keep track of commitments and upcoming activities.
- **Goals:** Set personal objectives and monitor progress.
- **Progression:** Introduce experience points, levels, and achievements.
- **Personal Analytics:** Review activity and identify patterns over time.
- **Intelligent Assistance:** Eventually provide useful suggestions based on the user's schedule and progress.
- **Custom Interface:** Build a futuristic desktop experience with realistic generated space environments, animations, transitions, and interactive visual elements.

These features will be introduced gradually as development continues.

## Privacy

One of the main goals is to keep P.O.L.A.R.I.S local to the user's computer.

Personal information should be stored locally rather than sent to a centralized server. I want users to have control over their information and how it is used.

The core application should be usable without requiring paid services, subscriptions, or an internet connection.

## Technologies

The initial development uses:

- **Python:** Application logic and functionality.
- **PySide6:** Python bindings for the Qt framework.
- **Qt Quick / QML:** Desktop interface, layouts, animations, and visual effects.
- **SQLite:** Compact local database for organizer data, stored in the user's application data folder.
- **Git and GitHub:** Version control and project development.

Additional technologies may be introduced as the project grows.

## Project Structure

```text
P.O.L.A.R.I.S/
├── main.py
├── database.py
├── system_controller.py
├── build_windows.ps1
├── pysidedeploy.spec
├── tests/
│   ├── test_activity_service.py
│   ├── test_database.py
│   ├── test_learning_service.py
│   ├── test_project_service.py
│   ├── test_settings_service.py
│   └── test_system_controller.py
├── services/
│   ├── __init__.py
│   ├── activity_service.py
│   ├── learning_service.py
│   ├── project_service.py
│   └── settings_service.py
├── qml/
│   ├── Main.qml
│   ├── components/
│   │   ├── AccentButton.qml
│   │   ├── ActionButton.qml
│   │   ├── AppBackground.qml
│   │   ├── AppFrame.qml
│   │   ├── AppHeader.qml
│   │   ├── CommandBar.qml
│   │   ├── DashboardCard.qml
│   │   ├── HomeShortcut.qml
│   │   ├── MicIcon.qml
│   │   ├── Navigation.qml
│   │   ├── NeonIcon.qml
│   │   ├── PageHeading.qml
│   │   ├── PillTabs.qml
│   │   ├── PolarisButton.qml
│   │   ├── PolarisCommandBar.qml
│   │   ├── PolarisEmblem.qml
│   │   ├── PolarisStar.qml
│   │   ├── ProgressRing.qml
│   │   ├── ShortcutIcon.qml
│   │   ├── StyledComboBox.qml
│   │   └── TabSelector.qml
│   └── pages/
│       ├── ActivitiesPage.qml
│       ├── HomePage.qml
│       ├── InsightsPage.qml
│       ├── LearningPage.qml
│       ├── OnboardingPage.qml
│       ├── RoutinesPage.qml
│       ├── SchedulingPage.qml
│       └── SettingsPage.qml
├── README.md
├── CHANGELOG.md
├── ROADMAP.md
└── requirements.txt
```

`main.py` starts the Qt application and loads the main QML window. `database.py` owns the initial relational SQLite schema, connection settings, and transaction boundary. `services/` contains typed profile/settings, project, activity, and learning services exposed through `system_controller.py`. The generic collection store remains only for routines and events that have not yet been cut over; activities, preferences, projects, subjects, and courses use relational services. On Windows, the clean-start database is stored at `%LOCALAPPDATA%\POLARIS\polaris-organizer.db`; previous development databases are neither read nor imported, and no migration path is provided. The QML components contain reusable interface elements, while each page has its own file.

## Running and building for Windows

For development, install the dependencies and run the Python entry point:

```powershell
python -m pip install -r requirements.txt
python main.py
```

To build a Windows executable with the QML files and assets bundled, run this from the project root in the configured Python environment:

```powershell
.\build_windows.ps1
```

The runnable app bundle is written to `dist\P.O.L.A.R.I.S.dist\P.O.L.A.R.I.S.exe`. Keep the `.dist` folder together when moving or sharing the app, since it contains the executable's Qt runtime and bundled resources. The build script stages only app source and assets, keeping the development virtual environment out of the bundle. User data is stored separately from the executable, so rebuilding or moving the app does not overwrite the database.

## Development Plan

I'm keeping the initial version simple and expanding it as I learn more.

- [x] Set up the Python development environment.
- [x] Install and configure PySide6.
- [x] Create the initial QML interface file.
- [x] Connect Python to the QML engine.
- [x] Build and launch the first desktop application window.
- [x] Establish communication between Python and QML.
- [x] Develop the introductory screen.
- [x] Add a basic user onboarding process.
- [x] Create the primary application pages and dashboard shell.
- [x] Add local SQLite persistence for current application data.
- [x] Configure Windows executable packaging.
- [ ] Implement complete task, schedule, and learning workflows.
- [ ] Introduce scheduling and goal tracking.
- [ ] Expand into progression and analytics.
- [ ] Explore intelligent assistance.

This list will change as the project develops.

## Current Status

**Development Stage:** Local-first foundation and organizer workflow cutover

Implemented and verified so far:

- Fresh local SQLite database with the initial relational schema, transaction
  handling, integrity checks, and no import or migration of prior data.
- First-run local profile onboarding, profile/time-zone handling, appearance
  preferences, and settings reset.
- Activity service and page backed by individual relational records, with
  create/edit, completion, archive/restore, duplicate, delete, filtering, and
  search workflows, tag editing/search, sorting, and activity history.
- Relational project records and activity-to-project/subtask links with
  same-project validation, cycle/deletion safeguards, project editing, and
  confirmed deletion that refuses projects with linked activities.
- Per-activity actual-time totals with one persisted active timer at a time,
  timer history, live elapsed display, and automatic timer stop on completion
  or archive.
- Human-readable activity date/time entry in the selected date/time format and
  profile time zone. Dates persist as UTC, and ambiguous or nonexistent
  daylight-saving transition times are rejected with an actionable error.
- Relational learning subjects, courses, and goals with validation,
  status/progress, archive/restore, history, and linked-record safeguards.
- Persisted learning sessions with focus/break timing, pause/resume and restart
  recovery, manual study logs, notes/reflections, searchable history, and
  UTC-based today/week/month/year focus totals.
- Focused Python tests and an offscreen QML startup smoke test.

The checklist is being completed in batches tracked in [ROADMAP.md](ROADMAP.md).
By strict batch count, 3 of 17 roadmap batches are complete (about 18% by
batch count; not a checklist-checkbox completion percentage). Batch 4's core
learning workflows are complete; lesson/module organization, timer reminders,
and learning-history export remain enhancements. The generic collection store
is now limited to routines and events pending their cutover. The source app
launched offscreen against an isolated data directory and created an
integrity-checked SQLite database. The existing standalone EXE bundle was
deliberately left untouched and must be refreshed for release.

I'm using this project to improve my Python skills and learn more about desktop application development, QML, software design, and working with databases.

More features will be added over time.

---

**P.O.L.A.R.I.S — Navigate Your Potential.**