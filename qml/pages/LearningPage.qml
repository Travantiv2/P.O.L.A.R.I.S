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

    ListModel { id: courseModel }
    ListModel { id: projectModel }

    // Load saved learning plans, using starter examples on first launch.
    function loadCourses() {
        var saved = JSON.parse(systemController.load_collection("courses"))
        var initial = saved === null ? [
            { recordId: 1, title: "Python Basics", completed: true, progress: 100 },
            { recordId: 2, title: "Data Structures", completed: true, progress: 100 },
            { recordId: 3, title: "Web Development", completed: false, progress: 88 },
            { recordId: 4, title: "Robotics Fundamentals", completed: false, progress: 0 }
        ] : saved
        for (var i = 0; i < initial.length; ++i)
            courseModel.append(initial[i])
        if (saved === null)
            saveCourses()
    }

    function saveCourses() {
        var rows = []
        for (var i = 0; i < courseModel.count; ++i)
            rows.push(courseModel.get(i))
        if (!systemController.save_collection("courses", JSON.stringify(rows)))
            feedback = "Couldn't save course progress."
    }

    function loadProjects() {
        var saved = JSON.parse(systemController.load_collection("projects"))
        var initial = saved === null ? [
            { recordId: 1, title: "Build a personal portfolio", completed: false },
            { recordId: 2, title: "Create a study planner", completed: false }
        ] : saved
        for (var i = 0; i < initial.length; ++i)
            projectModel.append(initial[i])
        if (saved === null)
            saveProjects()
    }

    function saveProjects() {
        var rows = []
        for (var i = 0; i < projectModel.count; ++i)
            rows.push(projectModel.get(i))
        if (!systemController.save_collection("projects", JSON.stringify(rows)))
            feedback = "Couldn't save projects."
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
            return
        }
        courseModel.append({ recordId: Date.now(), title: title, completed: false, progress: 0 })
        saveCourses()
        courseName.clear()
        feedback = "Course added."
    }

    function addProject() {
        var title = projectName.text.trim()
        if (title.length === 0) {
            feedback = "Enter a project name first."
            return
        }
        projectModel.append({ recordId: Date.now(), title: title, completed: false })
        saveProjects()
        projectName.clear()
        feedback = "Project added."
    }

    Component.onCompleted: {
        loadCourses()
        loadProjects()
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
                                color: "#91A2D8"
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
                                required property string title
                                required property bool completed
                                width: projectList.width
                                height: 34

                                CheckBox {
                                    checked: completed
                                    onToggled: {
                                        projectModel.setProperty(index, "completed", checked)
                                        saveProjects()
                                    }
                                }
                                Text {
                                    text: title
                                    color: completed ? "#7F8BAC" : "#E1E7FF"
                                    font.family: "Arial"
                                    font.pixelSize: 11
                                    font.strikeout: completed
                                    Layout.fillWidth: true
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.preferredWidth: 1
                        Layout.minimumWidth: 230
                        Layout.fillHeight: true
                        title: "New Project"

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
                            PolarisButton {
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: "Add Project"
                                accentColor: root.accentColor
                                onClicked: addProject()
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
