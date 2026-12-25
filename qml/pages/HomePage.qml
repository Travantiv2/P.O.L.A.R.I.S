import QtQuick

// Full home screen: nebula background, neon frame, header, clock, greeting,
// shortcuts, compass emblem and voice bar. It is laid out at design size and
// scaled to fit. Set showChrome to false if your window already draws the
// background, header and voice bar.
Item {
    id: root

    property string currentDate: ""
    property string currentTime: ""
    property string userName: "Travanti"
    property color accentColor: "#7547E8"
    property bool lightTheme: false
    property bool showChrome: true
    property bool listening: false
    property bool animationsEnabled: true
    readonly property bool animating: animationsEnabled && visible
    property string statusText: "I'm ready when you are."
    signal pageSelected(string page)
    signal micRequested()

    readonly property string clockText: currentTime.replace(/^0/, "")
    readonly property var clockParts: clockText.split(" ")

    function greetingText(tick) {
        // "tick" makes the binding refresh whenever the clock changes.
        var text = String(systemController.get_greeting()).replace(/[.!]\s*$/, "")
        if (userName !== "" && text.indexOf(userName) < 0 && text.indexOf(",") < 0)
            text += ", " + userName
        return text + "."
    }

    // Solid backdrop behind any letterboxed area.
    Rectangle {
        anchors.fill: parent
        visible: root.showChrome
        color: root.lightTheme ? "#E9ECFA" : "#03041A"
    }

    Item {
        id: screen
        width: root.showChrome ? 885 : 850
        height: root.showChrome ? 520 : 395
        scale: Math.min(root.width / width, root.height / height)
        anchors.centerIn: parent

        // Shifts the artwork up into the space the old title tab used.
        Item {
        id: content
        width: parent.width
        height: 568
        y: root.showChrome ? -36 : 0

        // ---------- Sky and frame ----------
        Canvas {
            id: sky
            visible: root.showChrome
            width: 1770
            height: 1136
            scale: 0.5
            transformOrigin: Item.TopLeft

            property bool light: root.lightTheme
            onLightChanged: requestPaint()

            function framePath(ctx) {
                ctx.beginPath()
                ctx.moveTo(32, 48)
                ctx.lineTo(852, 48)
                ctx.lineTo(870, 66)
                ctx.lineTo(870, 529)
                ctx.lineTo(852, 547)
                ctx.lineTo(32, 547)
                ctx.lineTo(14, 529)
                ctx.lineTo(14, 66)
                ctx.closePath()
            }

            function glow(ctx, x, y, r, rgb, alpha) {
                var g = ctx.createRadialGradient(x, y, 0, x, y, r)
                g.addColorStop(0, "rgba(" + rgb + "," + alpha + ")")
                g.addColorStop(1, "rgba(" + rgb + ",0)")
                ctx.fillStyle = g
                ctx.fillRect(x - r, y - r, r * 2, r * 2)
            }

            onPaint: {
                var ctx = getContext("2d")
                ctx.reset()
                ctx.scale(2, 2)

                // Repeatable random numbers keep the stars in place.
                var seed = 7
                function rnd() {
                    seed = (seed * 16807) % 2147483647
                    return seed / 2147483647
                }

                ctx.save()
                framePath(ctx)
                var base = ctx.createLinearGradient(0, 48, 0, 547)
                base.addColorStop(0, light ? "#F4F5FF" : "#070930")
                base.addColorStop(1, light ? "#DFE3F8" : "#04051A")
                ctx.fillStyle = base
                ctx.fill()
                ctx.clip()

                // Soft nebula on the right, so the text side stays clean.
                // x, y, radius, color, strength
                var clouds = [[500, 130, 130, "120,50,235", 0.22],
                              [610, 205, 170, "90,45,220", 0.20],
                              [770, 115, 190, "45,85,255", 0.24],
                              [850, 80, 100, "170,70,255", 0.20],
                              [870, 547, 330, "55,35,190", 0.18]]
                for (var c = 0; c < clouds.length; c++)
                    glow(ctx, clouds[c][0], clouds[c][1], clouds[c][2], clouds[c][3],
                         light ? clouds[c][4] * 0.5 : clouds[c][4])

                for (var n = 0; n < 110; n++) {
                    var size = rnd() > 0.93 ? 1.8 : 0.9
                    ctx.fillStyle = light ? "rgba(80,80,170,0.3)"
                                          : "rgba(200,210,255," + (0.15 + rnd() * 0.5) + ")"
                    ctx.fillRect(14 + rnd() * 856, 48 + rnd() * 499, size, size)
                }
                ctx.restore()

                // Neon border: wide faint strokes under a thin bright one.
                var strokes = [[10, "rgba(80,50,255,0.16)"], [5, "rgba(90,60,255,0.35)"],
                               [1.5, "#8D7BFF"]]
                for (var s = 0; s < strokes.length; s++) {
                    framePath(ctx)
                    ctx.lineWidth = strokes[s][0]
                    ctx.strokeStyle = strokes[s][1]
                    ctx.stroke()
                }

            }
        }

        // ---------- Living sky ----------
        Repeater {
            model: [[330, 90], [420, 150], [468, 330], [520, 100], [560, 410],
                    [610, 75], [720, 430], [805, 140], [835, 300], [845, 420],
                    [300, 440], [480, 440]]

            delegate: Rectangle {
                id: twinkle
                required property var modelData
                required property int index
                visible: root.showChrome && !root.lightTheme
                x: modelData[0]
                y: modelData[1]
                width: 2.5
                height: 2.5
                radius: 1.25
                color: "#E6E9FF"
                opacity: 0.3

                SequentialAnimation on opacity {
                    running: root.animating && twinkle.visible
                    loops: Animation.Infinite
                    PauseAnimation { duration: (twinkle.index * 370) % 2300 }
                    NumberAnimation { to: 1; duration: 1100 }
                    NumberAnimation { to: 0.2; duration: 1600 }
                }
            }
        }

        Rectangle {
            id: comet
            visible: root.showChrome && !root.lightTheme
            width: 80
            height: 1.5
            rotation: 18
            opacity: 0
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: "#00AFA8FF" }
                GradientStop { position: 1.0; color: "#FFFFFF" }
            }

            SequentialAnimation {
                running: root.animating && comet.visible
                loops: Animation.Infinite
                onStopped: comet.opacity = 0
                PauseAnimation { duration: 8000 }
                ParallelAnimation {
                    NumberAnimation { target: comet; property: "x"; from: 300; to: 480; duration: 900 }
                    NumberAnimation { target: comet; property: "y"; from: 70; to: 128; duration: 900 }
                    SequentialAnimation {
                        NumberAnimation { target: comet; property: "opacity"; to: 0.75; duration: 250 }
                        NumberAnimation { target: comet; property: "opacity"; to: 0; duration: 650 }
                    }
                }
            }
        }

        // ---------- Header ----------
        Item {
            visible: root.showChrome
            anchors.fill: parent

            Glyph { x: 51; y: 64; width: 48; height: 48; kind: "star" }

            Text {
                x: 118
                y: 76
                text: "P.O.L.A.R.I.S."
                color: root.lightTheme ? "#202642" : "#E8EBFF"
                font.family: "Arial"
                font.pixelSize: 20
                font.letterSpacing: 2.5
            }

            Glyph {
                x: 741; y: 61; width: 28; height: 28; kind: "mic"
                ink: root.lightTheme ? "#303860" : "#E4E7FF"
                TapArea { onClicked: root.micRequested() }
            }

            Rectangle { x: 789; y: 64; width: 1; height: 24; color: "#7774C8" }

            Glyph {
                x: 808; y: 61; width: 28; height: 28; kind: "gear"
                ink: root.lightTheme ? "#303860" : "#E4E7FF"
                TapArea { onClicked: root.pageSelected("Settings") }
            }
        }

    Item {
        id: stage
        x: root.showChrome ? 23 : 0
        y: root.showChrome ? 85 : 0
        width: 850
        height: 395

        // ---------- North Star emblem ----------
        Item {
            id: emblem
            x: 674 - width / 2
            y: 154 - height / 2
            width: 420
            height: 320

            // Static art, painted at 2x so it stays sharp when scaled up.
            Canvas {
                width: emblem.width * 2
                height: emblem.height * 2
                scale: 0.5
                transformOrigin: Item.TopLeft
                antialiasing: true

                function ring(ctx, r, color, lineWidth, from, to) {
                    ctx.beginPath()
                    ctx.arc(0, 0, r, from === undefined ? 0 : from,
                            to === undefined ? 2 * Math.PI : to)
                    ctx.strokeStyle = color
                    ctx.lineWidth = lineWidth
                    ctx.stroke()
                }

                function orbit(ctx, rx, ry, color, lineWidth) {
                    ctx.beginPath()
                    ctx.ellipse(-rx, -ry, rx * 2, ry * 2)
                    ctx.strokeStyle = color
                    ctx.lineWidth = lineWidth
                    ctx.stroke()
                }

                onPaint: {
                    var ctx = getContext("2d")
                    ctx.reset()
                    ctx.scale(2, 2)
                    ctx.translate(width / 4, height / 4)

                    // Soft violet halo.
                    var halo = ctx.createRadialGradient(0, 0, 30, 0, 0, 150)
                    halo.addColorStop(0.0, "rgba(72, 54, 255, 0.45)")
                    halo.addColorStop(0.5, "rgba(62, 36, 210, 0.20)")
                    halo.addColorStop(1.0, "rgba(40, 20, 160, 0.0)")
                    ctx.fillStyle = halo
                    ctx.beginPath()
                    ctx.arc(0, 0, 150, 0, 2 * Math.PI)
                    ctx.fill()

                    // Fine concentric rings.
                    ring(ctx, 128, "rgba(105, 112, 255, 0.35)", 1)
                    ring(ctx, 113, "rgba(105, 112, 255, 0.20)", 1)
                    ring(ctx, 98, "rgba(125, 132, 255, 0.40)", 1)

                    // Tick marks around the dial.
                    ctx.strokeStyle = "rgba(140, 155, 255, 0.45)"
                    ctx.lineWidth = 1
                    ctx.beginPath()
                    for (var i = 0; i < 72; i++) {
                        var a = i * Math.PI / 36
                        ctx.moveTo(Math.cos(a) * 118, Math.sin(a) * 118)
                        ctx.lineTo(Math.cos(a) * 123, Math.sin(a) * 123)
                    }
                    ctx.stroke()

                    // Dark globe.
                    var globe = ctx.createRadialGradient(0, 0, 4, 0, 0, 74)
                    globe.addColorStop(0.0, "#3448D8")
                    globe.addColorStop(0.45, "#151B78")
                    globe.addColorStop(1.0, "#080A32")
                    ctx.fillStyle = globe
                    ctx.beginPath()
                    ctx.arc(0, 0, 74, 0, 2 * Math.PI)
                    ctx.fill()

                    // Glowing globe rim, brightest on the lower right.
                    ring(ctx, 75, "rgba(95, 75, 255, 0.18)", 12)
                    ring(ctx, 75, "rgba(120, 105, 255, 0.40)", 5)
                    ring(ctx, 74, "#B9C2FF", 1.5)
                    ring(ctx, 73, "rgba(178, 100, 255, 0.55)", 7, -0.35, 1.9)
                    ring(ctx, 74, "#F0E4FF", 2.5, -0.1, 1.4)

                    // Tilted orbits.
                    ctx.save()
                    ctx.rotate(-0.25)
                    ctx.translate(-10, 14)
                    orbit(ctx, 153, 46, "rgba(85, 90, 255, 0.20)", 8)
                    orbit(ctx, 153, 46, "rgba(165, 175, 255, 0.90)", 1.3)
                    orbit(ctx, 133, 34, "rgba(135, 125, 255, 0.55)", 1)
                    ctx.restore()
                }
            }

            // Stars travelling along the outer orbit.
            Item {
                id: orbitSpace
                x: emblem.width / 2
                y: emblem.height / 2
                rotation: -14.3

                property real phase: 0
                NumberAnimation on phase {
                    from: 0
                    to: 2 * Math.PI
                    duration: 18000
                    loops: Animation.Infinite
                    running: root.animating
                }

                Repeater {
                    model: [0, 2.4, 4.3]

                    delegate: Rectangle {
                        required property real modelData
                        width: 5
                        height: 5
                        radius: 2.5
                        color: "#E4E8FF"
                        x: -10 + 153 * Math.cos(orbitSpace.phase + modelData) - width / 2
                        y: 14 + 46 * Math.sin(orbitSpace.phase + modelData) - height / 2

                        Rectangle {
                            anchors.centerIn: parent
                            width: 13
                            height: 13
                            radius: 6.5
                            color: "#597C6CFF"
                        }
                    }
                }
            }

            // Eight-point compass star with a slow pulse.
            Canvas {
                width: 260
                height: 260
                anchors.centerIn: parent
                antialiasing: true

                // One point of the star, split into a light and a dark half.
                function point(ctx, angle, length, half, light, dark) {
                    ctx.save()
                    ctx.rotate(angle)
                    ctx.fillStyle = light
                    ctx.beginPath()
                    ctx.moveTo(0, 0)
                    ctx.lineTo(-half, -half)
                    ctx.lineTo(0, -length)
                    ctx.closePath()
                    ctx.fill()
                    ctx.fillStyle = dark
                    ctx.beginPath()
                    ctx.moveTo(0, 0)
                    ctx.lineTo(half, -half)
                    ctx.lineTo(0, -length)
                    ctx.closePath()
                    ctx.fill()
                    ctx.restore()
                }

                onPaint: {
                    var ctx = getContext("2d")
                    ctx.reset()
                    ctx.translate(width / 2, height / 2)
                    ctx.scale(2, 2)

                    for (var d = 0; d < 4; d++)
                        point(ctx, Math.PI / 4 + d * Math.PI / 2, 31, 6,
                              "#8FB4FF", "#3D55D8")
                    for (var m = 0; m < 4; m++)
                        point(ctx, m * Math.PI / 2, m % 2 === 0 ? 55 : 50, 9,
                              "#F4F8FF", "#5C86F5")

                    var core = ctx.createRadialGradient(0, 0, 0, 0, 0, 15)
                    core.addColorStop(0.0, "rgba(255, 255, 255, 1.0)")
                    core.addColorStop(0.35, "rgba(150, 195, 255, 0.75)")
                    core.addColorStop(1.0, "rgba(80, 110, 255, 0.0)")
                    ctx.fillStyle = core
                    ctx.beginPath()
                    ctx.arc(0, 0, 15, 0, 2 * Math.PI)
                    ctx.fill()
                }

                // Displayed at half size for crisp edges.
                SequentialAnimation on scale {
                    loops: Animation.Infinite
                    running: root.animating
                    NumberAnimation { from: 0.5; to: 0.525; duration: 2400; easing.type: Easing.InOutSine }
                    NumberAnimation { from: 0.525; to: 0.5; duration: 2400; easing.type: Easing.InOutSine }
                }
            }
        }

        // ---------- Clock and date ----------
        Text {
            id: timeText
            x: 33
            y: 66
            text: root.clockParts[0] || ""
            color: root.lightTheme ? "#202642" : "#F1F3FF"
            font.family: "Arial"
            font.pixelSize: 51
        }

        Text {
            anchors.left: timeText.right
            anchors.leftMargin: 10
            anchors.baseline: timeText.baseline
            text: root.clockParts.length > 1 ? root.clockParts[1].toUpperCase() : ""
            color: timeText.color
            font.family: "Arial"
            font.pixelSize: 33
        }

        Text {
            x: 33
            y: 128
            text: root.currentDate
            color: root.lightTheme ? "#505A7A" : "#D6DAF5"
            font.family: "Arial"
            font.pixelSize: 20
        }

        // ---------- Greeting ----------
        Rectangle {
            x: 33
            y: 173
            width: 4
            height: 59
            radius: 2
            color: root.accentColor

            // Glow behind the accent bar.
            Rectangle {
                anchors.centerIn: parent
                width: 12
                height: parent.height + 6
                radius: 6
                color: root.accentColor
                opacity: 0.25
                z: -1
            }
        }

        Text {
            x: 64
            y: 172
            width: 420
            text: root.greetingText(root.currentTime)
            color: root.lightTheme ? "#252B4A" : "#F0F0FF"
            font.family: "Georgia"
            font.pixelSize: 26
            font.italic: true
            fontSizeMode: Text.HorizontalFit
            minimumPixelSize: 18
        }

        Text {
            x: 64
            y: 209
            text: "Let's make it productive."
            color: root.lightTheme ? "#4E5878" : "#D0D4F0"
            font.family: "Arial"
            font.pixelSize: 16
        }

        // ---------- Shortcuts ----------
        Repeater {
            model: [
                { label: "Learning", page: "Learning", icon: "learning", center: 84 },
                { label: "Activities", page: "Activities", icon: "activities", center: 189 },
                { label: "Routines", page: "Routines", icon: "routines", center: 295 },
                { label: "Scheduling", page: "Scheduling", icon: "schedule", center: 401 }
            ]

            delegate: Item {
                id: shortcut
                required property var modelData
                readonly property bool active: pointer.containsMouse || activeFocus

                x: modelData.center - width / 2
                y: 251
                width: 90
                height: 86
                activeFocusOnTab: true
                required property int index

                SequentialAnimation on opacity {
                    running: root.animationsEnabled
                    PropertyAction { value: 0 }
                    PauseAnimation { duration: 150 + shortcut.index * 90 }
                    NumberAnimation { to: 1; duration: 350; easing.type: Easing.OutCubic }
                }

                Keys.onReturnPressed: root.pageSelected(modelData.page)
                Keys.onEnterPressed: root.pageSelected(modelData.page)
                Keys.onSpacePressed: root.pageSelected(modelData.page)

                Item {
                    width: 60
                    height: 60
                    anchors.horizontalCenter: parent.horizontalCenter
                    scale: pointer.pressed ? 0.96 : shortcut.active ? 1.07 : 1.0

                    Behavior on scale {
                        NumberAnimation { duration: 170; easing.type: Easing.OutCubic }
                    }

                    // Outer glow.
                    Rectangle {
                        anchors.centerIn: parent
                        width: 68
                        height: 68
                        radius: 34
                        color: "transparent"
                        border.width: 4
                        border.color: "#6656FF"
                        opacity: shortcut.active ? 0.42 : 0.16

                        Behavior on opacity {
                            NumberAnimation { duration: 140 }
                        }
                    }

                    Rectangle {
                        anchors.fill: parent
                        radius: width / 2
                        border.width: 1.5
                        border.color: shortcut.active ? "#B1A8FF" : "#6D68D8"
                        gradient: Gradient {
                            GradientStop { position: 0.0; color: shortcut.active ? "#35288A" : "#1D1757" }
                            GradientStop { position: 1.0; color: shortcut.active ? "#1B1658" : "#0B0A2E" }
                        }
                    }

                    Canvas {
                        anchors.centerIn: parent
                        width: 64
                        height: 64
                        scale: 0.5
                        antialiasing: true

                        onPaint: {
                            var ctx = getContext("2d")
                            var icon = shortcut.modelData.icon
                            var ink = "#D5D6FF"
                            var hole = "#17134A"
                            ctx.reset()
                            ctx.scale(2, 2)
                            ctx.fillStyle = ink
                            ctx.strokeStyle = ink
                            ctx.lineCap = "round"
                            ctx.lineJoin = "round"

                            if (icon === "learning") {
                                // Mortarboard.
                                ctx.beginPath()
                                ctx.moveTo(2, 12)
                                ctx.lineTo(16, 5)
                                ctx.lineTo(30, 12)
                                ctx.lineTo(16, 19)
                                ctx.closePath()
                                ctx.fill()
                                ctx.beginPath()
                                ctx.moveTo(8, 17)
                                ctx.lineTo(16, 21)
                                ctx.lineTo(24, 17)
                                ctx.lineTo(24, 23)
                                ctx.quadraticCurveTo(16, 29, 8, 23)
                                ctx.closePath()
                                ctx.fill()
                                ctx.lineWidth = 2
                                ctx.beginPath()
                                ctx.moveTo(29, 13)
                                ctx.lineTo(29, 22)
                                ctx.stroke()
                            } else if (icon === "routines") {
                                // Two arrows chasing each other.
                                ctx.lineWidth = 2.6
                                ctx.beginPath()
                                ctx.arc(16, 16, 10, 1.1 * Math.PI, 1.82 * Math.PI)
                                ctx.stroke()
                                ctx.beginPath()
                                ctx.arc(16, 16, 10, 0.1 * Math.PI, 0.82 * Math.PI)
                                ctx.stroke()
                                ctx.beginPath()
                                ctx.moveTo(25, 4)
                                ctx.lineTo(25, 11)
                                ctx.lineTo(18, 11)
                                ctx.moveTo(7, 28)
                                ctx.lineTo(7, 21)
                                ctx.lineTo(14, 21)
                                ctx.stroke()
                            } else {
                                // Filled calendar.
                                ctx.beginPath()
                                ctx.roundedRect(4, 6, 24, 23, 4, 4)
                                ctx.fill()
                                ctx.lineWidth = 3
                                ctx.beginPath()
                                ctx.moveTo(10, 3)
                                ctx.lineTo(10, 7)
                                ctx.moveTo(22, 3)
                                ctx.lineTo(22, 7)
                                ctx.stroke()
                                ctx.fillStyle = hole
                                ctx.fillRect(7, 12, 18, 14)
                                ctx.fillStyle = ink
                                if (icon === "activities") {
                                    ctx.fillRect(10, 19, 3, 5)
                                    ctx.fillRect(15, 15, 3, 9)
                                    ctx.fillRect(20, 17, 3, 7)
                                } else {
                                    for (var row = 0; row < 2; row++)
                                        for (var col = 0; col < 3; col++)
                                            ctx.fillRect(9 + col * 5.5, 15 + row * 6, 3, 3)
                                }
                            }
                        }
                    }

                    MouseArea {
                        id: pointer
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.pageSelected(shortcut.modelData.page)
                    }
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 67
                    text: shortcut.modelData.label
                    color: root.lightTheme ? "#414A6A" : "#E0E3FA"
                    font.family: "Arial"
                    font.pixelSize: 15
                }
            }
        }
    }

        // ---------- Voice bar ----------
        Item {
            visible: root.showChrome
            anchors.fill: parent

            Rectangle {
                x: 123; y: 470; width: 737; height: 64; radius: 14
                color: root.lightTheme ? "#CCFFFFFF" : "#B8090B30"
                border.width: 1
                border.color: "#5048B8"
            }

            Text {
                x: 145
                anchors.verticalCenter: voiceMic.verticalCenter
                width: 480
                elide: Text.ElideRight
                text: root.statusText
                color: root.lightTheme ? "#252B4A" : "#E0E3FA"
                font.family: "Arial"
                font.pixelSize: 15
            }

            // Waveform. It moves while "listening" is true.
            Row {
                x: 655
                y: 482
                height: 40
                spacing: 3

                Repeater {
                    model: [3, 5, 10, 7, 15, 9, 22, 28, 17, 24, 11, 14, 6, 9, 4, 3]

                    delegate: Rectangle {
                        id: bar
                        required property int modelData
                        required property int index
                        property real level: 1
                        anchors.verticalCenter: parent.verticalCenter
                        width: 3
                        radius: 1.5
                        height: Math.max(3, modelData * level)
                        color: "#9C7BFF"

                        SequentialAnimation on level {
                            running: root.listening && root.visible
                            loops: Animation.Infinite
                            onStopped: bar.level = 1
                            NumberAnimation { to: 0.3; duration: 220 + (bar.index % 5) * 60 }
                            NumberAnimation { to: 1.3; duration: 260 + (bar.index % 3) * 80 }
                        }
                    }
                }
            }

            // Compass orb.
            Rectangle {
                x: 37; y: 464; width: 76; height: 76; radius: 38
                color: "#336A4CFF"

                Rectangle {
                    anchors.centerIn: parent
                    width: 66; height: 66; radius: 33
                    color: "#12106A"
                    border.width: 3
                    border.color: "#8B6CFF"

                    Rectangle {
                        anchors.centerIn: parent
                        width: 46; height: 46; radius: 23
                        color: "transparent"
                        border.width: 1
                        border.color: "#7F9BFF"
                    }

                    Glyph { anchors.centerIn: parent; width: 46; height: 46; kind: "star" }
                }
            }

            // Microphone button.
            Rectangle {
                id: voiceMic
                x: 782; y: 471; width: 62; height: 62; radius: 31
                color: root.listening ? "#5530A8FF" : "#2A30A8FF"

                Rectangle {
                    anchors.centerIn: parent
                    width: 52; height: 52; radius: 26
                    color: "#0E1C78"
                    border.width: 3
                    border.color: "#3F9BFF"

                    Glyph { anchors.centerIn: parent; width: 28; height: 28; kind: "mic" }
                }

                TapArea { onClicked: root.micRequested() }
            }
        }
        }
    }

    // Clickable area used by the header and voice bar.
    component TapArea: MouseArea {
        anchors.fill: parent
        anchors.margins: -6
        cursorShape: Qt.PointingHandCursor
    }

    // Small vector icons, drawn on a 28 x 28 grid at any size.
    component Glyph: Canvas {
        id: glyph
        property string kind: "star"
        property color ink: "#E4E7FF"
        antialiasing: true
        onInkChanged: requestPaint()

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.scale(width / 28, height / 28)
            ctx.strokeStyle = ink
            ctx.fillStyle = ink
            ctx.lineWidth = 2.2
            ctx.lineCap = "round"

            if (kind === "mic") {
                ctx.beginPath()
                ctx.roundedRect(10, 3, 8, 14, 4, 4)
                ctx.fill()
                ctx.beginPath()
                ctx.arc(14, 13, 8, 0, Math.PI)
                ctx.moveTo(14, 21)
                ctx.lineTo(14, 25)
                ctx.stroke()
            } else if (kind === "gear") {
                ctx.beginPath()
                ctx.arc(14, 14, 7, 0, 2 * Math.PI)
                ctx.stroke()
                ctx.lineWidth = 3.5
                ctx.beginPath()
                for (var i = 0; i < 8; i++) {
                    var a = i * Math.PI / 4
                    ctx.moveTo(14 + Math.cos(a) * 8, 14 + Math.sin(a) * 8)
                    ctx.lineTo(14 + Math.cos(a) * 11, 14 + Math.sin(a) * 11)
                }
                ctx.stroke()
            } else {
                ctx.fillStyle = "#A9C8FF"
                ctx.beginPath()
                for (var p = 0; p < 16; p++) {
                    var angle = p * Math.PI / 8 - Math.PI / 2
                    var r = p % 4 === 0 ? 14 : p % 2 === 0 ? 8 : 3
                    ctx.lineTo(14 + Math.cos(angle) * r, 14 + Math.sin(angle) * r)
                }
                ctx.closePath()
                ctx.fill()
            }
        }
    }
}
