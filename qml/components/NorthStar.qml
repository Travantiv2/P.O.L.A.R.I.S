import QtQuick
import QtQuick.Effects

Item {
    id: root

    // PUBLIC PROPERTIES

    // Current visual state of the emblem.
    // idle, listening, thinking, speaking
    property string agentState: "idle"

    // Future voice-system input.
    // Expected range: 0.0 to 1.0
    property real audioLevel: 0.0

    // Overall emblem dimensions.
    property int emblemSize: 300

    // Controls the breathing animation.
    property real pulse: 1.0
    property real floatOffset: 0.0
    property real driftAngle: 0.0

    // Glow intensity changes depending on the state.
    property real glowAmount:
        agentState === "speaking" ? 0.95 :
        agentState === "listening" ? 0.85 :
        agentState === "thinking" ? 0.70 :
        0.65

    width: emblemSize
    height: emblemSize

    Item {
        id: orbitalArt
        anchors.fill: parent
        scale: root.pulse * (root.agentState === "speaking"
                             ? 1.0 + root.audioLevel * 0.08
                             : 1.0)
        rotation: root.driftAngle
        transform: Translate {
            y: root.floatOffset
        }

        Rectangle {
            id: ambientGlow

            anchors.centerIn: parent

            width: parent.width * 0.85
            height: width

            radius: width / 2

            color: "#7547E8"
            opacity: 0.13 * root.glowAmount

            Behavior on opacity {
                NumberAnimation {
                    duration: 400
                }
            }

            SequentialAnimation on scale {
                loops: Animation.Infinite

                NumberAnimation {
                    to: 1.08
                    duration: 2500
                    easing.type: Easing.InOutSine
                }

                NumberAnimation {
                    to: 0.94
                    duration: 2500
                    easing.type: Easing.InOutSine
                }
            }
        }

        Image {
            id: orbitalPaths
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.verticalCenter
            anchors.horizontalCenterOffset: -root.width * 0.14
            width: parent.width * 1.2
            height: width
            source: Qt.resolvedUrl("../../assets/polaris-orbits.svg")
            fillMode: Image.PreserveAspectFit
            smooth: true
            mipmap: true
        }

        Image {
            id: logoImage

            anchors.centerIn: parent

            width: parent.width
            height: parent.height

            source: Qt.resolvedUrl("../../assets/polaris-logo.svg")

            fillMode: Image.PreserveAspectFit
            smooth: true
            mipmap: true

            visible: true
        }

        MultiEffect {
            id: logoEffect

            anchors.fill: logoImage

            source: logoImage

            shadowEnabled: true
            shadowColor: "#975CFF"
            shadowBlur: 0.85
            shadowOpacity: root.glowAmount

            Behavior on shadowOpacity {
                NumberAnimation {
                    duration: 400
                }
            }
        }
    }

    SequentialAnimation {
        running: root.agentState === "idle"
        loops: Animation.Infinite

        NumberAnimation {
            target: root
            property: "floatOffset"
            to: -8
            duration: 3000
            easing.type: Easing.InOutSine
        }

        NumberAnimation {
            target: root
            property: "floatOffset"
            to: 8
            duration: 6000
            easing.type: Easing.InOutSine
        }

        NumberAnimation {
            target: root
            property: "floatOffset"
            to: 0
            duration: 3000
            easing.type: Easing.InOutSine
        }
    }

    SequentialAnimation {
        running: root.agentState === "idle"
        loops: Animation.Infinite

        NumberAnimation {
            target: root
            property: "driftAngle"
            to: -1.2
            duration: 5000
            easing.type: Easing.InOutSine
        }

        NumberAnimation {
            target: root
            property: "driftAngle"
            to: 1.2
            duration: 10000
            easing.type: Easing.InOutSine
        }

        NumberAnimation {
            target: root
            property: "driftAngle"
            to: 0
            duration: 5000
            easing.type: Easing.InOutSine
        }
    }

    // STATE-BASED BREATHING ANIMATION

    SequentialAnimation {
        running: root.agentState !== "speaking"
        loops: Animation.Infinite

        NumberAnimation {
            target: root
            property: "pulse"

            to:
                root.agentState === "listening" ? 1.06 :
                root.agentState === "thinking" ? 1.045 :
                1.035

            duration:
                root.agentState === "listening" ? 850 :
                root.agentState === "thinking" ? 1500 :
                2400

            easing.type: Easing.InOutSine
        }

        NumberAnimation {
            target: root
            property: "pulse"

            to: 1.0

            duration:
                root.agentState === "listening" ? 850 :
                root.agentState === "thinking" ? 1500 :
                2400

            easing.type: Easing.InOutSine
        }
    }

    // SPEAKING ANIMATION FALLBACK

    SequentialAnimation {
        running: root.agentState === "speaking"
                 && root.audioLevel <= 0.01

        loops: Animation.Infinite

        NumberAnimation {
            target: root
            property: "pulse"
            to: 1.07
            duration: 450
            easing.type: Easing.InOutSine
        }

        NumberAnimation {
            target: root
            property: "pulse"
            to: 1.0
            duration: 450
            easing.type: Easing.InOutSine
        }
    }

    // RESET WHEN STATE CHANGES

    onAgentStateChanged: {
        pulse = 1.0
        floatOffset = 0.0
        driftAngle = 0.0
    }
}
