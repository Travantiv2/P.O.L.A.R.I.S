import QtQuick

// Draw a compact progress arc and its data-driven percentage.
Item {
    id: root

    property real value: 0
    property color accentColor: "#7547E8"
    property bool lightTheme: false

    implicitWidth: 92
    implicitHeight: 92

    Canvas {
        anchors.fill: parent
        antialiasing: true
        property real requestedValue: root.value
        property color requestedAccent: root.accentColor
        property bool requestedLightTheme: root.lightTheme

        onRequestedValueChanged: requestPaint()
        onRequestedAccentChanged: requestPaint()
        onRequestedLightThemeChanged: requestPaint()

        onPaint: {
            var ctx = getContext("2d")
            var center = width / 2
            var radius = Math.min(width, height) / 2 - 4
            ctx.reset()
            ctx.lineWidth = 5
            ctx.lineCap = "round"
            ctx.strokeStyle = root.lightTheme ? "#D5D9EA" : "#27325B"
            ctx.beginPath()
            ctx.arc(center, center, radius, 0, Math.PI * 2)
            ctx.stroke()
            ctx.strokeStyle = requestedAccent
            ctx.beginPath()
            ctx.arc(center, center, radius, -Math.PI / 2,
                    -Math.PI / 2 + Math.PI * 2 * Math.max(0, Math.min(100, requestedValue)) / 100)
            ctx.stroke()
        }

        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
    }

    Text {
        anchors.centerIn: parent
        text: Math.round(root.value) + "%"
        color: root.lightTheme ? "#252B4A" : "#FFFFFF"
        font.family: "Arial"
        font.pixelSize: 20
        font.bold: true
    }
}
