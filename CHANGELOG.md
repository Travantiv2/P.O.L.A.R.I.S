# Changelog

All notable development progress and changes to P.O.L.A.R.I.S. are documented here.

This project is currently in early development. Version numbers will be introduced when official releases are established.

---

## [Unreleased] - 2026-12-24

### Changed
- Updated the P.O.L.A.R.I.S. meaning to **Personal Organizer for Learning, Activities, Routines, and Independent Scheduling**, emphasizing ownership of your time across learning, activities, and routines.
- Organized the QML interface into reusable components and separate page files while retaining the existing navigation and home screen behavior.

### Added
- Established the initial Python application launcher in `main.py`.
- Created the initial QML interface in `qml/Main.qml`.
- Added the application window with an initial dark-themed background.
- Configured the QML engine to load the interface from the project directory.
- Added a check to detect whether the QML interface successfully loads.
- Successfully launched the first working P.O.L.A.R.I.S. desktop window.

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
- Established the P.O.L.A.R.I.S. project identity and acronym:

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