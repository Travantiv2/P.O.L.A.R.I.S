
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "pages"

ApplicationWindow {
    id: appWindow

    property string currentTime: systemController.get_current_time()
    property string currentDate: systemController.get_current_date()
    property string activePage: "Home"
    property string searchQuery: ""
    property string accentColor: "#7547E8"
    property string themeMode: "Dark"
    property bool lightTheme: themeMode === "Light"

    visible: true
    title: "P.O.L.A.R.I.S"
    width: 1050
    height: 570
    minimumWidth: 800
    minimumHeight: 520
    color: lightTheme ? "#E9EDFF" : "#030615"

    // GLOBAL COSMIC BACKGROUND

    Rectangle {
        anchors.fill: parent

        gradient: Gradient {
            GradientStop {
                position: 0.0
                color: appWindow.lightTheme ? "#E9EDFF" : "#02040D"
            }

            GradientStop {
                position: 0.5
                color: appWindow.lightTheme ? "#D5DDF7" : "#071126"
            }

            GradientStop {
                position: 1.0
                color: appWindow.lightTheme ? "#E9EDFF" : "#02040D"
            }
        }
    }

    // STARFIELD

    Repeater {
        model: [
            { x: 0.08, y: 0.16, size: 2, opacity: 0.65 },
            { x: 0.18, y: 0.32, size: 3, opacity: 0.40 },
            { x: 0.28, y: 0.12, size: 2, opacity: 0.55 },
            { x: 0.39, y: 0.26, size: 2, opacity: 0.45 },
            { x: 0.51, y: 0.13, size: 3, opacity: 0.55 },
            { x: 0.62, y: 0.30, size: 2, opacity: 0.40 },
            { x: 0.76, y: 0.12, size: 2, opacity: 0.65 },
            { x: 0.89, y: 0.27, size: 3, opacity: 0.45 },
            { x: 0.12, y: 0.68, size: 2, opacity: 0.50 },
            { x: 0.25, y: 0.82, size: 3, opacity: 0.45 },
            { x: 0.41, y: 0.73, size: 2, opacity: 0.60 },
            { x: 0.57, y: 0.88, size: 2, opacity: 0.40 },
            { x: 0.71, y: 0.69, size: 3, opacity: 0.55 },
            { x: 0.83, y: 0.84, size: 2, opacity: 0.45 },
            { x: 0.94, y: 0.61, size: 2, opacity: 0.60 }
        ]

        delegate: Rectangle {
            required property var modelData

            width: modelData.size
            height: modelData.size
            radius: width / 2

            x: parent.width * modelData.x
            y: parent.height * modelData.y

            color: appWindow.lightTheme ? "#7B72A8" : "#D9D5FF"
            opacity: modelData.opacity
        }
    }

    Repeater {
        model: 80

        delegate: Rectangle {
            property real peakOpacity: 0.22 + (index % 5) * 0.06
            width: index % 6 === 0 ? 2 : 1
            height: width
            radius: width / 2
            x: parent.width * ((index * 0.61803398875) % 1)
            y: parent.height * ((index * 0.7548776662) % 1)
            color: appWindow.lightTheme ? "#6A6592" : "#C9D8FF"
            opacity: peakOpacity

            SequentialAnimation on opacity {
                running: appWindow.activePage === "Home"
                loops: Animation.Infinite

                PauseAnimation {
                    duration: (index % 9) * 110
                }

                NumberAnimation {
                    to: peakOpacity * 0.35
                    duration: 1100 + (index % 5) * 120
                    easing.type: Easing.InOutSine
                }

                NumberAnimation {
                    to: peakOpacity
                    duration: 1400 + (index % 4) * 140
                    easing.type: Easing.InOutSine
                }
            }
        }
    }

    // SHARED COSMIC FRAME

    Rectangle {
        anchors.fill: parent
        anchors.margins: 14
        radius: 24
        color: "transparent"
        border.color: appWindow.accentColor
        border.width: 2
        opacity: 0.9
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: 20
        radius: 19
        color: "transparent"
        border.color: "#252A58"
        border.width: 1
    }

    // APPLICATION HEADER

    Header {
        id: mainHeader

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.topMargin: 24
        anchors.leftMargin: 34
        anchors.rightMargin: 34
        height: 48

        activePage: appWindow.activePage
        lightTheme: appWindow.lightTheme

        onPageSelected: function(page) {
            appWindow.activePage = page
        }

        onHomeRequested: appWindow.activePage = "Home"
        onMicrophoneRequested: searchBar.focusInput()
        onSettingsRequested: appWindow.activePage = "Settings"
    }

    // APPLICATION PAGES

    StackLayout {
        anchors.top: mainHeader.bottom
        anchors.topMargin: 12
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: searchBar.top
        anchors.bottomMargin: 12
        anchors.leftMargin: 32
        anchors.rightMargin: 32

        currentIndex:
            activePage === "Home" ? 0 :
            activePage === "Learning" ? 1 :
            activePage === "Activities" ? 2 :
            activePage === "Routines" ? 3 :
            activePage === "Scheduling" ? 4 :
            activePage === "Insights" ? 5 : 6

        HomePage {
            currentDate: appWindow.currentDate
            currentTime: appWindow.currentTime
            accentColor: appWindow.accentColor
            lightTheme: appWindow.lightTheme
            onPageSelected: function(page) {
                appWindow.activePage = page
            }
        }

        LearningPage {
            accentColor: appWindow.accentColor
            lightTheme: appWindow.lightTheme
        }
        ActivitiesPage {
            accentColor: appWindow.accentColor
            lightTheme: appWindow.lightTheme
            searchQuery: appWindow.searchQuery
        }
        RoutinesPage {
            accentColor: appWindow.accentColor
            lightTheme: appWindow.lightTheme
        }
        SchedulingPage {
            accentColor: appWindow.accentColor
            lightTheme: appWindow.lightTheme
        }
        InsightsPage {
            accentColor: appWindow.accentColor
            lightTheme: appWindow.lightTheme
            onPageSelected: function(page) {
                appWindow.activePage = page
            }
        }
        SettingsPage {
            accentColor: appWindow.accentColor
            themeMode: appWindow.themeMode
            lightTheme: appWindow.lightTheme
            onAccentColorSelected: function(color) {
                appWindow.accentColor = color
            }
            onThemeSelected: function(mode) {
                appWindow.themeMode = mode
            }
        }
    }

    // SHARED CENTERED SEARCH BAR

    SearchBar {
        id: searchBar
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.leftMargin: 28
        anchors.rightMargin: 28
        anchors.bottomMargin: 20
        height: 58
        accentColor: appWindow.accentColor

        onSubmitted: function(query) {
            appWindow.searchQuery = query
            appWindow.activePage = "Activities"
        }
    }

    // Restore the saved visual preferences when the application starts.
    Component.onCompleted: {
        var savedPreferences = JSON.parse(systemController.load_collection("preferences"))
        if (savedPreferences !== null) {
            if (savedPreferences.themeMode)
                themeMode = String(savedPreferences.themeMode)
            if (savedPreferences.accentColor)
                accentColor = String(savedPreferences.accentColor)
        }
    }

    // LIVE CLOCK
    Timer {
        interval: 1000
        running: true
        repeat: true

        onTriggered: {
            currentTime = systemController.get_current_time()
            currentDate = systemController.get_current_date()
        }
    }
}
