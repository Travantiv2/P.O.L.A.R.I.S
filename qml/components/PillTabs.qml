import QtQuick
import QtQuick.Effects

// Compact pill selector for page-local views.
Row {
    id: root

    property var tabs: []
    property string currentTab: ""
    property color accentColor: "#7547E8"
    signal selected(string tab)

    spacing: 10

    Repeater {
        model: root.tabs

        delegate: Rectangle {
            required property string modelData
            readonly property bool active: root.currentTab === modelData
            implicitWidth: Math.max(82, tabText.implicitWidth + 32)
            height: 30
            radius: 10
            color: active ? root.accentColor : tabArea.containsMouse ? "#18214F" : "#0D1334"
            border.color: active ? Qt.lighter(root.accentColor, 1.4) : "#2D3A72"
            Behavior on color { ColorAnimation { duration: 180 } }
            layer.enabled: active
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: root.accentColor
                shadowBlur: 0.8
            }

            Text {
                id: tabText
                anchors.centerIn: parent
                text: modelData
                color: parent.active ? "#FFFFFF" : "#BCC5E8"
                font.family: "Arial"
                font.pixelSize: 11
            }

            MouseArea {
                id: tabArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.selected(modelData)
            }
        }
    }
}
