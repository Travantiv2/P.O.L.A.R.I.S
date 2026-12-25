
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

    visible: true
    title: "P.O.L.A.R.I.S"
    width: 1000
    height: 650
    minimumWidth: 800
    minimumHeight: 560
    color: "#080817"

    // GLOBAL COSMIC BACKGROUND

    Rectangle {
        anchors.fill: parent

        gradient: Gradient {
            GradientStop {
                position: 0.0
                color: "#080817"
            }

            GradientStop {
                position: 0.5
                color: "#100D25"
            }

            GradientStop {
                position: 1.0
                color: "#080817"
            }
        }
    }

    // Decorative orbital ring in the background
    Rectangle {
        width: 650
        height: 650
        radius: width / 2

        anchors.centerIn: parent

        color: "transparent"
        border.color: "#182A7547"
        border.width: 1

        rotation: 0

        RotationAnimation on rotation {
            from: 0
            to: 360
            duration: 120000
            loops: Animation.Infinite
        }
    }

    // Second, slightly smaller orbital ring
    Rectangle {
        width: 510
        height: 510
        radius: width / 2

        anchors.centerIn: parent

        color: "transparent"
        border.color: "#147547E8"
        border.width: 1

        RotationAnimation on rotation {
            from: 360
            to: 0
            duration: 90000
            loops: Animation.Infinite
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

            color: "#D9D5FF"
            opacity: modelData.opacity
        }
    }

    // APPLICATION HEADER

    Header {
        id: mainHeader

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: 32

        activePage: appWindow.activePage

        onPageSelected: function(page) {
            appWindow.activePage = page
        }
    }

    // APPLICATION PAGES

    StackLayout {
        anchors.top: mainHeader.bottom
        anchors.topMargin: 40
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom

        anchors.leftMargin: 32
        anchors.rightMargin: 32
        anchors.bottomMargin: 32

        currentIndex:
            activePage === "Home" ? 0 :
            activePage === "Learning" ? 1 :
            activePage === "Activities" ? 2 :
            activePage === "Routines" ? 3 : 4

        HomePage {
            currentDate: appWindow.currentDate
            currentTime: appWindow.currentTime
        }

        LearningPage {}
        ActivitiesPage {}
        RoutinesPage {}
        InsightsPage {}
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
