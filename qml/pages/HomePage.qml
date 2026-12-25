import QtQuick
import QtQuick.Layouts

Item {
    property string currentDate: ""
    property string currentTime: ""

    ColumnLayout {
        anchors.top: parent.top
        anchors.left: parent.left
        spacing: 12

        Text {
            text: systemController.get_greeting()
            color: "#FFFFFF"
            font.pixelSize: 28
            font.bold: true
        }

        Text {
            text: "Welcome back."
            color: "#B7B5C9"
            font.pixelSize: 20
        }

        Text {
            text: currentDate
            color: "#B7B5C9"
            font.pixelSize: 16
        }

        Text {
            text: currentTime
            color: "#B7B5C9"
            font.pixelSize: 16
        }
    }
}
