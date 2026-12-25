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
    property string editingCourseId: ""
    property string editingCourseStatus: "not_started"
    property int editingCourseProgress: 0
    property string editingProjectId: ""
    property string editingSubjectId: ""
    property string selectedSubjectId: ""
    property var activeSubjectNames: []

    ListModel { id: courseModel }
    ListModel { id: projectModel }
    ListModel { id: subjectModel }
    ListModel { id: activeSubjectModel }

    function loadLearningRecords() {
        var savedSubjects = systemController.list_learning_subjects(true)
        var savedCourses = systemController.list_courses()
        if (savedSubjects.length === 0 || savedCourses.length === 0)
            return

        var selectedId = selectedSubjectId
        var subjects = JSON.parse(savedSubjects)
        var courses = JSON.parse(savedCourses)
        subjectModel.clear()
        activeSubjectModel.clear()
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
        for (var k = 0; k < courses.length; ++k) {
            courseModel.append({
                recordId: String(courses[k].id),
                subjectId: String(courses[k].subject_id),
                subjectName: String(courses[k].subject_name),
                title: String(courses[k].title),
                description: String(courses[k].description),
                resourceUrl: String(courses[k].resource_url),
                status: String(courses[k].status),
                progress: Number(courses[k].progress_percent)
            })
        }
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
                    tabs: ["Overview", "Courses", "Subjects", "Projects", "Progress"]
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
                root.selectedTab === "Subjects" ? 2 :
                root.selectedTab === "Projects" ? 3 : 4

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
                                height: 76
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
