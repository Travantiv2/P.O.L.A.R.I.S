import QtQuick

// NEW: space background + neon frame. Put each page's content inside it.
Rectangle {
    id: root
    default property alias content: holder.data
    property color accentColor: "#7547E8"
    color: "#050718"

    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            var c = getContext("2d"), w = width, h = height
            c.reset()
            function cloud(x, y, r, rgb, a) {
                var g = c.createRadialGradient(x, y, 0, x, y, r)
                g.addColorStop(0, "rgba(" + rgb + "," + a + ")")
                g.addColorStop(1, "rgba(" + rgb + ",0)")
                c.fillStyle = g
                c.fillRect(x - r, y - r, r * 2, r * 2)
            }
            // Nebula ribbon across the upper right
            var pts = [[.55,.13],[.60,.18],[.65,.27],[.70,.32],[.76,.25],[.82,.19],[.89,.16]]
            for (var i = 0; i < pts.length; ++i) {
                cloud(w * pts[i][0], h * pts[i][1], w * .10, i < 4 ? "145,55,235" : "45,85,235", .24)
                cloud(w * pts[i][0], h * pts[i][1], w * .035, "190,120,255", .22)
            }
            // Fixed pseudo-random stars, denser along the ribbon
            function rnd(n) { var v = Math.sin(n * 91.7) * 43758.5; return v - Math.floor(v) }
            for (var s = 0; s < 260; ++s) {
                var near = s % 2 === 0, p = pts[s % pts.length]
                var x = near ? w * (p[0] + (rnd(s) - .5) * .12) : w * rnd(s)
                var y = near ? h * (p[1] + (rnd(s + 500) - .5) * .14) : h * rnd(s + 500)
                c.globalAlpha = .2 + .7 * rnd(s + 900)
                c.fillStyle = "#C9D2FF"
                c.fillRect(x, y, s % 17 === 0 ? 2 : 1, s % 17 === 0 ? 2 : 1)
            }
            c.globalAlpha = 1
            // Chamfered neon frame
            var m = 8, k = 16
            c.beginPath()
            c.moveTo(m + k, m); c.lineTo(w - m - k, m); c.lineTo(w - m, m + k)
            c.lineTo(w - m, h - m - k); c.lineTo(w - m - k, h - m); c.lineTo(m + k, h - m)
            c.lineTo(m, h - m - k); c.lineTo(m, m + k); c.closePath()
            c.shadowColor = root.accentColor
            c.shadowBlur = 14
            c.strokeStyle = "#5B45E8"
            c.lineWidth = 2
            c.stroke()
        }
    }

    Item {
        id: holder
        anchors.fill: parent
        anchors.margins: 22
    }
}
