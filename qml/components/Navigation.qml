import QtQuick
import QtQuick.Layouts

RowLayout {
    id: root

    property string activePage: "Home"
    signal pageSelected(string page)

    spacing: 30

    Repeater {
        model: ["Home", "Learning", "Activities", "Routines", "Insights"]

        delegate: ColumnLayout {
            required property string modelData
            spacing: 6

            Text {
                id: pageLabel
                text: modelData
                color: root.activePage === modelData ? "#FFFFFF" : "#B7B5C9"
                font.pixelSize: 14

                MouseArea {
                    anchors.fill: parent
                    onClicked: root.pageSelected(modelData)
                }
            }

            Rectangle {
                width: pageLabel.implicitWidth
                height: 2
                color: "#7547E8"
                opacity: root.activePage === modelData ? 1 : 0
            }
        }
    }
}
