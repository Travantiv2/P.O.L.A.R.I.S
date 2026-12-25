import QtQuick
import QtQuick.Controls.Basic

// Shared accent button used by page forms and quick actions.
Button {
    id: root

    property color accentColor: "#5522EE"
    property bool outlined: false

    implicitHeight: 32
    implicitWidth: Math.max(90, label.implicitWidth + 24)
    padding: 8

    contentItem: Text {
        id: label
        text: root.text
        color: root.enabled ? "#FFFFFF" : "#8B93B5"
        font.family: "Arial"
        font.pixelSize: 12
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        radius: 9
        opacity: root.enabled ? 1 : 0.55
        border.color: root.outlined ? "#4A48A8" : Qt.lighter(root.accentColor, 1.3)
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop {
                position: 0
                color: root.outlined ? (root.hovered ? "#1B1F5C" : "#0B0E34")
                                     : Qt.darker(root.accentColor, root.hovered ? 1.05 : 1.3)
            }
            GradientStop {
                position: 1
                color: root.outlined ? (root.hovered ? "#1B1F5C" : "#0B0E34")
                                     : Qt.lighter(root.accentColor, root.hovered ? 1.2 : 1.0)
            }
        }
    }
}
