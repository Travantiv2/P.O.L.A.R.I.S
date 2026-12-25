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
    property string editingProjectId: ""

    ListModel { id: courseModel }
    ListModel { id: projectModel }

    // Load the user's saved learning records.
    function loadCourses() {
        var saved = JSON.parse(systemController.load_collection("courses"))
        if (saved === null)
            return
        for (var i = 0; i < saved.length; ++i)
            courseModel.append(saved[i])
    }

    function saveCourses() {
        var rows = []
        for (var i = 0; i < courseModel.count; ++i)
            rows.push(courseModel.get(i))
        if (!systemController.save_collection("courses", JSON.stringify(rows))) {
            feedback = "Couldn't save course progress."
            feedbackError = true
        } else {
            feedbackError = false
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
            if (courseModel.get(i).completed)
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
        courseModel.append({ recordId: Date.now(), title: title, completed: false, progress: 0 })
        saveCourses()
        courseName.clear()
        feedback = "Course added."
        feedbackError = false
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
        loadCourses()
        loadProjects()
    }

    Connections {
        target: systemController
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
                    tabs: ["Overview", "Courses", "Projects", "Progress"]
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
                root.selectedTab === "Projects" ? 2 : 3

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
                                        required property bool completed
                                        spacing: 6
                                        Text {
                                            text: completed ? "●" : "○"
                                            color: completed ? "#4AC6F0" : "#7D89AC"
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

            // Course list and add-course form.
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
                                required property string title
                                required property bool completed
                                required property int progress
                                width: courseList.width
                                height: 39
                                spacing: 8

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 3
                                    Text {
                                        text: title
                                        color: "#E1E7FF"
                                        font.family: "Arial"
                                        font.pixelSize: 11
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

                                Switch {
                                    checked: completed
                                    onToggled: {
                                        courseModel.setProperty(index, "completed", checked)
                                        courseModel.setProperty(index, "progress", checked ? 100 : 0)
                                        saveCourses()
                                    }
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.preferredWidth: 1
                        Layout.minimumWidth: 230
                        Layout.fillHeight: true
                        title: "Add Course"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 10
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
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: "Add Course"
                                accentColor: root.accentColor
                                onClicked: addCourse()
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
