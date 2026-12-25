import QtQuick

// Starfield, nebula and neon frame behind every page.
Rectangle {
    id: root
    default property alias content: body.data
    color: "#040616"

    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"), w = width, h = height
            c.reset()
            function cloud(x, y, r, color) {
                var g = c.createRadialGradient(x, y, 0, x, y, r)
                g.addColorStop(0, color)
                g.addColorStop(1, "transparent")
                c.fillStyle = g
                c.fillRect(x - r, y - r, 2 * r, 2 * r)
            }
            cloud(w * 0.56, h * 0.17, w * 0.14, "#668B35E8")
            cloud(w * 0.66, h * 0.29, w * 0.13, "#554A32D8")
            cloud(w * 0.81, h * 0.17, w * 0.17, "#55205BE8")
            cloud(w * 0.5, h, w * 0.6, "#33281A90")
            // Fixed pseudo-random stars, denser near the top right.
            function rnd(n) { var v = Math.sin(n * 91.7) * 43758.5; return v - Math.floor(v) }
            for (var i = 0; i < 260; ++i) {
                var near = i < 150
                var x = near ? w * (0.45 + rnd(i) * 0.5) : w * rnd(i)
                var y = near ? h * (0.08 + rnd(i + 500) * 0.32) : h * rnd(i + 500)
                c.fillStyle = rnd(i + 900) > 0.9 ? "#E8E4FF" : "#667B83D8"
                c.fillRect(x, y, rnd(i + 300) * 1.8, rnd(i + 300) * 1.8)
            }
            // Cut-corner frame with a soft outer stroke.
            function frame(width_, color) {
                var m = 7, k = 16
                c.beginPath()
                c.moveTo(m + k, m); c.lineTo(w - m - k, m); c.lineTo(w - m, m + k)
                c.lineTo(w - m, h - m - k); c.lineTo(w - m - k, h - m); c.lineTo(m + k, h - m)
                c.lineTo(m, h - m - k); c.lineTo(m, m + k); c.closePath()
                c.lineWidth = width_; c.strokeStyle = color; c.stroke()
            }
            frame(8, "#304B32FF")
            frame(1.5, "#7562FF")
        }
    }
    Item {
        id: body
        anchors { fill: parent; margins: 24 }
    }
}
