import QtQuick
import QtQuick.Controls
import QtQuick.Effects

// Shared accent button used by page forms and quick actions.
Button {
    id: root

    property color accentColor: "#7547E8"
    property bool outlined: false
    property string iconText: ""   // optional glyph, e.g. "+" or "▶"

    implicitHeight: 34
    implicitWidth: Math.max(96, label.implicitWidth + 32)
    padding: 8
    scale: down ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 90 } }

    contentItem: Text {
        id: label
        text: root.iconText ? root.iconText + "   " + root.text : root.text
        color: root.enabled ? "#F7F8FF" : "#8A93B4"
        font.family: "Arial"
        font.pixelSize: 12
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        radius: 10
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop {
                position: 0
                color: root.outlined ? (root.hovered ? "#1D2862" : "#0D1435")
                                     : Qt.lighter(root.accentColor, root.hovered ? 1.15 : 0.95)
            }
            GradientStop {
                position: 1
                color: root.outlined ? (root.hovered ? "#1D2862" : "#0D1435")
                                     : Qt.lighter(root.accentColor, root.hovered ? 1.35 : 1.18)
            }
        }
        border.color: root.visualFocus ? "#FFFFFF"
                    : root.outlined ? "#3B4A91" : Qt.lighter(root.accentColor, 1.4)
        opacity: root.enabled ? 1 : 0.55
        layer.enabled: root.enabled && (!root.outlined || root.hovered)
        layer.effect: MultiEffect {
            shadowEnabled: true
            shadowColor: root.accentColor
            shadowBlur: 0.7
        }
    }
}
