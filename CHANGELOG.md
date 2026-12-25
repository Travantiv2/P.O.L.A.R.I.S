# Changelog

All notable development progress and changes to P.O.L.A.R.I.S are documented here.

This project is currently in early development. Version numbers will be introduced when official releases are established.

---

## [Unreleased] - 2026-12-25

### Added
- Added a dedicated SQLite module with the initial normalized organizer schema,
  foreign keys, constraints, indexes, nested transaction support, and clean
  local database path.
- Added relational database foundation tests for schema integrity, rollback,
  foreign-key enforcement, and single active learning timer behavior.
- Added a checklist-to-batch roadmap and explicit clean-cutover decisions.
- Added compact local SQLite collection storage for a clean development database.
- Added a PySide6 deployment configuration for a Windows standalone executable bundle.
- Added focused tests for collection validation and compact SQLite persistence.
- Added local profile and settings services, first-run onboarding, and a
  settings experience backed by individual SQLite values.
- Added a relational activity service with validation, filtering/search,
  lifecycle actions, activity-history recording, a user-facing history view,
  normalized tags, and selectable sorting.
- Added relational project persistence and validation for project status and
  activity/subtask relationships.
- Added relational project editing and confirmed deletion, with deletion blocked
  while activities remain linked and project changes recorded in history.
- Added persisted activity timers with elapsed totals, timer history, enforcement
  of one active timer at a time, and automatic stop on completion or archive.
- Added relational learning subject/course services with validated status,
  progress, archive/restore, history, and linked-record deletion safeguards.
- Added relational learning goals and persisted study-session lifecycle
  operations, including focus/break timing, pause/resume, manual logs,
  reflections, searchable history, and UTC focus summaries.
- Added focused profile/settings, activity, learning, project, and controller tests.

### Changed
- Updated the Windows build staging to include the dedicated database module.
- Moved the new clean-start database to `polaris-organizer.db`; existing development
  database files are not imported.
- Removed sample organizer records so a new profile starts with empty, user-owned data.
- Updated the product direction to combine a capable assistant feel, immersive futuristic interfaces, and game-like progression.
- Updated the README with local data location, executable build instructions, and current development status.
- Replaced the activity page's collection persistence with the activity service,
  and removed activities, preferences, and projects from the generic
  collection API.
- Moved the Learning page's project workflow to the relational project service.
- Replaced the Learning page's generic course collection with relational
  subject/course workflows and removed courses from the collection API.
- Expanded Learning with goal management, resumable study sessions, break
  tracking, manual study logs, session history, and focus summaries.
- Moved the Learning page's subject-management workflow into its Subjects tab
  and display session-history timestamps in the profile's date/time format.
- Updated Insights to read relational activity and course records.
- Replaced raw activity ISO timestamp entry with settings-formatted local
  date/time input that converts through the profile time zone and rejects
  ambiguous or nonexistent daylight-saving times.
- Updated the Windows build staging and deployment configuration for the
  service package and onboarding page. A temporary standalone build launched
  successfully and created an integrity-checked local database; the existing
  bundle was left untouched.

## [Unreleased] - 2026-12-24

### Changed
- Updated the P.O.L.A.R.I.S meaning to **Personal Organizer for Learning, Activities, Routines, and Independent Scheduling**, emphasizing ownership of your time across learning, activities, and routines.
- Organized the QML interface into reusable components and separate page files while retaining the existing navigation and home screen behavior.

### Added
- Established the initial Python application launcher in `main.py`.
- Created the initial QML interface in `qml/Main.qml`.
- Added the application window with an initial dark-themed background.
- Configured the QML engine to load the interface from the project directory.
- Added a check to detect whether the QML interface successfully loads.
- Successfully launched the first working P.O.L.A.R.I.S desktop window.

### Technical Foundation
- Python 3.12.9 configured.
- PySide6 6.12.1 installed.
- Qt Quick and QML introduced as the interface technology.
- Established the relationship between Python, PySide6, and QML.

### Learning and Development
- Introduced Python functions, function definitions, and function calls.
- Practiced parameters and passing user input into functions.
- Began exploring the role of `QObject` in future Python-to-QML communication.

*Note: Python learning exercises are not considered completed application features.*

---

## [Unreleased] - 2026-12-23

### Added
- Established the P.O.L.A.R.I.S project identity and acronym:

  **Personal Operations for Learning, Analysis, Routines & Intelligent Scheduling**

- Established the tagline: **Navigate Your Potential.**
- Created the initial project directory and development environment.
- Created and configured the Python virtual environment.
- Installed PySide6 and verified the installation.
- Established the initial project structure:
  - `main.py`
  - `qml/Main.qml`
  - `requirements.txt`
  - `.gitignore`
  - `README.md`

### Architecture Decisions
- Selected Python as the primary application logic language.
- Selected PySide6 for Python and Qt integration.
- Selected Qt Quick/QML for the graphical interface.
- Selected SQLite for future local data storage.
- Established a local-first approach to user data and application functionality.

### Project Direction
- Established Windows desktop application as the initial target.
- Defined an initial target of supporting computers with 8 GB of RAM.
- Decided to postpone AI integration until the core application is established.
- Established the intention to keep core functionality free from mandatory subscriptions and paid APIs.

---

## Upcoming Development Milestones

- Establish Python-to-QML communication.
- Develop the initial application interface.
- Create the user onboarding and profile experience.
- Establish local SQLite database functionality.
- Develop the main dashboard.
- Introduce task management, goals, routines, and scheduling.
- Implement reminders and notifications.
- Introduce progression, achievements, and analytics.
- Explore optional lightweight local AI integration.

---

**Current Project Status:** Early Development

**Current Milestone:** Application Foundation and Architecture

**Next Milestone:** Python and QML Communication