import QtQuick
import QtQuick.Layouts

// Circular home shortcut with a matching vector icon and caption.
ColumnLayout {
    id: root

    property string label: ""
    property string page: ""
    property string iconName: "activities"
    property color accentColor: "#7547E8"
    property bool lightTheme: false
    signal selected(string page)

    spacing: 5

    Item {
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: 58
        Layout.preferredHeight: 58

        Rectangle {
            anchors.centerIn: parent
            width: pointer.containsMouse ? 58 : 52
            height: width
            radius: width / 2
            color: root.lightTheme
                   ? (pointer.containsMouse ? "#F0EBFF" : "#E4E8FA")
                   : (pointer.containsMouse ? "#292071" : "#10113D")
            border.color: pointer.containsMouse ? "#B7A7FF" : root.accentColor
            border.width: 1.5
            Behavior on width { NumberAnimation { duration: 130 } }
            Behavior on color { ColorAnimation { duration: 130 } }

            ShortcutIcon {
                anchors.centerIn: parent
                width: 30
                height: 30
                iconName: root.iconName
                iconColor: root.lightTheme ? "#394263" : "#DCE4FF"
            }
        }

        MouseArea {
            id: pointer
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.selected(root.page)
        }
    }

    Text {
        Layout.alignment: Qt.AlignHCenter
        text: root.label
        color: root.lightTheme ? "#333A5E" : "#E0E3FA"
        font.family: "Arial"
        font.pixelSize: 11
    }
}
