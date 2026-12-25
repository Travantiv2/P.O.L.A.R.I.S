import QtQuick

// Eight-point compass star used by the brand, command orb and emblem.
Canvas {
    implicitWidth: 42
    implicitHeight: 42
    onPaint: {
        var ctx = getContext("2d"), c = width / 2
        ctx.reset()
        ctx.translate(c, height / 2)
        function points(len, waist, turn) {
            for (var i = 0; i < 4; ++i) {
                ctx.save()
                ctx.rotate(turn + i * Math.PI / 2)
                for (var side = -1; side <= 1; side += 2) {
                    ctx.fillStyle = side < 0 ? "#F2FBFF" : "#62A8FF"
                    ctx.beginPath()
                    ctx.moveTo(0, 0)
                    ctx.lineTo(side * waist, -waist)
                    ctx.lineTo(0, -len)
                    ctx.closePath()
                    ctx.fill()
                }
                ctx.restore()
            }
        }
        points(c * 0.62, c * 0.11, Math.PI / 4)
        points(c * 0.98, c * 0.16, 0)
    }
}
