import QtQuick

Canvas {
    id: root
    property color lineColor: "#EEF1FF"
    implicitWidth: 22
    implicitHeight: 22
    onLineColorChanged: requestPaint()
    onPaint: {
        var ctx = getContext("2d")
        ctx.reset()
        ctx.scale(width / 22, height / 22)
        ctx.strokeStyle = root.lineColor
        ctx.fillStyle = root.lineColor
        ctx.lineWidth = 1.8
        ctx.lineCap = "round"
        ctx.beginPath()
        ctx.roundedRect(8, 2, 6, 12, 3, 3)
        ctx.fill()
        ctx.beginPath()
        ctx.arc(11, 10, 6, 0, Math.PI, false)
        ctx.moveTo(11, 16)
        ctx.lineTo(11, 20)
        ctx.moveTo(7, 20)
        ctx.lineTo(15, 20)
        ctx.stroke()
    }
}
