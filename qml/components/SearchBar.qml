import QtQuick
import QtQuick.Controls

// Persistent command and search field shared by every page.
Item {
    id: root

    property color accentColor: "#7547E8"
    property string placeholderText: "I'm ready when you are."
    signal submitted(string query)

    function focusInput() {
        queryInput.forceActiveFocus()
    }

    // Search field background and centered editable text.
    Rectangle {
        id: searchSurface
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 76
        anchors.rightMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        height: 58
        radius: 20
        color: "#080D21"
        border.color: "#455A9C"
        border.width: 1.5

        TextField {
            id: queryInput
            anchors.left: parent.left
            anchors.right: waveform.left
            anchors.leftMargin: 18
            anchors.rightMargin: 16
            anchors.verticalCenter: parent.verticalCenter
            height: parent.height
            placeholderText: root.placeholderText
            horizontalAlignment: TextInput.AlignHCenter
            verticalAlignment: TextInput.AlignVCenter
            selectByMouse: true
            color: "#C5CBE4"
            placeholderTextColor: "#AAB4D4"
            font.family: "Arial"
            font.pixelSize: 13
            leftPadding: 0
            rightPadding: 0
            topPadding: 0
            bottomPadding: 0
            background: Item {}

            onAccepted: {
                if (text.trim().length > 0)
                    root.submitted(text.trim())
            }
        }

        // Animated voice waveform decoration.
        Canvas {
            id: waveform
            anchors.right: microphone.left
            anchors.rightMargin: 22
            anchors.verticalCenter: parent.verticalCenter
            width: 82
            height: 26
            property real phase: 0

            onPaint: {
                var ctx = getContext("2d")
                var heights = [4, 8, 13, 7, 18, 24, 15, 8, 18, 22, 12, 6]
                ctx.clearRect(0, 0, width, height)
                ctx.fillStyle = "#8B83FF"
                for (var i = 0; i < heights.length; ++i) {
                    var barHeight = heights[i] * (0.72 + 0.28 * Math.sin(phase + i * 0.55))
                    ctx.fillRect(i * 6.5, (height - barHeight) / 2, 3, barHeight)
                }
            }

            Timer {
                interval: 110
                running: root.visible
                repeat: true
                onTriggered: {
                    waveform.phase += 0.38
                    waveform.requestPaint()
                }
            }
        }

        // Microphone button focuses the text field until voice capture is added.
        Rectangle {
            id: microphone
            width: 46
            height: 46
            anchors.right: parent.right
            anchors.rightMargin: 5
            anchors.verticalCenter: parent.verticalCenter
            radius: width / 2
            color: "#0D2147"
            border.color: "#3996FF"
            border.width: 2

            Canvas {
                anchors.centerIn: parent
                width: 22
                height: 22
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.clearRect(0, 0, width, height)
                    ctx.strokeStyle = "#E1E9FF"
                    ctx.lineWidth = 1.8
                    ctx.lineCap = "round"
                    ctx.beginPath()
                    ctx.moveTo(8, 12)
                    ctx.lineTo(8, 5)
                    ctx.arc(11, 5, 3, Math.PI, 2 * Math.PI)
                    ctx.lineTo(14, 12)
                    ctx.arc(11, 12, 3, 0, Math.PI)
                    ctx.moveTo(5, 10)
                    ctx.arc(11, 10, 6, Math.PI, 0, true)
                    ctx.moveTo(11, 16)
                    ctx.lineTo(11, 19)
                    ctx.moveTo(8, 19)
                    ctx.lineTo(14, 19)
                    ctx.stroke()
                }
            }

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.focusInput()
            }
        }
    }

    // Glowing compass core mirrors the application's main emblem.
    Rectangle {
        width: 56
        height: 56
        anchors.left: parent.left
        anchors.leftMargin: 12
        anchors.verticalCenter: parent.verticalCenter
        radius: width / 2
        color: "#11184D"
        border.color: "#8075FF"
        border.width: 2

        Image {
            anchors.centerIn: parent
            width: 42
            height: 42
            source: Qt.resolvedUrl("../../assets/polaris-core.svg")
            fillMode: Image.PreserveAspectFit
            smooth: true
        }

        SequentialAnimation on scale {
            loops: Animation.Infinite
            NumberAnimation {
                to: 1.05
                duration: 1800
                easing.type: Easing.InOutSine
            }
            NumberAnimation {
                to: 1.0
                duration: 1800
                easing.type: Easing.InOutSine
            }
        }
    }
}
