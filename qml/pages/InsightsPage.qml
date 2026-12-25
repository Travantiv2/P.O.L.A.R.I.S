import QtQuick
import QtQuick.Layouts
import "../components"

// Local progress summary based on the user's saved organizer data.
Item {
    id: root

    property color accentColor: "#7547E8"
    property bool lightTheme: false
    property int completedActivities: 0
    property int totalActivities: 0
    property int activeRoutines: 0
    property int completedCourses: 0
    property int totalCourses: 0
    property int upcomingEvents: 0
    signal pageSelected(string page)

    function refreshInsights() {
        var activities = JSON.parse(systemController.load_collection("activities")) || []
        var routines = JSON.parse(systemController.load_collection("routines")) || []
        var courses = JSON.parse(systemController.load_collection("courses")) || []
        var events = JSON.parse(systemController.load_collection("events")) || []
        var today = new Date()
        var todayKey = today.getFullYear() + "-"
                       + ("0" + (today.getMonth() + 1)).slice(-2) + "-"
                       + ("0" + today.getDate()).slice(-2)

        completedActivities = 0
        totalActivities = activities.length
        for (var i = 0; i < activities.length; ++i) {
            if (activities[i].completed)
                completedActivities++
        }

        activeRoutines = 0
        for (var j = 0; j < routines.length; ++j) {
            if (routines[j].active)
                activeRoutines++
        }

        completedCourses = 0
        totalCourses = courses.length
        for (var k = 0; k < courses.length; ++k) {
            if (courses[k].completed)
                completedCourses++
        }

        upcomingEvents = 0
        for (var m = 0; m < events.length; ++m) {
            if (events[m].eventDate >= todayKey)
                upcomingEvents++
        }
    }

    Component.onCompleted: refreshInsights()
    onVisibleChanged: {
        if (visible)
            refreshInsights()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 40
            ColumnLayout {
                spacing: 2
                Text {
                    text: "Insights"
                    color: root.lightTheme ? "#252B4A" : "#F0F2FF"
                    font.family: "Arial"
                    font.pixelSize: 22
                    font.bold: true
                }
                Text {
                    text: "A clear view of your momentum."
                    color: root.lightTheme ? "#59617F" : "#AEB8D8"
                    font.family: "Arial"
                    font.pixelSize: 11
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            DashboardCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                title: "Activities"
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8
                    Text {
                        text: completedActivities + " / " + totalActivities
                        color: "#F0F2FF"
                        font.family: "Arial"
                        font.pixelSize: 28
                        font.bold: true
                    }
                    Text {
                        text: "completed activities"
                        color: "#9EABD0"
                        font.family: "Arial"
                        font.pixelSize: 10
                    }
                    CosmicButton {
                        text: "Open Activities"
                        outlined: true
                        accentColor: root.accentColor
                        onClicked: root.pageSelected("Activities")
                    }
                }
            }

            DashboardCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                title: "Routines"
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8
                    Text {
                        text: activeRoutines
                        color: "#F0F2FF"
                        font.family: "Arial"
                        font.pixelSize: 28
                        font.bold: true
                    }
                    Text {
                        text: "active routines"
                        color: "#9EABD0"
                        font.family: "Arial"
                        font.pixelSize: 10
                    }
                    CosmicButton {
                        text: "Open Routines"
                        outlined: true
                        accentColor: root.accentColor
                        onClicked: root.pageSelected("Routines")
                    }
                }
            }

            DashboardCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                title: "Learning"
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8
                    Text {
                        text: completedCourses + " / " + totalCourses
                        color: "#F0F2FF"
                        font.family: "Arial"
                        font.pixelSize: 28
                        font.bold: true
                    }
                    Text {
                        text: "courses completed"
                        color: "#9EABD0"
                        font.family: "Arial"
                        font.pixelSize: 10
                    }
                    CosmicButton {
                        text: "Open Learning"
                        outlined: true
                        accentColor: root.accentColor
                        onClicked: root.pageSelected("Learning")
                    }
                }
            }

            DashboardCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                title: "Schedule"
                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8
                    Text {
                        text: upcomingEvents
                        color: "#F0F2FF"
                        font.family: "Arial"
                        font.pixelSize: 28
                        font.bold: true
                    }
                    Text {
                        text: "upcoming events"
                        color: "#9EABD0"
                        font.family: "Arial"
                        font.pixelSize: 10
                    }
                    CosmicButton {
                        text: "Open Calendar"
                        outlined: true
                        accentColor: root.accentColor
                        onClicked: root.pageSelected("Scheduling")
                    }
                }
            }
        }
    }
}
