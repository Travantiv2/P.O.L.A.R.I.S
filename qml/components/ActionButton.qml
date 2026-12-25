import QtQuick
import QtQuick.Controls.Basic

// Accent button for forms and quick actions.
Button {
    id: root
    property color accentColor: "#7547E8"
    property bool outlined: false
    property string glyph: ""      // optional, e.g. "+" or "▶"
    implicitHeight: 32
    implicitWidth: Math.max(90, content.implicitWidth + 28)
    padding: 6
    scale: down ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 90 } }
    HoverHandler { cursorShape: Qt.PointingHandCursor }

    contentItem: Item {
        implicitWidth: content.implicitWidth
        Row {
            id: content
            anchors.centerIn: parent
            spacing: 8
            opacity: root.enabled ? 1 : 0.5
            Text {
                text: root.glyph
                visible: text !== ""
                color: "#DCD7FF"
                font.pixelSize: 13
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: root.text
                width: Math.min(implicitWidth, root.availableWidth - (root.glyph ? 22 : 0))
                elide: Text.ElideRight
                color: "#F7F8FF"
                font.family: "Arial"
                font.pixelSize: 11
            }
        }
    }
    background: Rectangle {
        radius: root.outlined ? height / 2 : 8
        opacity: root.enabled ? 1 : 0.5
        border.width: root.visualFocus ? 2 : 1
        border.color: root.visualFocus || root.hovered ? "#B4A0FF" : root.outlined ? "#3D438F" : Qt.lighter(root.accentColor, 1.25)
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: root.outlined ? (root.hovered ? "#1C2458" : "#0D1330") : Qt.lighter(root.accentColor, root.hovered ? 1.2 : 1) }
            GradientStop { position: 1; color: root.outlined ? (root.hovered ? "#24235F" : "#111438") : Qt.darker(root.accentColor, root.hovered ? 1 : 1.2) }
        }
    }
}
