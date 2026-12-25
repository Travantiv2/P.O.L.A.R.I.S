
import QtQuick

Item {
    id: root

    property string currentDate: ""
    property string currentTime: ""

    // GREETING
    Column {
        anchors.top: parent.top
        anchors.left: parent.left

        spacing: 10

        Text {
            text: systemController.get_greeting()

            color: "#FFFFFF"
            font.pixelSize: 30
            font.bold: true
        }

        Text {
            text: "Welcome back."

            color: "#B7B5C9"
            font.pixelSize: 19
        }

        Text {
            text: currentDate

            color: "#A7A3C2"
            font.pixelSize: 14
        }

        Text {
            text: currentTime

            color: "#A7A3C2"
            font.pixelSize: 14
        }
    }

    // NORTH STAR EMBLEM
    Item {
        id: northStar

        width: 300
        height: 300

        anchors.centerIn: parent
        anchors.verticalCenterOffset: 20

        // Outer orbital ring
        Rectangle {
            width: 270
            height: 270

            anchors.centerIn: parent

            radius: width / 2
            color: "transparent"

            border.color: "#667547E8"
            border.width: 1

            RotationAnimation on rotation {
                from: 0
                to: 360
                duration: 60000
                loops: Animation.Infinite
            }
        }

        // Inner orbital ring
        Rectangle {
            width: 220
            height: 220

            anchors.centerIn: parent

            radius: width / 2
            color: "transparent"

            border.color: "#663989F5"
            border.width: 1

            RotationAnimation on rotation {
                from: 360
                to: 0
                duration: 45000
                loops: Animation.Infinite
            }
        }

        // Soft outer star glow
        Text {
            text: "✦"

            anchors.centerIn: parent

            color: "#7547E8"
            font.pixelSize: 115

            opacity: 0.18

            SequentialAnimation on opacity {
                loops: Animation.Infinite

                NumberAnimation {
                    to: 0.35
                    duration: 2200
                }

                NumberAnimation {
                    to: 0.18
                    duration: 2200
                }
            }
        }

        // Central North Star
        Text {
            text: "✦"

            anchors.centerIn: parent

            color: "#FFFFFF"
            font.pixelSize: 76
        }

        // Small center point
        Rectangle {
            width: 7
            height: 7

            anchors.centerIn: parent

            radius: width / 2
            color: "#BCA8FF"
        }
    }

    // EMBLEM LABEL
    Column {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: northStar.bottom

        spacing: 7

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            text: "P . O . L . A . R . I . S ."

            color: "#E5DDF2"
            font.pixelSize: 13
            font.letterSpacing: 3
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter

            text: "NAVIGATE YOUR POTENTIAL"

            color: "#8076A5"
            font.pixelSize: 9
            font.letterSpacing: 2
        }
    }
}
