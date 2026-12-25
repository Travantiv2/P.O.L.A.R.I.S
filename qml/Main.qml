
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    property string currentTime: systemController.get_current_time()
    property string currentDate: systemController.get_current_date()
    property string activePage: "Home"

    visible: true

    title: "P.O.L.A.R.I.S."
    width: 1000
    height: 650
    color: "#080817"

    // Main header layout
    RowLayout {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right

        anchors.margins: 32

        // Application branding
        ColumnLayout {
            Text {
                text: "P.O.L.A.R.I.S."
                color: "#FFFFFF"
                font.pixelSize: 28
                font.bold: true
            }

            Text {
                text: "Navigate Your Potential."
                color: "#B7B5C9"
                font.pixelSize: 13
            }
        }

        // Flexible space between branding and navigation
        Item {
            Layout.fillWidth: true
        }

        // Navigation menu
        RowLayout {
            spacing: 30

            // Active navigation item
            ColumnLayout {
                spacing: 6

                Text {
                    id: homeLabel
                    text: "Home"
                    color: "#FFFFFF"
                    font.pixelSize: 14
                }

                Rectangle {
                    width: homeLabel.implicitWidth
                    height: 2
                    color: "#7547E8"
                }
            }

            Text {
                text: "Learning"
                color: "#B7B5C9"
                font.pixelSize: 14
            }

            Text {
                text: "Activities"
                color: "#B7B5C9"
                font.pixelSize: 14
            }

            Text {
                text: "Routines"
                color: "#B7B5C9"
                font.pixelSize: 14
            }

            Text {
                text: "Insights"
                color: "#B7B5C9"
                font.pixelSize: 14
            }
        }
    }

    // Welcome greeting
    Text {
        text: systemController.get_greeting()
        color: "#FFFFFF"
        font.pixelSize: 24
        font.bold: true

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: 120
        anchors.leftMargin: 32
    }

    // Welcome message
    Text {
        text: "Welcome back."
        color: "#B7B5C9"
        font.pixelSize: 18

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: 155
        anchors.leftMargin: 32
    }

    // Current date
    Text {
        text: currentDate
        color: "#B7B5C9"
        font.pixelSize: 16

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: 195
        anchors.leftMargin: 32
    }

    // Current time
    Text {
        text: currentTime
        color: "#B7B5C9"
        font.pixelSize: 16

        anchors.top: parent.top
        anchors.left: parent.left
        anchors.topMargin: 225
        anchors.leftMargin: 32
    }

    // Updates the displayed time every second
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
