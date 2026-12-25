import QtQuick
import QtQuick.Controls
import QtQuick.Effects

// Persistent command and search field shared by every page.
Item {
    id: root

    property color accentColor: "#7547E8"
    property string placeholderText: "I'm ready when you are."
    signal submitted(string query)

    implicitHeight: 66

    function focusInput() {
        queryInput.forceActiveFocus()
    }

    Rectangle {
        id: searchSurface
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 76
        anchors.rightMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        height: 56
        radius: 18
        color: "#E6090E28"
        border.color: queryInput.activeFocus ? root.accentColor : "#4C5CB8"
        border.width: 1.5
        Behavior on border.color { ColorAnimation { duration: 200 } }

        TextField {
            id: queryInput
            anchors.left: parent.left
            anchors.right: waveform.visible ? waveform.left : microphone.left
            anchors.leftMargin: 18
            anchors.rightMargin: 16
            height: parent.height
            placeholderText: root.placeholderText
            verticalAlignment: TextInput.AlignVCenter
            selectByMouse: true
            color: "#EEF1FF"
            placeholderTextColor: "#C0C9EA"
            font.family: "Arial"
            font.pixelSize: 13
            padding: 0
            background: Item {}

            onAccepted: {
                if (text.trim().length > 0)
                    root.submitted(text.trim())
            }
        }

        // Animated voice waveform, livelier while typing.
        Canvas {
            id: waveform
            anchors.right: microphone.left
            anchors.rightMargin: 20
            anchors.verticalCenter: parent.verticalCenter
            width: 76; height: 26
            visible: searchSurface.width > 340
            property real phase: 0

            onPaint: {
                var ctx = getContext("2d")
                var heights = [3, 6, 11, 7, 17, 24, 15, 8, 18, 12, 7, 3]
                ctx.reset()
                ctx.fillStyle = "#9D8CFF"
                for (var i = 0; i < heights.length; ++i) {
                    var b = heights[i] * (0.72 + 0.28 * Math.sin(phase + i * 0.55))
                    ctx.fillRect(i * 6.5, (height - b) / 2, 3, b)
                }
            }

            Timer {
                interval: queryInput.activeFocus ? 60 : 110
                running: root.visible && waveform.visible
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
            width: 44; height: 44
            anchors.right: parent.right
            anchors.rightMargin: 6
            anchors.verticalCenter: parent.verticalCenter
            radius: width / 2
            color: micArea.containsMouse ? "#173A7A" : "#0D2147"
            border.color: "#3996FF"
            border.width: 2
            layer.enabled: true
            layer.effect: MultiEffect {
                shadowEnabled: true
                shadowColor: "#2F8CFF"
                shadowBlur: 1.0
            }

            Canvas {
                anchors.centerIn: parent
                width: 22; height: 22
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.reset()
                    ctx.strokeStyle = "#E1E9FF"
                    ctx.lineWidth = 1.8
                    ctx.lineCap = "round"
                    ctx.beginPath()
                    ctx.moveTo(8, 12); ctx.lineTo(8, 5)
                    ctx.arc(11, 5, 3, Math.PI, 2 * Math.PI)
                    ctx.lineTo(14, 12)
                    ctx.arc(11, 12, 3, 0, Math.PI)
                    ctx.stroke()
                    ctx.beginPath()
                    ctx.arc(11, 10, 6, Math.PI, 0, true)
                    ctx.moveTo(11, 16); ctx.lineTo(11, 19)
                    ctx.moveTo(8, 19); ctx.lineTo(14, 19)
                    ctx.stroke()
                }
            }

            MouseArea {
                id: micArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: root.focusInput()
            }
        }
    }

    // Glowing compass core with concentric ring.
    Rectangle {
        width: 60; height: 60
        anchors.left: parent.left
        anchors.leftMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        radius: width / 2
        color: "#151C5C"
        border.color: "#8075FF"
        border.width: 2
        layer.enabled: true
        layer.effect: MultiEffect {
            shadowEnabled: true
            shadowColor: root.accentColor
            shadowBlur: 1.0
        }

        Rectangle {
            anchors.fill: parent
            anchors.margins: 6
            radius: width / 2
            color: "transparent"
            border.color: "#554FC4"
        }

        Image {
            anchors.centerIn: parent
            width: 42; height: 42
            sourceSize: Qt.size(84, 84)
            source: Qt.resolvedUrl("../../assets/polaris-core.svg")
            fillMode: Image.PreserveAspectFit
        }

        SequentialAnimation on scale {
            loops: Animation.Infinite
            NumberAnimation { to: 1.05; duration: 1800; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1.0; duration: 1800; easing.type: Easing.InOutSine }
        }
    }
}
