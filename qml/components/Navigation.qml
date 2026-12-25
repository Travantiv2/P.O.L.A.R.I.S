import QtQuick
import QtQuick.Layouts

RowLayout {
    id: root

    property string activePage: "Home"
    property bool lightTheme: false
    signal pageSelected(string page)

    spacing: 17

    Repeater {
        model: ["Home", "Learning", "Activities", "Routines", "Scheduling", "Insights", "Settings"]

        delegate: ColumnLayout {
            required property string modelData
            spacing: 5

            Text {
                id: pageLabel
                text: modelData
                color: root.activePage === modelData
                       ? (root.lightTheme ? "#252B4A" : "#FFFFFF")
                       : (root.lightTheme ? "#59617F" : "#B7B5C9")
                font.family: "Arial"
                font.pixelSize: 12

                MouseArea {
                    id: pageMouseArea
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.pageSelected(modelData)
                }
            }

            Rectangle {
                width: pageLabel.implicitWidth
                height: 2
                color: "#7547E8"
                opacity: root.activePage === modelData || pageMouseArea.containsMouse ? 1 : 0
            }
        }
    }
}
