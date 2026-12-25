import QtQuick

// Mic or gear icon button with a hover halo.
Item {
    id: root
    property string name: "mic"
    property color color: "#D5DEFF"
    signal clicked()
    implicitWidth: 34
    implicitHeight: 34
    activeFocusOnTab: true
    Keys.onReturnPressed: clicked()
    Keys.onSpacePressed: clicked()
    onColorChanged: art.requestPaint()

    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: "#7547E8"
        border.color: "#AFA4FF"
        border.width: root.activeFocus ? 1 : 0
        opacity: mouse.containsMouse || root.activeFocus ? 0.35 : 0
        Behavior on opacity { NumberAnimation { duration: 160 } }
    }
    Canvas {
        id: art
        anchors.centerIn: parent
        width: 22; height: 22
        rotation: root.name === "gear" && mouse.containsMouse ? 45 : 0
        Behavior on rotation { NumberAnimation { duration: 300; easing.type: Easing.OutCubic } }
        onPaint: {
            var c = getContext("2d")
            c.reset()
            c.strokeStyle = root.color
            c.lineWidth = 1.7
            c.lineCap = "round"
            c.lineJoin = "round"
            c.beginPath()
            if (root.name === "mic") {
                c.arc(11, 6, 3, Math.PI, 0)
                c.arc(11, 11, 3, 0, Math.PI)
                c.closePath()
                c.moveTo(5, 10)
                c.arc(11, 10, 6, Math.PI, 0, true)
                c.moveTo(11, 16); c.lineTo(11, 20)
                c.moveTo(8, 20); c.lineTo(14, 20)
            } else {
                for (var i = 0; i < 32; ++i) {
                    var a = i * Math.PI / 16, r = (i % 4 < 2) ? 9.5 : 7
                    c.lineTo(11 + Math.cos(a) * r, 11 + Math.sin(a) * r)
                }
                c.closePath()
                c.moveTo(14, 11)
                c.arc(11, 11, 3, 0, 2 * Math.PI)
            }
            c.stroke()
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
