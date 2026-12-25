import QtQuick
import QtQuick.Layouts

// Compact icon, title, and subtitle shared by organizer pages.
RowLayout {
    id: root

    property string iconName: "activities"
    property string title: ""
    property string subtitle: ""
    property color accentColor: "#7547E8"
    property bool lightTheme: false

    spacing: 10
    implicitHeight: 44

    Canvas {
        id: headingIcon
        Layout.preferredWidth: 38
        Layout.preferredHeight: 38
        antialiasing: true

        property string requestedIcon: root.iconName
        property color requestedAccent: root.accentColor

        onRequestedIconChanged: requestPaint()
        onRequestedAccentChanged: requestPaint()

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.scale(width / 40, height / 40)
            ctx.strokeStyle = Qt.lighter(root.accentColor, 1.35)
            ctx.fillStyle = Qt.lighter(root.accentColor, 1.15)
            ctx.lineWidth = 2.4
            ctx.lineCap = "round"
            ctx.lineJoin = "round"

            if (root.iconName === "learning") {
                ctx.beginPath()
                ctx.moveTo(3, 13)
                ctx.lineTo(20, 4)
                ctx.lineTo(37, 13)
                ctx.lineTo(20, 22)
                ctx.closePath()
                ctx.fill()
                ctx.beginPath()
                ctx.moveTo(9, 17)
                ctx.lineTo(9, 27)
                ctx.quadraticCurveTo(20, 35, 31, 27)
                ctx.lineTo(31, 17)
                ctx.stroke()
                ctx.beginPath()
                ctx.moveTo(36, 14)
                ctx.lineTo(36, 25)
                ctx.stroke()
            } else if (root.iconName === "routines") {
                ctx.beginPath()
                ctx.arc(20, 20, 13, Math.PI * 0.12, Math.PI * 0.88)
                ctx.moveTo(33, 6)
                ctx.lineTo(33, 15)
                ctx.lineTo(24, 15)
                ctx.stroke()
                ctx.beginPath()
                ctx.arc(20, 20, 13, Math.PI * 1.12, Math.PI * 1.88)
                ctx.moveTo(7, 34)
                ctx.lineTo(7, 25)
                ctx.lineTo(16, 25)
                ctx.stroke()
            } else if (root.iconName === "settings") {
                ctx.beginPath()
                for (var i = 0; i < 32; ++i) {
                    var angle = i * Math.PI / 16
                    var radius = i % 4 < 2 ? 15 : 11
                    ctx.lineTo(20 + Math.cos(angle) * radius,
                               20 + Math.sin(angle) * radius)
                }
                ctx.closePath()
                ctx.stroke()
                ctx.beginPath()
                ctx.arc(20, 20, 5, 0, Math.PI * 2)
                ctx.stroke()
            } else if (root.iconName === "insights") {
                ctx.beginPath()
                ctx.moveTo(5, 35)
                ctx.lineTo(5, 8)
                ctx.moveTo(5, 35)
                ctx.lineTo(36, 35)
                ctx.stroke()
                ctx.fillRect(10, 23, 6, 12)
                ctx.fillRect(19, 16, 6, 19)
                ctx.fillRect(28, 8, 6, 27)
            } else {
                ctx.beginPath()
                ctx.roundedRect(5, 7, 30, 28, 4, 4)
                ctx.moveTo(5, 14)
                ctx.lineTo(35, 14)
                ctx.moveTo(12, 4)
                ctx.lineTo(12, 10)
                ctx.moveTo(28, 4)
                ctx.lineTo(28, 10)
                ctx.stroke()
                if (root.iconName === "activities") {
                    ctx.beginPath()
                    ctx.moveTo(13, 25)
                    ctx.lineTo(18, 30)
                    ctx.lineTo(28, 19)
                    ctx.stroke()
                } else {
                    ctx.fillRect(11, 19, 4, 4)
                    ctx.fillRect(18, 19, 4, 4)
                    ctx.fillRect(25, 19, 4, 4)
                    ctx.fillRect(11, 26, 4, 4)
                    ctx.fillRect(18, 26, 4, 4)
                    ctx.fillRect(25, 26, 4, 4)
                }
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 2

        Text {
            text: root.title
            color: root.lightTheme ? "#252B4A" : "#F0F2FF"
            font.family: "Arial"
            font.pixelSize: 22
            font.bold: true
        }

        Text {
            text: root.subtitle
            color: root.lightTheme ? "#59617F" : "#AEB8D8"
            font.family: "Arial"
            font.pixelSize: 11
        }
    }
}
