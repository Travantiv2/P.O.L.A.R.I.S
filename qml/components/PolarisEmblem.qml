import QtQuick
import QtQuick.Effects

Item {
    id: root
    property string agentState: "idle"   // idle, listening, thinking, speaking
    property real audioLevel: 0.0        // 0.0 to 1.0
    property int emblemSize: 300

    property real phase: 0
    property real floatPhase: 0
    property real amplitude: agentState === "listening" ? 0.06 : agentState === "thinking" ? 0.045
                             : agentState === "speaking" ? (audioLevel > 0.01 ? 0 : 0.07) : 0.035
    property real drift: agentState === "idle" ? 1 : 0
    property real glow: agentState === "speaking" ? 0.95 : agentState === "listening" ? 0.85 : 0.7
    property real level: agentState === "speaking" ? Math.max(0, Math.min(1, audioLevel)) : 0
    Behavior on amplitude { NumberAnimation { duration: 400 } }
    Behavior on drift { NumberAnimation { duration: 800 } }
    Behavior on glow { NumberAnimation { duration: 400 } }
    Behavior on level { NumberAnimation { duration: 80 } }

    width: emblemSize
    height: emblemSize

    FrameAnimation {
        running: root.visible
        onTriggered: {
            var period = root.agentState === "listening" ? 1.7 : root.agentState === "thinking" ? 3
                         : root.agentState === "speaking" ? 0.9 : 4.8
            root.phase = (root.phase + frameTime * 2 * Math.PI / period) % (2 * Math.PI)
            root.floatPhase = (root.floatPhase + frameTime * Math.PI / 6) % (2 * Math.PI)
        }
    }

    // Sized so orbits, pulse and float stay inside the item.
    Item {
        id: art
        width: (Math.min(root.width, root.height) - 16) / 1.36
        height: width
        x: (root.width - width * 1.24) / 2 + width * 0.24
        y: (root.height - height) / 2 - Math.sin(root.floatPhase) * 8 * root.drift
        rotation: Math.sin(root.floatPhase) * 1.2 * root.drift
        scale: 1 + root.amplitude * (1 - Math.cos(root.phase)) / 2 + root.level * 0.08

        Rectangle {
            anchors.centerIn: parent
            width: parent.width * 0.85; height: width; radius: width / 2
            color: "#7547E8"
            opacity: 0.16 * root.glow
        }
        Image {
            anchors.centerIn: parent
            anchors.horizontalCenterOffset: -art.width * 0.14
            width: art.width * 1.2; height: width
            sourceSize: Qt.size(720, 720)
            source: Qt.resolvedUrl("../../assets/polaris-orbits.svg")
            fillMode: Image.PreserveAspectFit
        }
        Image {
            id: logo
            anchors.fill: parent
            sourceSize: Qt.size(600, 600)
            source: Qt.resolvedUrl("../../assets/polaris-logo.svg")
            fillMode: Image.PreserveAspectFit
            visible: false
        }
        MultiEffect {
            anchors.fill: logo
            source: logo
            shadowEnabled: true
            shadowColor: "#975CFF"
            shadowBlur: 0.85
            shadowOpacity: root.glow
        }
    }
}
