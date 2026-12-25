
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
                               || (themeMode === "Auto" && osPalette.window.hslLightness > 0.5)
    property bool onboardingRequired: false

    visible: true
    title: "P.O.L.A.R.I.S"
    width: 1050
    height: 700
    minimumWidth: 800
    minimumHeight: 530
    color: lightTheme ? "#E9EDFF" : "#030615"

    SystemPalette {
        id: osPalette
    }

    // GLOBAL COSMIC BACKGROUND

    Rectangle {
        anchors.fill: parent
        visible: appWindow.lightTheme

        gradient: Gradient {
            GradientStop {
                position: 0.0
                color: "#E9EDFF"
            }

            GradientStop {
                position: 0.5
                color: "#D5DDF7"
            }

            GradientStop {
                position: 1.0
                color: "#E9EDFF"
            }
        }
    }

    AppFrame {
        anchors.fill: parent
        visible: !appWindow.lightTheme
        accentColor: appWindow.accentColor
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: 4
        radius: 21
        color: "transparent"
        border.color: "#7868E8"
        border.width: 1
    }

    // STARFIELD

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

    // APPLICATION HEADER

    RowLayout {
        id: mainHeader

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.topMargin: 42
        anchors.leftMargin: 40
        anchors.rightMargin: 40
        height: 48
        spacing: 12

        Item {
            Layout.preferredWidth: brandRow.implicitWidth
            Layout.preferredHeight: 44

            Row {
                id: brandRow
                anchors.verticalCenter: parent.verticalCenter
                spacing: 10

                PolarisStar {
                    width: 40
                    height: 40
                }

                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: "P.O.L.A.R.I.S."
                    color: appWindow.lightTheme ? "#252B4A" : "#EEF1FF"
                    font.family: "Arial"
                    font.pixelSize: 20
                    font.letterSpacing: 3
                }
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: appWindow.activePage = "Home"
            }
        }

        Item {
            Layout.fillWidth: true
        }

        NeonIcon {
            name: "mic"
            color: appWindow.lightTheme ? "#394263" : "#DCE4FF"
            onClicked: searchBar.focusInput()
        }

        Rectangle {
            Layout.preferredWidth: 1
            Layout.preferredHeight: 25
            color: appWindow.lightTheme ? "#747DA1" : "#5D6BA8"
        }

        NeonIcon {
            name: "gear"
            color: appWindow.lightTheme ? "#394263" : "#DCE4FF"
            onClicked: appWindow.activePage = "Settings"
        }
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

    PolarisCommandBar {
        id: searchBar
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.leftMargin: 28
        anchors.rightMargin: 28
        anchors.bottomMargin: 20
        height: 66
        accentColor: appWindow.accentColor

        onSubmitted: function(query) {
            appWindow.searchQuery = query
            appWindow.activePage = "Activities"
        }
    }

    // Load persisted appearance and require the first-run local profile if absent.
    Component.onCompleted: {
        var savedSettings = JSON.parse(systemController.load_settings())
        themeMode = String(savedSettings.theme_mode)
        accentColor = String(savedSettings.accent_color)
        onboardingRequired = JSON.parse(systemController.load_profile()) === null
    }

    Connections {
        target: systemController
        function onOperationFailed(message) {
            onboardingPage.errorText = message
        }
    }

    OnboardingPage {
        id: onboardingPage
        anchors.fill: parent
        z: 1000
        visible: appWindow.onboardingRequired
        accentColor: appWindow.accentColor
        detectedTimeZone: systemController.get_local_time_zone()
        onCompleted: function(displayName, timeZone, selectedTheme, selectedAccent) {
            if (!systemController.complete_onboarding(
                        displayName, timeZone, selectedTheme, selectedAccent))
                return
            appWindow.themeMode = selectedTheme
            appWindow.accentColor = selectedAccent
            appWindow.onboardingRequired = false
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
