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
            spacing: 6

            Text {
                text: modelData
                color: root.activePage === modelData || pageMouseArea.containsMouse
                       ? (root.lightTheme ? "#252B4A" : "#FFFFFF")
                       : (root.lightTheme ? "#59617F" : "#B7BBDA")
                font.family: "Arial"
                font.pixelSize: 12
                Behavior on color { ColorAnimation { duration: 150 } }

                MouseArea {
                    id: pageMouseArea
                    anchors.fill: parent
                    anchors.margins: -8
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.pageSelected(modelData)
                }
            }

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 2
                radius: 1
                color: "#8B6BFF"
                opacity: root.activePage === modelData ? 1 : pageMouseArea.containsMouse ? 0.5 : 0
                Behavior on opacity { NumberAnimation { duration: 180 } }
            }
        }
    }
}
