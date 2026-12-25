import QtQuick
import QtQuick.Controls

// Shared accent button used by page forms and quick actions.
Button {
    id: root

    property color accentColor: "#7547E8"
    property bool outlined: false

    implicitHeight: 32
    implicitWidth: Math.max(90, label.implicitWidth + 24)
    padding: 10

    contentItem: Text {
        id: label
        text: root.text
        color: root.enabled ? "#F7F8FF" : "#77809E"
        font.family: "Arial"
        font.pixelSize: 11
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        radius: 9
        color: root.outlined
               ? (root.hovered ? "#17204B" : "#0A1025")
               : (root.hovered ? Qt.lighter(root.accentColor, 1.18) : root.accentColor)
        border.color: root.outlined ? root.accentColor : Qt.lighter(root.accentColor, 1.1)
        border.width: 1
        opacity: root.enabled ? 1 : 0.55
    }
}
