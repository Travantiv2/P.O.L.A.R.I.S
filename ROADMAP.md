# P.O.L.A.R.I.S. Implementation Roadmap

This roadmap converts `POLARIS_Pre_AI_Development_Master_Checklist.md` into
small implementation batches with explicit completion checks. The product
direction is a calm, capable assistant presence with an immersive science-fiction
interface and encouraging progression. Organizer features must remain useful
without an AI model or internet connection.

## Working rules

- Treat this as a local-first Windows desktop application. Keep core data on the
  user's computer and do not require a cloud account or network access.
- Use the checklist's Core, Recommended, and Later labels to order work, but
  keep Later items in the backlog rather than silently dropping them.
- Finish and verify one coherent batch before marking it complete. Update this
  roadmap, the changelog, and focused automated tests as each batch lands.
- Keep QML focused on presentation. Put validation, business rules, date/time
  calculations, and persistence behind Python services.
- Preserve the existing working tree; do not discard unrelated local changes.
- Keep the standalone Windows app bundle launchable and user data outside the
  install directory.

## Explicit scope decisions

- **Clean cutover, no migrations:** Do not import `state.json`, translate the
  generic collection store, or add a schema migration/compatibility framework.
  The relational database starts empty. Existing files are left untouched and
  are not read by the new application. This supersedes migration-specific
  checklist items, including old-database upgrade tests and migration docs.
  Design the initial schema for the planned organizer features before feature
  data is introduced.
- **AI is a separate phase:** Checklist section 25 is outside the pre-AI
  acceptance bar, but is retained as a post-foundation batch because the request
  is to work through the whole supplied list. Do not start that batch until the
  offline organizer and service APIs pass their acceptance checks.
- **No feature is complete because a page exists:** A batch is complete only
  after real persisted data, validation/error states, focused tests, and its
  user workflow have been verified.

## Batches

| Batch | Checklist coverage | Exit checks |
| --- | --- | --- |
| 0. Product contract and audit | 1, 16, 26, 27 | Page ownership, record vocabulary, cross-feature identity, first-release scope, accessibility expectations, and measurable performance goals are documented. Current gaps and acceptance scenarios are tracked here. |
| 1. SQLite and application foundation | 14.1–14.2 (except migration items), 15.1, 19.3 | A clean launch creates the complete initial normalized schema in the user-data directory; foreign keys, constraints, connection lifecycle, and nested transactions have tests; shutdown closes the connection; no legacy data is read. Domain repositories are added with their feature batches rather than hidden behind a generic data layer. |
| 2. Shared shell, profile, onboarding, and settings | 2, 3, 17 | All seven pages use consistent responsive shell/components and working navigation; first-run profile/preferences can be completed, skipped where optional, revisited, saved, and restored; dark/light themes and keyboard/accessibility essentials are checked. |
| 3. Activities and projects | 6, 13 (activity search), 16 | Activities support validated create/edit/complete/reopen/archive/restore/delete, notes/categories/tags, priorities/dates/duration, filters/sorts, and history; projects/subtasks are included where they fit the first-release model; list and detail UI use services. |
| 4. Learning and study sessions | 5, 13 (learning search), 16 | Subjects/courses/goals and progress persist; sessions start/pause/resume/stop/manual-log/edit/delete accurately; restart/sleep behavior is tested; learning history and totals use saved sessions. |
| 5. Routines and recurrence | 7, 13 (routine search), 16 | Recurrence produces stable dated occurrences; complete/undo/skip/missed states preserve history; daily/weekly status and consistency are computed from occurrence records; recurrence edits do not rewrite history. |
| 6. Scheduling and calendar | 8, 13 (event search), 16 | Day/week/month/agenda navigation and event CRUD work; associated records are not duplicated; overlap checks and resolution are explicit; time zones, midnight, daylight-saving, invalid ranges, recurrence exceptions, and rescheduling history have tests. |
| 7. Goals, milestones, and progression | 9–10, 16 | Goals and milestones support status/progress/history and links to activities/learning; optional XP uses auditable idempotent transactions and never penalizes missed work; achievements persist and progression can be disabled. |
| 8. Reminders and notifications | 12 | Activity/deadline/learning/routine/goal reminders persist, edit/dismiss/snooze/read states work, duplicate delivery is prevented, quiet hours/preferences apply, and pending reminders recover after restart without blocking the UI. |
| 9. Dashboard and global search | 4, 13 | Home summaries, next/upcoming/overdue items, active goals, today's plans, shortcuts, and empty states come from services; global search spans supported records and opens the correct record. |
| 10. Insights and recaps | 11 | Daily/weekly/monthly/custom summaries and planned-vs-actual metrics are tested against hand-calculated fixtures; incomplete data is labeled honestly; weekly recap and exports use saved records. |
| 11. Backups, export, attachments, and privacy | 14.4–14.5, 18 | SQLite backup API produces a restorable backup; restore validates and confirms overwrite; exports are documented; attachments stay outside SQLite with validation; recovery, explicit data deletion, storage disclosure, and privacy-safe logs are covered. |
| 12. Reliability and interaction quality | 2.4, 19 | Centralized safe error reporting/logging, bounded logs, startup failure reporting, short database operations, background work where needed, cancellation/error handling, and safe shutdown are tested; no sensitive record contents leak into logs. |
| 13. Cross-feature and assistant-ready service contracts | 15.2–15.3, 16, 23 | Stable structured Python services can be called without QML; inputs are validated and results/errors are structured; IDs/filters/limits, change signals, retry safety, confirmation boundaries, and cross-page consistency are verified. |
| 14. Automated and manual acceptance | 20, 24 | Focused unit/integration/UI tests cover every core workflow, navigation, forms, invalid data, persistence, conflicts, timers, recurrence, analytics, backup/restore, offline operation, and clean packaged launch. No migration scenarios are included by the cutover decision. |
| 15. Documentation and Windows release | 21–22 | README, changelog, architecture/schema/service/test/backup docs match the code; dependencies and ignore rules are correct; repeatable standalone build starts and reads/writes local data without Python installed; installation/update work is included where selected for release. |
| 16. Assistant integration | 25 | After batch 15, define and implement model boundaries, conversation/context, intent and tool orchestration, permission/confirmation policy, memory, optional voice I/O, and assistant visual states. External providers remain opt-in; organizer services remain independent of AI. |

### Enhancements and later-priority items

These are retained in the batches above even when they are not required to pass
the Core pre-AI bar:

- **Batch 2:** OS-theme following, reduced-motion and animation controls,
  tooltips/confirmation/toast consistency, saved dashboard preferences, text
  scaling, keyboard focus/navigation, and multiple local profiles if needed.
- **Batch 3:** subtasks, duplicate/archive/restore, attachments, tags, start and
  due times, activity dependencies, project templates, saved filters, and
  reschedule tracking.
- **Batch 4:** lesson/module organization, timer reminders, and learning-history
  export.
- **Batch 5:** interval/custom recurrence, multiple daily occurrences,
  quantity/duration targets, intentional skips, streaks, and consistency
  comparisons.
- **Batch 6:** configurable calendar hours/increments, drag/resize, categories,
  locations, recurring-event exceptions, availability gaps, standard calendar
  import/export, and opt-in external calendar providers.
- **Batch 7:** goal steps, progress explanations/history, adjustable goals, and
  optional titles/ranks/cosmetic milestone celebrations.
- **Batch 8:** configurable notification categories/sounds, minimized-app
  behavior, missed-reminder recovery, and optional Windows native notifications.
- **Batch 9:** configurable dashboard widgets, recent records, saved-search
  filters, and SQLite full-text search when collection size warrants it.
- **Batch 10:** yearly/narrative reports, charts, comparison periods, and
  analytics export.
- **Batch 11:** scheduled multi-generation backups, user-selected locations,
  encrypted backups only if justified, local account protection only if
  requested, and attachment recovery/cleanup.
- **Batch 12:** diagnostic-log export, safe cancellation/progress, realistic
  history sizing, startup/memory measurement, and optimization based on
  measurements.
- **Batch 15:** installer, shortcuts, update/uninstall behavior, version and
  publisher metadata, clean-machine testing, and optional code signing.
- **Batch 16:** optional local/cloud model choices, model lifecycle, voice
  transcription/synthesis, listening/thinking/speaking states, and assistant
  performance work.

### Batch dependency path

`0 -> 1 -> 2 -> feature batches (3–8) -> 9 -> 10 -> 13 -> 14 -> 15 -> 16`

Batch 11 depends on batch 1 and can be implemented alongside feature work.
Batch 12 is continuous hardening, but its final exit check depends on the
features it protects.

## Current baseline

- Batch 0 is recorded, including the product direction, measurable exit
  criteria, and explicit no-import/no-migration decision.
- Batch 1 has a normalized initial relational schema, connection lifecycle,
  constraints, indexes, nested transactions, and focused integrity tests.
  A temporary standalone EXE built from current sources launched, created its
  fresh local database, passed SQLite integrity checks, and closed cleanly;
  the existing bundle was preserved.
- Batch 2 has first-run local profile onboarding, profile/time-zone handling,
  appearance and planning settings, reset behavior, and error feedback.
  Shared-shell/accessibility checks and cutover of remaining pages are still
  outstanding.
- Batch 3 has a relational activity service and service-backed Activities
  page with validated CRUD/lifecycle actions, search, filters, duplication,
  accessible history records, normalized tags, selectable sorting, relational
  projects with edit/delete and linked-activity deletion safeguards, and
  subtask links. Actual-time tracking uses one persisted timer at a time and
  records elapsed totals/history. Activity date/time entry is human-readable,
  profile-time-zone-aware, and rejects DST gaps/overlaps.
- Batch 4 core is implemented: subjects, courses, and learning goals use
  relational service/controller flows with validation, progress, history, and
  archive/restore. Study sessions support live focus/break timing, pause/resume,
  restart recovery, manual logs, notes/reflections, guarded edits/deletion,
  searchable history, and UTC-bounded today/week/month/year focus totals.
  Learning history timestamps use the profile's date/time formatting. Course
  and subject deletion is blocked when it would detach linked learning data.
  Lesson/module organization, timer reminders, and learning-history export
  remain enhancements.
- The full Python test suite passes (42 tests). The Learning page QML lint
  completes without errors; QML warnings remain. An isolated offscreen source
  launch stayed running, created a fresh SQLite database, and passed
  `PRAGMA integrity_check`; the existing standalone bundle was not replaced.
- The previous `%LOCALAPPDATA%\\POLARIS\\polaris.db` is untouched and not read.
- The generic collection table/API remains temporary cutover scaffolding for
  routines and events. Activity, preference, project, and learning data have
  been removed from that API; the remaining page cutovers must remove the
  scaffolding entirely.
- The existing standalone bundle was not replaced by the validation build.
  The build-and-launch path is verified, but a release rebuild and clean-machine
  acceptance check remain open.
- `pyside6-qmllint` completes without errors for the updated Learning page,
  but reports QML warnings (including unqualified accesses) that remain to be
  addressed as UI quality work.

## Completion rule

The organizer is not marked ready for AI until batches 0–15 have passed their
exit checks. Batch 16 is a distinct follow-on implementation phase. Any
checklist item explicitly superseded by the no-migration decision must be
reported as intentionally excluded, not reported as completed.
