import QtQuick

// Compact pill selector for page-local views.
Row {
    id: root

    property var tabs: []
    property string currentTab: ""
    property color accentColor: "#7547E8"
    signal selected(string tab)

    spacing: 7

    Repeater {
        model: root.tabs

        delegate: Rectangle {
            required property string modelData
            implicitWidth: tabText.implicitWidth + 24
            height: 28
            radius: 14
            color: root.currentTab === modelData ? root.accentColor : "#0B112A"
            border.color: root.currentTab === modelData ? root.accentColor : "#26345F"

            Text {
                id: tabText
                anchors.centerIn: parent
                text: modelData
                color: root.currentTab === modelData ? "#FFFFFF" : "#AEB8D8"
                font.family: "Arial"
                font.pixelSize: 10
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.selected(modelData)
            }
        }
    }
}
