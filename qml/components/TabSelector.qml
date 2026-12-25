import QtQuick

// Pill selector for page-local views.
Row {
    id: root

    property var tabs: []
    property string currentTab: ""
    property color accentColor: "#5522EE"
    signal selected(string tab)

    spacing: 14

    Repeater {
        model: root.tabs

        delegate: Rectangle {
            id: pill
            required property string modelData
            readonly property bool active: root.currentTab === modelData
            implicitWidth: Math.max(96, tabText.implicitWidth + 36)
            height: 32
            radius: 12
            color: active ? Qt.darker(root.accentColor, 1.18) : "#0B0E30"
            border.color: active ? Qt.lighter(root.accentColor, 1.25) : "#282B6C"

            Text {
                id: tabText
                anchors.centerIn: parent
                text: pill.modelData
                color: pill.active ? "#FFFFFF" : "#C9CEF0"
                font.family: "Arial"
                font.pixelSize: 12
                font.bold: pill.active
            }
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.selected(pill.modelData)
            }
        }
    }
}
