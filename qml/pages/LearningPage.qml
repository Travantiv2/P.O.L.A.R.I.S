import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Learning hub for courses, projects, and progress.
Item {
    id: root

    property color accentColor: "#7547E8"
    property bool lightTheme: false
    property string selectedTab: "Overview"
    property string feedback: ""
    property bool feedbackError: false
    property string learningSearchText: ""
    property string editingCourseId: ""
    property string editingCourseStatus: "not_started"
    property int editingCourseProgress: 0
    property string editingGoalId: ""
    property string editingGoalStatus: "active"
    property int editingGoalProgress: 0
    property string editingSessionId: ""
    property bool editingSessionManual: false
    property string editingProjectId: ""
    property string editingSubjectId: ""
    property string selectedSubjectId: ""
    property var activeSubjectNames: []
    property var activeCourseNames: []
    property var activeGoalNames: []
    property var activeSession: null
    property var learningSummary: ({})
    property double clockTick: Date.now()

    ListModel { id: courseModel }
    ListModel { id: activeCourseModel }
    ListModel { id: goalModel }
    ListModel { id: activeGoalModel }
    ListModel { id: sessionModel }
    ListModel { id: projectModel }
    ListModel { id: subjectModel }
    ListModel { id: activeSubjectModel }

    function loadLearningRecords() {
        var savedSubjects = systemController.list_learning_subjects(true)
        var savedCourses = systemController.list_courses()
        var savedGoals = systemController.list_learning_goals(true)
        var savedSessions = systemController.list_learning_sessions(100)
        var savedActiveSession = systemController.get_active_learning_session()
        var savedSummary = systemController.get_learning_summary()
        if (savedSubjects.length === 0 || savedCourses.length === 0
                || savedGoals.length === 0 || savedSessions.length === 0
                || savedActiveSession.length === 0 || savedSummary.length === 0)
            return

        var selectedId = selectedSubjectId
        var subjects = JSON.parse(savedSubjects)
        var courses = JSON.parse(savedCourses)
        var goals = JSON.parse(savedGoals)
        var sessions = JSON.parse(savedSessions)
        subjectModel.clear()
        activeSubjectModel.clear()
        activeCourseModel.clear()
        goalModel.clear()
        activeGoalModel.clear()
        sessionModel.clear()
        var activeNames = []
        for (var i = 0; i < subjects.length; ++i) {
            var subject = {
                recordId: String(subjects[i].id),
                name: String(subjects[i].name),
                description: String(subjects[i].description),
                status: String(subjects[i].status),
                courseCount: Number(subjects[i].course_count)
            }
            subjectModel.append(subject)
            if (subject.status === "active") {
                activeSubjectModel.append(subject)
                activeNames.push(subject.name)
            }
        }
        activeSubjectNames = activeNames

        var selectedIndex = -1
        for (var j = 0; j < activeSubjectModel.count; ++j) {
            if (activeSubjectModel.get(j).recordId === selectedId)
                selectedIndex = j
        }
        if (selectedIndex < 0 && activeSubjectModel.count > 0)
            selectedIndex = 0
        selectedSubjectId = selectedIndex < 0
                ? "" : activeSubjectModel.get(selectedIndex).recordId
        subjectPicker.currentIndex = selectedIndex

        courseModel.clear()
        var courseNames = []
        for (var k = 0; k < courses.length; ++k) {
            var course = {
                recordId: String(courses[k].id),
                subjectId: String(courses[k].subject_id),
                subjectName: String(courses[k].subject_name),
                title: String(courses[k].title),
                description: String(courses[k].description),
                resourceUrl: String(courses[k].resource_url),
                status: String(courses[k].status),
                progress: Number(courses[k].progress_percent)
            }
            courseModel.append(course)
            let parentIsActive = false
            for (let p = 0; p < activeSubjectModel.count; ++p) {
                if (activeSubjectModel.get(p).recordId === course.subjectId)
                    parentIsActive = true
            }
            if (course.status !== "archived" && parentIsActive) {
                activeCourseModel.append(course)
                courseNames.push(course.title)
            }
        }
        activeCourseNames = courseNames

        var goalNames = []
        for (var m = 0; m < goals.length; ++m) {
            var goal = {
                recordId: String(goals[m].id),
                subjectId: String(goals[m].subject_id || ""),
                subjectName: String(goals[m].subject_name || ""),
                courseId: String(goals[m].course_id || ""),
                courseTitle: String(goals[m].course_title || ""),
                title: String(goals[m].title),
                description: String(goals[m].description),
                status: String(goals[m].status),
                priority: String(goals[m].priority),
                targetDate: String(goals[m].target_date || ""),
                progress: Number(goals[m].progress_percent)
            }
            goalModel.append(goal)
            if (goal.status !== "archived") {
                activeGoalModel.append(goal)
                goalNames.push(goal.title)
            }
        }
        activeGoalNames = goalNames

        for (var n = 0; n < sessions.length; ++n) {
            sessionModel.append({
                recordId: String(sessions[n].id),
                title: String(sessions[n].course_title || sessions[n].goal_title
                               || sessions[n].subject_name || "Independent study"),
                courseTitle: String(sessions[n].course_title || ""),
                goalTitle: String(sessions[n].goal_title || ""),
                status: String(sessions[n].status),
                startedAt: String(sessions[n].started_at_utc),
                elapsedSeconds: Number(sessions[n].elapsed_seconds),
                notes: String(sessions[n].notes),
                reflection: String(sessions[n].reflection),
                manualLog: Boolean(sessions[n].is_manual_log)
            })
        }
        activeSession = JSON.parse(savedActiveSession)
        learningSummary = JSON.parse(savedSummary)
        clockTick = Date.now()
    }

    Dialog {
        id: deleteCourseConfirmation
        property string courseId: ""
        property string courseTitle: ""
        anchors.centerIn: Overlay.overlay
        width: 420
        modal: true
        title: "Delete Course?"
        standardButtons: Dialog.Yes | Dialog.No
        contentItem: Text {
            text: "Delete \"" + deleteCourseConfirmation.courseTitle
                  + "\"? Courses with lessons, goals, or study sessions must be archived."
            color: "#DCE4FF"
            wrapMode: Text.Wrap
            width: 360
        }
        onAccepted: {
            if (systemController.delete_course(courseId)) {
                root.feedback = "Course deleted."
                root.feedbackError = false
            }
        }
    }

    Dialog {
        id: deleteSubjectConfirmation
        property string subjectId: ""
        property string subjectName: ""
        anchors.centerIn: Overlay.overlay
        width: 420
        modal: true
        title: "Delete Subject?"
        standardButtons: Dialog.Yes | Dialog.No
        contentItem: Text {
            text: "Delete \"" + deleteSubjectConfirmation.subjectName
                  + "\"? Subjects with linked learning records must be archived."
            color: "#DCE4FF"
            wrapMode: Text.Wrap
            width: 360
        }
        onAccepted: {
            if (systemController.delete_learning_subject(subjectId)) {
                if (root.editingSubjectId === subjectId)
                    root.cancelSubjectEdit()
                root.feedback = "Subject deleted."
                root.feedbackError = false
            }
        }
    }

    Dialog {
        id: deleteGoalConfirmation
        property string goalId: ""
        property string goalTitle: ""
        anchors.centerIn: Overlay.overlay
        width: 420
        modal: true
        title: "Delete Learning Goal?"
        standardButtons: Dialog.Yes | Dialog.No
        contentItem: Text {
            text: "Delete \"" + deleteGoalConfirmation.goalTitle
                  + "\"? Goals linked to study history must be archived."
            color: "#DCE4FF"
            wrapMode: Text.Wrap
            width: 360
        }
        onAccepted: {
            if (systemController.delete_learning_goal(goalId)) {
                if (root.editingGoalId === goalId)
                    root.cancelGoalEdit()
                root.feedback = "Learning goal deleted."
                root.feedbackError = false
            }
        }
    }

    Dialog {
        id: deleteSessionConfirmation
        property string sessionId: ""
        property string sessionTitle: ""
        anchors.centerIn: Overlay.overlay
        width: 420
        modal: true
        title: "Delete Study Record?"
        standardButtons: Dialog.Yes | Dialog.No
        contentItem: Text {
            text: "Delete this \"" + deleteSessionConfirmation.sessionTitle
                  + "\" study record and its time segments?"
            color: "#DCE4FF"
            wrapMode: Text.Wrap
            width: 360
        }
        onAccepted: {
            if (systemController.delete_learning_session(sessionId)) {
                root.feedback = "Study record deleted."
                root.feedbackError = false
            }
        }
    }

    Dialog {
        id: editSessionDialog
        anchors.centerIn: Overlay.overlay
        width: 520
        modal: true
        title: "Edit Study Notes"
        standardButtons: Dialog.Save | Dialog.Cancel
        contentItem: ColumnLayout {
            spacing: 8
            TextArea {
                id: sessionNotesEdit
                Layout.fillWidth: true
                Layout.preferredHeight: 100
                placeholderText: "Session notes"
                color: "#E7EBFF"
                wrapMode: TextArea.Wrap
            }
            TextField {
                id: sessionDurationEdit
                Layout.fillWidth: true
                visible: root.editingSessionManual
                placeholderText: "Duration in minutes"
                validator: IntValidator { bottom: 1; top: 1440 }
                color: "#E7EBFF"
                background: Rectangle {
                    radius: 7
                    color: "#080D21"
                    border.color: "#29376B"
                }
            }
            TextArea {
                id: sessionReflectionEdit
                Layout.fillWidth: true
                Layout.preferredHeight: 100
                placeholderText: "Reflection"
                color: "#E7EBFF"
                wrapMode: TextArea.Wrap
            }
        }
        onAccepted: {
            var saved = root.editingSessionManual
                    ? systemController.update_manual_learning_session(
                          root.editingSessionId, sessionNotesEdit.text.trim(),
                          sessionReflectionEdit.text.trim(),
                          Number(sessionDurationEdit.text))
                    : systemController.update_learning_session(
                          root.editingSessionId, sessionNotesEdit.text.trim(),
                          sessionReflectionEdit.text.trim())
            if (saved) {
                root.editingSessionId = ""
                root.editingSessionManual = false
                root.feedback = "Study notes updated."
                root.feedbackError = false
            }
        }
    }

    Dialog {
        id: sessionHistoryDialog
        anchors.centerIn: Overlay.overlay
        width: 520
        height: 360
        modal: true
        title: "Study Session History"
        standardButtons: Dialog.Close
        contentItem: TextArea {
            id: sessionHistoryText
            readOnly: true
            color: "#DCE4FF"
            wrapMode: TextArea.Wrap
        }
    }

    function loadProjects() {
        var serialized = systemController.list_projects()
        if (serialized.length === 0)
            return
        var saved = JSON.parse(serialized)
        projectModel.clear()
        for (var i = 0; i < saved.length; ++i)
            projectModel.append({
                recordId: String(saved[i].id),
                title: String(saved[i].title),
                description: String(saved[i].description),
                activityCount: Number(saved[i].activity_count),
                completed: saved[i].status === "completed"
            })
    }

    function completedCourses() {
        var completed = 0
        for (var i = 0; i < courseModel.count; ++i) {
            if (courseModel.get(i).status === "completed")
                completed++
        }
        return completed
    }

    function overallProgress() {
        if (courseModel.count === 0)
            return 0
        var total = 0
        for (var i = 0; i < courseModel.count; ++i)
            total += courseModel.get(i).progress
        return total / courseModel.count
    }

    function matchesLearningSearch(value) {
        return value.toLowerCase().indexOf(learningSearchText.trim().toLowerCase()) >= 0
    }

    function isActiveLearningSubject(subjectId) {
        for (let i = 0; i < activeSubjectModel.count; ++i) {
            if (activeSubjectModel.get(i).recordId === subjectId)
                return true
        }
        return false
    }

    function formatDuration(seconds) {
        var minutes = Math.floor(Math.max(0, seconds) / 60)
        var hours = Math.floor(minutes / 60)
        var remainder = minutes % 60
        return hours > 0 ? hours + "h " + remainder + "m" : minutes + "m"
    }

    function currentFocusSeconds() {
        if (activeSession === null)
            return 0
        var total = Number(activeSession.elapsed_seconds)
        if (activeSession.active_segment_type === "focus") {
            var startedAt = Date.parse(activeSession.active_segment_started_at_utc)
            if (!isNaN(startedAt))
                total += Math.floor(Math.max(0, clockTick - startedAt) / 1000)
        }
        return total
    }

    function goalStatusIndex(status) {
        if (status === "paused")
            return 1
        if (status === "completed")
            return 2
        if (status === "archived")
            return 3
        return 0
    }

    function goalStatusValue(index) {
        return ["active", "paused", "completed", "archived"][index]
    }

    function saveGoal() {
        var title = goalName.text.trim()
        if (title.length === 0) {
            feedback = "Enter a learning goal first."
            feedbackError = true
            return
        }
        var subjectId = goalSubjectPicker.currentIndex > 0
                ? activeSubjectModel.get(goalSubjectPicker.currentIndex - 1).recordId : ""
        var courseId = goalCoursePicker.currentIndex > 0
                ? activeCourseModel.get(goalCoursePicker.currentIndex - 1).recordId : ""
        var wasEditing = editingGoalId.length > 0
        var saved
        if (wasEditing) {
            saved = systemController.update_learning_goal(
                        editingGoalId, title, goalDescription.text.trim(),
                        subjectId, courseId, goalPriority.currentText,
                        goalTargetDate.text.trim(), editingGoalStatus,
                        editingGoalProgress)
        } else {
            var goalId = systemController.create_learning_goal(
                        title, goalDescription.text.trim(), subjectId, courseId,
                        goalPriority.currentText, goalTargetDate.text.trim())
            saved = goalId.length > 0
        }
        if (!saved)
            return
        editingGoalId = ""
        goalName.clear()
        goalDescription.clear()
        goalTargetDate.clear()
        feedback = wasEditing ? "Learning goal updated." : "Learning goal added."
        feedbackError = false
    }

    function editGoal(goalId) {
        for (var i = 0; i < goalModel.count; ++i) {
            var goal = goalModel.get(i)
            if (goal.recordId !== goalId)
                continue
            if (goal.status === "archived") {
                feedback = "Restore this goal before editing it."
                feedbackError = true
                return
            }
            editingGoalId = goalId
            editingGoalStatus = goal.status
            editingGoalProgress = goal.progress
            goalName.text = goal.title
            goalDescription.text = goal.description
            goalTargetDate.text = goal.targetDate
            goalPriority.currentIndex = ["low", "normal", "high", "urgent"].indexOf(
                        goal.priority)
            goalSubjectPicker.currentIndex = 0
            for (var j = 0; j < activeSubjectModel.count; ++j) {
                if (activeSubjectModel.get(j).recordId === goal.subjectId)
                    goalSubjectPicker.currentIndex = j + 1
            }
            goalCoursePicker.currentIndex = 0
            for (var k = 0; k < activeCourseModel.count; ++k) {
                if (activeCourseModel.get(k).recordId === goal.courseId)
                    goalCoursePicker.currentIndex = k + 1
            }
            return
        }
    }

    function cancelGoalEdit() {
        editingGoalId = ""
        goalName.clear()
        goalDescription.clear()
        goalTargetDate.clear()
    }

    function startStudySession() {
        var courseId = sessionCoursePicker.currentIndex > 0
                ? activeCourseModel.get(sessionCoursePicker.currentIndex - 1).recordId : ""
        var goalId = sessionGoalPicker.currentIndex > 0
                ? activeGoalModel.get(sessionGoalPicker.currentIndex - 1).recordId : ""
        var sessionId = systemController.start_learning_session(
                    "", courseId, goalId, sessionNotes.text.trim())
        if (sessionId.length > 0) {
            sessionNotes.clear()
            feedback = "Study session started."
            feedbackError = false
        }
    }

    function logManualSession() {
        var courseId = manualCoursePicker.currentIndex > 0
                ? activeCourseModel.get(manualCoursePicker.currentIndex - 1).recordId : ""
        var goalId = manualGoalPicker.currentIndex > 0
                ? activeGoalModel.get(manualGoalPicker.currentIndex - 1).recordId : ""
        var sessionId = systemController.log_learning_session(
                    Number(manualDuration.text), "", courseId, goalId,
                    manualNotes.text.trim(), manualReflection.text.trim())
        if (sessionId.length > 0) {
            manualDuration.clear()
            manualNotes.clear()
            manualReflection.clear()
            feedback = "Study time logged."
            feedbackError = false
        }
    }

    function editSession(sessionId) {
        for (var i = 0; i < sessionModel.count; ++i) {
            var session = sessionModel.get(i)
            if (session.recordId !== sessionId)
                continue
            if (session.status === "running") {
                feedback = "Pause or stop the running session before editing it."
                feedbackError = true
                return
            }
            editingSessionId = sessionId
            editingSessionManual = session.manualLog
            sessionNotesEdit.text = session.notes
            sessionReflectionEdit.text = session.reflection
            sessionDurationEdit.text = String(Math.max(
                                                  1, Math.ceil(session.elapsedSeconds / 60)))
            editSessionDialog.open()
            return
        }
    }

    function showSessionHistory(sessionId) {
        var serialized = systemController.list_learning_session_history(sessionId)
        if (serialized.length === 0)
            return
        sessionHistoryText.text = JSON.stringify(JSON.parse(serialized), null, 2)
        sessionHistoryDialog.open()
    }

    function requestGoalDelete(goalId, title) {
        deleteGoalConfirmation.goalId = goalId
        deleteGoalConfirmation.goalTitle = title
        deleteGoalConfirmation.open()
    }

    function requestSessionDelete(sessionId, title) {
        deleteSessionConfirmation.sessionId = sessionId
        deleteSessionConfirmation.sessionTitle = title
        deleteSessionConfirmation.open()
    }

    function addCourse() {
        var title = courseName.text.trim()
        if (title.length === 0) {
            feedback = "Enter a course name first."
            feedbackError = true
            return
        }
        if (selectedSubjectId.length === 0) {
            feedback = "Create or select an active subject first."
            feedbackError = true
            return
        }
        var wasEditing = editingCourseId.length > 0
        var saved
        if (wasEditing) {
            saved = systemController.update_course(
                        editingCourseId, selectedSubjectId, title,
                        courseDescription.text.trim(), courseResource.text.trim(),
                        editingCourseStatus, editingCourseProgress)
        } else {
            var courseId = systemController.create_course(
                        selectedSubjectId, title, courseDescription.text.trim(),
                        courseResource.text.trim())
            saved = courseId.length > 0
        }
        if (!saved)
            return
        editingCourseId = ""
        courseName.clear()
        courseDescription.clear()
        courseResource.clear()
        feedback = wasEditing ? "Course updated." : "Course added."
        feedbackError = false
        loadLearningRecords()
    }

    function editCourse(courseId) {
        for (var i = 0; i < courseModel.count; ++i) {
            var course = courseModel.get(i)
            if (course.recordId !== courseId)
                continue
            var subjectIndex = -1
            for (var j = 0; j < activeSubjectModel.count; ++j) {
                if (activeSubjectModel.get(j).recordId === course.subjectId)
                    subjectIndex = j
            }
            if (subjectIndex < 0) {
                feedback = "Restore the course's subject before editing it."
                feedbackError = true
                return
            }
            editingCourseId = courseId
            editingCourseStatus = course.status
            editingCourseProgress = course.progress
            selectedSubjectId = course.subjectId
            subjectPicker.currentIndex = subjectIndex
            courseName.text = course.title
            courseDescription.text = course.description
            courseResource.text = course.resourceUrl
            return
        }
    }

    function cancelCourseEdit() {
        editingCourseId = ""
        courseName.clear()
        courseDescription.clear()
        courseResource.clear()
    }

    function saveSubject() {
        var name = subjectName.text.trim()
        if (name.length === 0) {
            feedback = "Enter a subject name first."
            feedbackError = true
            return
        }
        var wasEditing = editingSubjectId.length > 0
        var createdSubjectId = ""
        var saved
        if (wasEditing) {
            saved = systemController.update_learning_subject(
                        editingSubjectId, name, subjectDescription.text.trim())
        } else {
            createdSubjectId = systemController.create_learning_subject(
                        name, subjectDescription.text.trim())
            saved = createdSubjectId.length > 0
        }
        if (!saved)
            return
        editingSubjectId = ""
        subjectName.clear()
        subjectDescription.clear()
        feedback = wasEditing ? "Subject updated." : "Subject added."
        feedbackError = false
        if (createdSubjectId.length > 0)
            selectedSubjectId = createdSubjectId
        loadLearningRecords()
    }

    function saveCourseProgress(courseId, subjectId, title, description,
                                resourceUrl, status, progress) {
        var saved = systemController.update_course(
                    courseId, subjectId, title, description, resourceUrl,
                    status, progress)
        if (!saved) {
            root.loadLearningRecords()
        } else if (editingCourseId === courseId) {
            editingCourseProgress = status === "completed" ? 100 : progress
        }
    }

    function editSubject(subjectId) {
        for (var i = 0; i < subjectModel.count; ++i) {
            var subject = subjectModel.get(i)
            if (subject.recordId !== subjectId)
                continue
            editingSubjectId = subjectId
            subjectName.text = subject.name
            subjectDescription.text = subject.description
            return
        }
    }

    function cancelSubjectEdit() {
        editingSubjectId = ""
        subjectName.clear()
        subjectDescription.clear()
    }

    function requestSubjectDelete(subjectId, name) {
        deleteSubjectConfirmation.subjectId = subjectId
        deleteSubjectConfirmation.subjectName = name
        deleteSubjectConfirmation.open()
    }

    function requestCourseDelete(courseId, title) {
        deleteCourseConfirmation.courseId = courseId
        deleteCourseConfirmation.courseTitle = title
        deleteCourseConfirmation.open()
    }

    function statusIndex(status) {
        if (status === "in_progress")
            return 1
        if (status === "paused")
            return 2
        if (status === "completed")
            return 3
        if (status === "archived")
            return 4
        return 0
    }

    function statusValue(index) {
        return ["not_started", "in_progress", "paused", "completed", "archived"][index]
    }

    function saveProject() {
        var title = projectName.text.trim()
        if (title.length === 0) {
            feedback = "Enter a project name first."
            feedbackError = true
            return
        }
        var wasEditing = editingProjectId.length > 0
        var saved = wasEditing
                ? systemController.update_project(
                      editingProjectId, title, projectDescription.text.trim())
                : systemController.create_project(
                      title, projectDescription.text.trim()).length > 0
        if (!saved)
            return
        editingProjectId = ""
        projectName.clear()
        projectDescription.clear()
        feedback = wasEditing ? "Project updated." : "Project added."
        feedbackError = false
    }

    function editProject(projectId) {
        for (var i = 0; i < projectModel.count; ++i) {
            var project = projectModel.get(i)
            if (project.recordId !== projectId)
                continue
            editingProjectId = projectId
            projectName.text = project.title
            projectDescription.text = project.description
            return
        }
    }

    function cancelProjectEdit() {
        editingProjectId = ""
        projectName.clear()
        projectDescription.clear()
    }

    function requestProjectDelete(projectId, title) {
        deleteProjectConfirmation.projectId = projectId
        deleteProjectConfirmation.projectTitle = title
        deleteProjectConfirmation.open()
    }

    Component.onCompleted: {
        loadLearningRecords()
        loadProjects()
    }

    Connections {
        target: systemController
        function onLearningChanged() {
            root.loadLearningRecords()
        }
        function onProjectsChanged() {
            root.loadProjects()
        }
        function onOperationFailed(message) {
            root.feedback = message
            root.feedbackError = true
        }
    }

    Timer {
        interval: 1000
        repeat: true
        running: root.activeSession !== null
        onTriggered: root.clockTick = Date.now()
    }

    Dialog {
        id: deleteProjectConfirmation
        property string projectId: ""
        property string projectTitle: ""
        anchors.centerIn: Overlay.overlay
        width: 420
        modal: true
        title: "Delete Project?"
        standardButtons: Dialog.Yes | Dialog.No
        contentItem: Text {
            text: "Delete \"" + deleteProjectConfirmation.projectTitle
                  + "\"? Projects with linked activities cannot be deleted."
            color: "#DCE4FF"
            wrapMode: Text.Wrap
            width: 360
        }
        onAccepted: {
            if (systemController.delete_project(projectId)) {
                if (root.editingProjectId === projectId)
                    root.cancelProjectEdit()
                root.feedback = "Project deleted."
                root.feedbackError = false
            }
        }
    }

    // Page title, section tabs, and their matching content.
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 10

        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 76
            spacing: 5

            PageHeading {
                iconName: "learning"
                title: "Learning Hub"
                subtitle: "Build your skills. Reach higher."
                accentColor: root.accentColor
                lightTheme: root.lightTheme
            }

            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }

                PillTabs {
                    tabs: ["Overview", "Courses", "Goals", "Study", "Subjects",
                           "Projects", "Progress"]
                    currentTab: root.selectedTab
                    accentColor: root.accentColor
                    onSelected: function(tab) {
                        root.selectedTab = tab
                    }
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex:
                root.selectedTab === "Overview" ? 0 :
                root.selectedTab === "Courses" ? 1 :
                root.selectedTab === "Goals" ? 2 :
                root.selectedTab === "Study" ? 3 :
                root.selectedTab === "Subjects" ? 4 :
                root.selectedTab === "Projects" ? 5 : 6

            // Overview and quick actions.
            Item {
                RowLayout {
                    anchors.fill: parent
                    spacing: 12

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        title: "Your Progress"

                        RowLayout {
                            anchors.fill: parent
                            spacing: 18

                            ProgressRing {
                                value: root.overallProgress()
                                accentColor: root.accentColor
                                lightTheme: root.lightTheme
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 9

                                Text {
                                    text: "Course checklist"
                                    color: "#DFE6FF"
                                    font.family: "Arial"
                                    font.pixelSize: 12
                                    font.bold: true
                                }

                                Repeater {
                                    model: courseModel
                                    delegate: RowLayout {
                                        required property string title
                                        required property string status
                                        spacing: 6
                                        Text {
                                            text: status === "completed" ? "●" : "○"
                                            color: status === "completed" ? "#4AC6F0" : "#7D89AC"
                                            font.pixelSize: 11
                                        }
                                        Text {
                                            text: title
                                            color: "#AEB8D8"
                                            font.family: "Arial"
                                            font.pixelSize: 10
                                            elide: Text.ElideRight
                                            Layout.fillWidth: true
                                        }
                                    }
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        title: "Quick Actions"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 8

                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: "Continue Learning"
                                accentColor: root.accentColor
                                onClicked: root.selectedTab = "Courses"
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                outlined: true
                                text: "Browse Courses"
                                accentColor: root.accentColor
                                onClicked: root.selectedTab = "Courses"
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                outlined: true
                                text: "Start Study Session"
                                accentColor: root.accentColor
                                onClicked: root.selectedTab = "Study"
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                outlined: true
                                text: "View Projects"
                                accentColor: root.accentColor
                                onClicked: root.selectedTab = "Projects"
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                outlined: true
                                text: "Track Progress"
                                accentColor: root.accentColor
                                onClicked: root.selectedTab = "Progress"
                            }
                            Item { Layout.fillHeight: true }
                        }
                    }
                }
            }

            // Relational course list and course creation form.
            Item {
                RowLayout {
                    anchors.fill: parent
                    spacing: 12

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 2
                        title: "My Courses"

                        ListView {
                            id: courseList
                            anchors.fill: parent
                            model: courseModel
                            clip: true
                            spacing: 4
                            header: TextField {
                                width: courseList.width
                                placeholderText: "Search courses"
                                text: root.learningSearchText
                                onTextChanged: root.learningSearchText = text
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }

                            delegate: RowLayout {
                                required property int index
                                required property string recordId
                                required property string subjectId
                                required property string subjectName
                                required property string title
                                required property string description
                                required property string resourceUrl
                                required property string status
                                required property int progress
                                width: courseList.width
                                visible: root.matchesLearningSearch(
                                             title + " " + subjectName + " " + description)
                                height: visible ? 76 : 0
                                spacing: 8

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text {
                                        text: title + " · " + subjectName
                                        color: "#E1E7FF"
                                        font.family: "Arial"
                                        font.pixelSize: 11
                                    }
                                    Text {
                                        text: progress + "% complete"
                                        color: "#9EABD0"
                                        font.family: "Arial"
                                        font.pixelSize: 9
                                    }
                                    Rectangle {
                                        Layout.fillWidth: true
                                        height: 4
                                        radius: 2
                                        color: "#1C274C"
                                        Rectangle {
                                            width: parent.width * progress / 100
                                            height: parent.height
                                            radius: 2
                                            color: root.accentColor
                                        }
                                    }
                                }

                                StyledComboBox {
                                    id: courseStatus
                                    Layout.preferredWidth: 112
                                    Accessible.name: "Course status"
                                    enabled: root.isActiveLearningSubject(subjectId)
                                    model: ["Not started", "In progress", "Paused",
                                            "Completed", "Archived"]
                                    currentIndex: root.statusIndex(status)
                                    onActivated: {
                                        var nextStatus = root.statusValue(currentIndex)
                                        if (!systemController.set_course_status(
                                                    recordId, nextStatus)) {
                                            root.loadLearningRecords()
                                        } else if (root.editingCourseId === recordId) {
                                            root.editingCourseStatus = nextStatus
                                            if (nextStatus === "completed")
                                                root.editingCourseProgress = 100
                                        }
                                    }
                                }
                                Slider {
                                    id: courseProgress
                                    Layout.preferredWidth: 110
                                    enabled: root.isActiveLearningSubject(subjectId)
                                    from: 0
                                    to: 100
                                    stepSize: 5
                                    value: progress
                                    onPressedChanged: {
                                        if (!pressed && value !== progress)
                                            root.saveCourseProgress(
                                                        recordId, subjectId, title,
                                                        description, resourceUrl,
                                                        root.statusValue(courseStatus.currentIndex),
                                                        Math.round(value))
                                    }
                                }
                                ToolButton {
                                    text: "✎"
                                    Accessible.name: "Edit course " + title
                                    enabled: root.isActiveLearningSubject(subjectId)
                                    onClicked: root.editCourse(recordId)
                                }
                                ToolButton {
                                    text: "×"
                                    Accessible.name: "Delete course " + title
                                    onClicked: root.requestCourseDelete(recordId, title)
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.preferredWidth: 1
                        Layout.minimumWidth: 230
                        Layout.fillHeight: true
                        title: root.editingCourseId.length > 0
                               ? "Edit Course" : "New Course"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 8
                            StyledComboBox {
                                id: subjectPicker
                                Layout.fillWidth: true
                                Accessible.name: "Course subject"
                                model: root.activeSubjectNames
                                onActivated: {
                                    if (currentIndex >= 0)
                                        root.selectedSubjectId =
                                                activeSubjectModel.get(currentIndex).recordId
                                }
                            }
                            TextField {
                                id: courseName
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                placeholderText: "Course name"
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }
                            TextArea {
                                id: courseDescription
                                Layout.fillWidth: true
                                Layout.preferredHeight: 65
                                placeholderText: "Description (optional)"
                                color: "#E7EBFF"
                                wrapMode: TextArea.Wrap
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: courseDescription.activeFocus
                                                   ? root.accentColor : "#29376B"
                                }
                            }
                            TextField {
                                id: courseResource
                                Layout.fillWidth: true
                                placeholderText: "Resource URL (optional)"
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: root.editingCourseId.length > 0
                                      ? "Save Course" : "Add Course"
                                accentColor: root.accentColor
                                onClicked: addCourse()
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                visible: root.editingCourseId.length > 0
                                outlined: true
                                text: "Cancel Edit"
                                accentColor: root.accentColor
                                onClicked: root.cancelCourseEdit()
                            }
                            Text {
                                Layout.fillWidth: true
                                text: activeSubjectModel.count === 0
                                      ? "Create an active subject to start a course."
                                      : "Course records stay in your local database."
                                color: "#91A2D8"
                                font.family: "Arial"
                                font.pixelSize: 9
                                wrapMode: Text.Wrap
                            }
                            Item { Layout.fillHeight: true }
                            Text {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: root.feedback
                                color: root.feedbackError ? "#FF9AAB" : "#91A2D8"
                                font.family: "Arial"
                                font.pixelSize: 9
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                }
            }

            // Learning goals and progress controls.
            Item {
                RowLayout {
                    anchors.fill: parent
                    spacing: 12

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 2
                        title: "Learning Goals"

                        ListView {
                            id: goalList
                            anchors.fill: parent
                            model: goalModel
                            clip: true
                            spacing: 4
                            header: TextField {
                                width: goalList.width
                                placeholderText: "Search goals"
                                text: root.learningSearchText
                                onTextChanged: root.learningSearchText = text
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }

                            delegate: RowLayout {
                                required property string recordId
                                required property string title
                                required property string description
                                required property string subjectName
                                required property string courseTitle
                                required property string status
                                required property string priority
                                required property string targetDate
                                required property int progress
                                width: goalList.width
                                visible: root.matchesLearningSearch(
                                             title + " " + description + " "
                                             + subjectName + " " + courseTitle)
                                height: visible ? 76 : 0
                                spacing: 8

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text {
                                        text: title
                                        color: status === "completed" ? "#8F9AB9" : "#E1E7FF"
                                        font.family: "Arial"
                                        font.pixelSize: 11
                                    }
                                    Text {
                                        text: (courseTitle.length > 0 ? courseTitle
                                              : subjectName.length > 0 ? subjectName
                                              : "Personal goal")
                                              + " · " + priority
                                              + (targetDate.length > 0
                                                 ? " · due " + targetDate : "")
                                        color: "#9EABD0"
                                        font.family: "Arial"
                                        font.pixelSize: 9
                                        elide: Text.ElideRight
                                    }
                                    Slider {
                                        Layout.fillWidth: true
                                        from: 0
                                        to: 100
                                        stepSize: 5
                                        value: progress
                                        enabled: status !== "archived"
                                        Accessible.name: "Progress for " + title
                                        onPressedChanged: {
                                            if (!pressed && value !== progress) {
                                                var nextProgress = Math.round(value)
                                                if (!systemController.set_learning_goal_progress(
                                                            recordId, nextProgress))
                                                    root.loadLearningRecords()
                                                else if (root.editingGoalId === recordId) {
                                                    root.editingGoalProgress = nextProgress
                                                    if (nextProgress < 100)
                                                        root.editingGoalStatus = "active"
                                                }
                                            }
                                        }
                                    }
                                }
                                StyledComboBox {
                                    Layout.preferredWidth: 100
                                    Accessible.name: "Status for " + title
                                    model: ["Active", "Paused", "Completed", "Archived"]
                                    currentIndex: root.goalStatusIndex(status)
                                    onActivated: {
                                        var nextStatus = root.goalStatusValue(currentIndex)
                                        if (!systemController.set_learning_goal_status(
                                                    recordId, nextStatus)) {
                                            root.loadLearningRecords()
                                        } else if (root.editingGoalId === recordId) {
                                            root.editingGoalStatus = nextStatus
                                            if (nextStatus === "completed")
                                                root.editingGoalProgress = 100
                                        }
                                    }
                                }
                                ToolButton {
                                    text: "✎"
                                    Accessible.name: "Edit goal " + title
                                    onClicked: root.editGoal(recordId)
                                }
                                ToolButton {
                                    text: "×"
                                    Accessible.name: "Delete goal " + title
                                    onClicked: root.requestGoalDelete(recordId, title)
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.preferredWidth: 1
                        Layout.minimumWidth: 250
                        Layout.fillHeight: true
                        title: root.editingGoalId.length > 0
                               ? "Edit Goal" : "New Goal"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 7
                            TextField {
                                id: goalName
                                Layout.fillWidth: true
                                placeholderText: "Goal title"
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }
                            StyledComboBox {
                                id: goalSubjectPicker
                                Layout.fillWidth: true
                                Accessible.name: "Goal subject"
                                model: ["No subject"].concat(root.activeSubjectNames)
                                onActivated: {
                                    goalCoursePicker.currentIndex = 0
                                }
                            }
                            StyledComboBox {
                                id: goalCoursePicker
                                Layout.fillWidth: true
                                Accessible.name: "Goal course"
                                model: ["No course"].concat(root.activeCourseNames)
                                onActivated: {
                                    if (currentIndex > 0) {
                                        var course = activeCourseModel.get(currentIndex - 1)
                                        for (var i = 0; i < activeSubjectModel.count; ++i) {
                                            if (activeSubjectModel.get(i).recordId
                                                    === course.subjectId)
                                                goalSubjectPicker.currentIndex = i + 1
                                        }
                                    }
                                }
                            }
                            TextArea {
                                id: goalDescription
                                Layout.fillWidth: true
                                Layout.preferredHeight: 75
                                placeholderText: "Description"
                                color: "#E7EBFF"
                                wrapMode: TextArea.Wrap
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                TextField {
                                    id: goalTargetDate
                                    Layout.fillWidth: true
                                    placeholderText: "Target date YYYY-MM-DD"
                                    color: "#E7EBFF"
                                    background: Rectangle {
                                        radius: 7
                                        color: "#080D21"
                                        border.color: "#29376B"
                                    }
                                }
                                StyledComboBox {
                                    id: goalPriority
                                    Layout.preferredWidth: 100
                                    Accessible.name: "Goal priority"
                                    model: ["low", "normal", "high", "urgent"]
                                    currentIndex: 1
                                }
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                text: root.editingGoalId.length > 0
                                      ? "Save Goal" : "Add Goal"
                                accentColor: root.accentColor
                                onClicked: root.saveGoal()
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                visible: root.editingGoalId.length > 0
                                outlined: true
                                text: "Cancel Edit"
                                accentColor: root.accentColor
                                onClicked: root.cancelGoalEdit()
                            }
                            Text {
                                Layout.fillWidth: true
                                text: root.feedback
                                color: root.feedbackError ? "#FF9AAB" : "#91A2D8"
                                font.family: "Arial"
                                font.pixelSize: 9
                                wrapMode: Text.Wrap
                            }
                            Item { Layout.fillHeight: true }
                        }
                    }
                }
            }

            // Live, resumable sessions, manual time entry, and history.
            Item {
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 255
                        spacing: 12

                        DashboardCard {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            title: activeSession === null
                                   ? "Focus Session" : "Active Study Session"

                            ColumnLayout {
                                anchors.fill: parent
                                spacing: 8
                                Text {
                                    Layout.fillWidth: true
                                    visible: root.activeSession !== null
                                    text: root.activeSession === null ? ""
                                          : (root.activeSession.course_title
                                             || root.activeSession.goal_title
                                             || root.activeSession.subject_name
                                             || "Independent study")
                                    color: "#E1E7FF"
                                    font.family: "Arial"
                                    font.pixelSize: 13
                                    font.bold: true
                                    elide: Text.ElideRight
                                }
                                Text {
                                    Layout.fillWidth: true
                                    visible: root.activeSession !== null
                                    text: root.activeSession === null ? ""
                                          : (root.activeSession.active_segment_type === "break"
                                             ? "On break" : "Focus in progress")
                                    color: "#9EABD0"
                                    font.family: "Arial"
                                    font.pixelSize: 10
                                }
                                Text {
                                    Layout.fillWidth: true
                                    visible: root.activeSession !== null
                                    text: root.formatDuration(root.currentFocusSeconds())
                                    color: "#4AC6F0"
                                    font.family: "Arial"
                                    font.pixelSize: 24
                                    font.bold: true
                                }
                                StyledComboBox {
                                    id: sessionCoursePicker
                                    Layout.fillWidth: true
                                    visible: root.activeSession === null
                                    Accessible.name: "Study course"
                                    model: ["Independent study"].concat(root.activeCourseNames)
                                }
                                StyledComboBox {
                                    id: sessionGoalPicker
                                    Layout.fillWidth: true
                                    visible: root.activeSession === null
                                    Accessible.name: "Study goal"
                                    model: ["No linked goal"].concat(root.activeGoalNames)
                                }
                                TextField {
                                    id: sessionNotes
                                    Layout.fillWidth: true
                                    visible: root.activeSession === null
                                    placeholderText: "Session intention (optional)"
                                    color: "#E7EBFF"
                                    background: Rectangle {
                                        radius: 7
                                        color: "#080D21"
                                        border.color: "#29376B"
                                    }
                                }
                                RowLayout {
                                    Layout.fillWidth: true
                                    visible: root.activeSession !== null
                                    PolarisButton {
                                        Layout.fillWidth: true
                                        text: root.activeSession !== null
                                              && root.activeSession.active_segment_type === "break"
                                              ? "End Break" : "Take Break"
                                        accentColor: root.accentColor
                                        onClicked: {
                                            if (root.activeSession.active_segment_type === "break")
                                                systemController.end_learning_break(
                                                            root.activeSession.id)
                                            else
                                                systemController.start_learning_break(
                                                            root.activeSession.id)
                                        }
                                    }
                                    PolarisButton {
                                        Layout.fillWidth: true
                                        outlined: true
                                        text: "Pause"
                                        accentColor: root.accentColor
                                        onClicked: systemController.pause_learning_session(
                                                       root.activeSession.id)
                                    }
                                    PolarisButton {
                                        Layout.fillWidth: true
                                        outlined: true
                                        text: "Stop"
                                        accentColor: root.accentColor
                                        onClicked: systemController.stop_learning_session(
                                                       root.activeSession.id)
                                    }
                                }
                                PolarisButton {
                                    Layout.fillWidth: true
                                    visible: root.activeSession === null
                                    text: "Start Focus Session"
                                    accentColor: root.accentColor
                                    onClicked: root.startStudySession()
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: root.feedback
                                    color: root.feedbackError ? "#FF9AAB" : "#91A2D8"
                                    font.family: "Arial"
                                    font.pixelSize: 9
                                    wrapMode: Text.Wrap
                                }
                            }
                        }

                        DashboardCard {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            title: "Log Study Time"

                            ColumnLayout {
                                anchors.fill: parent
                                spacing: 6
                                RowLayout {
                                    Layout.fillWidth: true
                                    StyledComboBox {
                                        id: manualCoursePicker
                                        Layout.fillWidth: true
                                        Accessible.name: "Logged study course"
                                        model: ["Independent study"].concat(root.activeCourseNames)
                                    }
                                    TextField {
                                        id: manualDuration
                                        Layout.preferredWidth: 76
                                        placeholderText: "Minutes"
                                        validator: IntValidator { bottom: 1; top: 1440 }
                                        color: "#E7EBFF"
                                        background: Rectangle {
                                            radius: 7
                                            color: "#080D21"
                                            border.color: "#29376B"
                                        }
                                    }
                                }
                                StyledComboBox {
                                    id: manualGoalPicker
                                    Layout.fillWidth: true
                                    Accessible.name: "Logged study goal"
                                    model: ["No linked goal"].concat(root.activeGoalNames)
                                }
                                TextArea {
                                    id: manualNotes
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 52
                                    placeholderText: "Notes"
                                    color: "#E7EBFF"
                                    wrapMode: TextArea.Wrap
                                }
                                TextArea {
                                    id: manualReflection
                                    Layout.fillWidth: true
                                    Layout.preferredHeight: 52
                                    placeholderText: "Reflection"
                                    color: "#E7EBFF"
                                    wrapMode: TextArea.Wrap
                                }
                                PolarisButton {
                                    Layout.fillWidth: true
                                    text: "Save Study Log"
                                    accentColor: root.accentColor
                                    onClicked: root.logManualSession()
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.preferredHeight: 78
                        title: "Focus Totals (UTC)"
                        Text {
                            anchors.fill: parent
                            text: "Today: "
                                  + root.formatDuration(
                                      root.learningSummary.today_focus_seconds || 0)
                                  + "   This week: "
                                  + root.formatDuration(
                                      root.learningSummary.week_focus_seconds || 0)
                                  + "   This month: "
                                  + root.formatDuration(
                                      root.learningSummary.month_focus_seconds || 0)
                                  + "   This year: "
                                  + root.formatDuration(
                                      root.learningSummary.year_focus_seconds || 0)
                            color: "#AAB4D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                            wrapMode: Text.WordWrap
                        }
                    }

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        title: "Study History · "
                               + root.formatDuration(
                                   root.learningSummary.total_focus_seconds || 0)
                               + " total"

                        ListView {
                            id: sessionList
                            anchors.fill: parent
                            model: sessionModel
                            clip: true
                            spacing: 3
                            header: TextField {
                                width: sessionList.width
                                placeholderText: "Search study history"
                                text: root.learningSearchText
                                onTextChanged: root.learningSearchText = text
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }

                            delegate: RowLayout {
                                required property string recordId
                                required property string title
                                required property string status
                                required property string startedAt
                                required property int elapsedSeconds
                                required property string notes
                                width: sessionList.width
                                visible: root.matchesLearningSearch(
                                             title + " " + status + " " + notes + " " + startedAt)
                                height: visible ? 45 : 0
                                spacing: 6

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 1
                                    Text {
                                        text: title + " · " + root.formatDuration(elapsedSeconds)
                                        color: "#E1E7FF"
                                        font.family: "Arial"
                                        font.pixelSize: 10
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        text: status + " · "
                                              + systemController.format_activity_datetime(startedAt)
                                              + (notes.length > 0 ? " · " + notes : "")
                                        color: "#9EABD0"
                                        font.family: "Arial"
                                        font.pixelSize: 8
                                        elide: Text.ElideRight
                                    }
                                }
                                PolarisButton {
                                    visible: status === "paused"
                                    text: "Resume"
                                    accentColor: root.accentColor
                                    onClicked: systemController.resume_learning_session(recordId)
                                }
                                PolarisButton {
                                    visible: status === "paused"
                                    outlined: true
                                    text: "Stop"
                                    accentColor: root.accentColor
                                    onClicked: systemController.stop_learning_session(recordId)
                                }
                                ToolButton {
                                    text: "History"
                                    Accessible.name: "View session history"
                                    onClicked: root.showSessionHistory(recordId)
                                }
                                ToolButton {
                                    text: "✎"
                                    Accessible.name: "Edit study notes"
                                    enabled: status !== "running"
                                    onClicked: root.editSession(recordId)
                                }
                                ToolButton {
                                    text: "×"
                                    Accessible.name: "Delete study record"
                                    enabled: status !== "running"
                                    onClicked: root.requestSessionDelete(recordId, title)
                                }
                            }
                        }
                    }
                }
            }

            // Subject organization and lifecycle controls.
            Item {
                RowLayout {
                    anchors.fill: parent
                    spacing: 12

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 2
                        title: "Learning Subjects"

                        ListView {
                            id: subjectList
                            anchors.fill: parent
                            model: subjectModel
                            clip: true
                            spacing: 4

                            delegate: RowLayout {
                                required property string recordId
                                required property string name
                                required property string description
                                required property string status
                                required property int courseCount
                                width: subjectList.width
                                height: 44

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text {
                                        text: name + (status === "archived" ? " · Archived" : "")
                                        color: status === "active" ? "#E1E7FF" : "#8792B0"
                                        font.family: "Arial"
                                        font.pixelSize: 11
                                    }
                                    Text {
                                        text: courseCount + (courseCount === 1
                                              ? " course" : " courses")
                                        color: "#9EABD0"
                                        font.family: "Arial"
                                        font.pixelSize: 9
                                    }
                                }
                                ToolButton {
                                    text: "✎"
                                    Accessible.name: "Edit subject " + name
                                    onClicked: root.editSubject(recordId)
                                }
                                ToolButton {
                                    text: status === "active" ? "↓" : "↑"
                                    Accessible.name: status === "active"
                                                    ? "Archive subject " + name
                                                    : "Restore subject " + name
                                    onClicked: systemController.set_learning_subject_archived(
                                                   recordId, status === "active")
                                }
                                ToolButton {
                                    text: "×"
                                    Accessible.name: "Delete subject " + name
                                    onClicked: root.requestSubjectDelete(recordId, name)
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.preferredWidth: 1
                        Layout.minimumWidth: 230
                        Layout.fillHeight: true
                        title: root.editingSubjectId.length > 0
                               ? "Edit Subject" : "New Subject"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 10
                            TextField {
                                id: subjectName
                                Layout.fillWidth: true
                                placeholderText: "Subject name"
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }
                            TextArea {
                                id: subjectDescription
                                Layout.fillWidth: true
                                Layout.preferredHeight: 90
                                placeholderText: "Description (optional)"
                                color: "#E7EBFF"
                                wrapMode: TextArea.Wrap
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: subjectDescription.activeFocus
                                                   ? root.accentColor : "#29376B"
                                }
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                text: root.editingSubjectId.length > 0
                                      ? "Save Subject" : "Add Subject"
                                accentColor: root.accentColor
                                onClicked: root.saveSubject()
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                visible: root.editingSubjectId.length > 0
                                outlined: true
                                text: "Cancel Edit"
                                accentColor: root.accentColor
                                onClicked: root.cancelSubjectEdit()
                            }
                            Text {
                                Layout.fillWidth: true
                                text: root.feedback
                                color: root.feedbackError ? "#FF9AAB" : "#91A2D8"
                                font.family: "Arial"
                                font.pixelSize: 9
                                wrapMode: Text.Wrap
                            }
                            Item { Layout.fillHeight: true }
                        }
                    }
                }
            }

            // Projects list and creation form.
            Item {
                RowLayout {
                    anchors.fill: parent
                    spacing: 12

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 2
                        title: "Projects"

                        ListView {
                            id: projectList
                            anchors.fill: parent
                            model: projectModel
                            clip: true
                            spacing: 4

                            delegate: RowLayout {
                                required property int index
                                required property string recordId
                                required property string title
                                required property int activityCount
                                required property bool completed
                                width: projectList.width
                                height: 42

                                CheckBox {
                                    checked: completed
                                    onToggled: {
                                        if (!systemController.set_project_completed(recordId, checked))
                                            projectModel.setProperty(index, "completed", !checked)
                                    }
                                }
                                Text {
                                    text: title + (activityCount > 0
                                                   ? " · " + activityCount + " activities" : "")
                                    color: completed ? "#7F8BAC" : "#E1E7FF"
                                    font.family: "Arial"
                                    font.pixelSize: 11
                                    font.strikeout: completed
                                    Layout.fillWidth: true
                                }
                                ToolButton {
                                    text: "✎"
                                    Accessible.name: "Edit project " + title
                                    onClicked: root.editProject(recordId)
                                }
                                ToolButton {
                                    text: "×"
                                    Accessible.name: "Delete project " + title
                                    onClicked: root.requestProjectDelete(recordId, title)
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.preferredWidth: 1
                        Layout.minimumWidth: 230
                        Layout.fillHeight: true
                        title: root.editingProjectId.length > 0
                               ? "Edit Project" : "New Project"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 10
                            TextField {
                                id: projectName
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                placeholderText: "Project name"
                                color: "#E7EBFF"
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }
                            TextArea {
                                id: projectDescription
                                Layout.fillWidth: true
                                Layout.preferredHeight: 75
                                placeholderText: "Description (optional)"
                                color: "#E7EBFF"
                                wrapMode: TextArea.Wrap
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: projectDescription.activeFocus
                                                   ? root.accentColor : "#29376B"
                                }
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: root.editingProjectId.length > 0
                                      ? "Save Project" : "Add Project"
                                accentColor: root.accentColor
                                onClicked: root.saveProject()
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                visible: root.editingProjectId.length > 0
                                outlined: true
                                text: "Cancel Edit"
                                accentColor: root.accentColor
                                onClicked: root.cancelProjectEdit()
                            }
                            Text {
                                Layout.fillWidth: true
                                text: root.feedback
                                color: root.feedbackError ? "#FF9AAB" : "#91A2D8"
                                font.family: "Arial"
                                font.pixelSize: 9
                                wrapMode: Text.Wrap
                            }
                            Item { Layout.fillHeight: true }
                        }
                    }
                }
            }

            // Detailed progress summary.
            DashboardCard {
                title: "Learning Progress"

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    Text {
                        text: completedCourses() + " of " + courseModel.count + " courses completed"
                        color: "#DDE5FF"
                        font.family: "Arial"
                        font.pixelSize: 13
                    }

                    Repeater {
                        model: courseModel
                        delegate: RowLayout {
                            required property string title
                            required property int progress
                            Layout.fillWidth: true
                            spacing: 8
                            Text {
                                text: title
                                color: "#B8C2E1"
                                font.family: "Arial"
                                font.pixelSize: 10
                                Layout.preferredWidth: 160
                                elide: Text.ElideRight
                            }
                            Rectangle {
                                Layout.fillWidth: true
                                height: 7
                                radius: 4
                                color: "#1C274C"
                                Rectangle {
                                    width: parent.width * progress / 100
                                    height: parent.height
                                    radius: 4
                                    color: root.accentColor
                                }
                            }
                            Text {
                                text: progress + "%"
                                color: "#AAB5D8"
                                font.family: "Arial"
                                font.pixelSize: 10
                            }
                        }
                    }
                }
            }
        }
    }
}
