import QtQuick

// Small line icon used by the home-page shortcuts.
Canvas {
    id: root

    property string iconName: "activities"
    property color iconColor: "#DCE4FF"

    implicitWidth: 34
    implicitHeight: 34
    antialiasing: true

    onIconNameChanged: requestPaint()
    onIconColorChanged: requestPaint()

    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        ctx.scale(width / 34, height / 34)
        ctx.strokeStyle = root.iconColor
        ctx.fillStyle = root.iconColor
        ctx.lineWidth = 1.8
        ctx.lineCap = "round"
        ctx.lineJoin = "round"

        if (root.iconName === "learning") {
            ctx.beginPath()
            ctx.moveTo(2, 12)
            ctx.lineTo(17, 4)
            ctx.lineTo(32, 12)
            ctx.lineTo(17, 20)
            ctx.closePath()
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(8, 16)
            ctx.lineTo(8, 25)
            ctx.quadraticCurveTo(17, 31, 26, 25)
            ctx.lineTo(26, 16)
            ctx.stroke()
            ctx.beginPath()
            ctx.moveTo(31, 13)
            ctx.lineTo(31, 24)
            ctx.stroke()
        } else if (root.iconName === "routines") {
            ctx.beginPath()
            ctx.arc(17, 17, 11, Math.PI * 0.12, Math.PI * 0.88)
            ctx.moveTo(28, 5)
            ctx.lineTo(28, 12)
            ctx.lineTo(21, 12)
            ctx.stroke()
            ctx.beginPath()
            ctx.arc(17, 17, 11, Math.PI * 1.12, Math.PI * 1.88)
            ctx.moveTo(6, 29)
            ctx.lineTo(6, 22)
            ctx.lineTo(13, 22)
            ctx.stroke()
        } else {
            ctx.beginPath()
            ctx.roundedRect(4, 6, 26, 24, 3, 3)
            ctx.moveTo(4, 12)
            ctx.lineTo(30, 12)
            ctx.moveTo(10, 3)
            ctx.lineTo(10, 9)
            ctx.moveTo(24, 3)
            ctx.lineTo(24, 9)
            ctx.stroke()
            if (root.iconName === "activities") {
                ctx.beginPath()
                ctx.moveTo(10, 21)
                ctx.lineTo(14, 25)
                ctx.lineTo(24, 16)
                ctx.stroke()
            } else {
                ctx.fillRect(9, 16, 4, 4)
                ctx.fillRect(16, 16, 4, 4)
                ctx.fillRect(23, 16, 4, 4)
                ctx.fillRect(9, 23, 4, 4)
                ctx.fillRect(16, 23, 4, 4)
                ctx.fillRect(23, 23, 4, 4)
            }
        }
    }
}
