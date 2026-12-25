
import QtQuick
import "../components"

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

    NorthStar {
        id: northStar

        emblemSize: 300

        anchors.centerIn: parent
        anchors.verticalCenterOffset: 20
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
