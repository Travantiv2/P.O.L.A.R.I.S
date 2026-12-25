import QtQuick
import QtQuick.Layouts

// Shared compact brand, navigation, and settings header.
RowLayout {
    id: root

    property string activePage: "Home"
    property bool lightTheme: false
    signal pageSelected(string page)
    signal homeRequested()
    signal microphoneRequested()
    signal settingsRequested()

    readonly property color iconColor: lightTheme ? "#394263" : "#DCE4FF"
    spacing: 14

    // Clickable brand returns the user to the dashboard.
    Item {
        Layout.preferredWidth: brand.implicitWidth
        Layout.preferredHeight: 48

        Row {
            id: brand
            anchors.verticalCenter: parent.verticalCenter
            spacing: 12
            Image {
                width: 40; height: 40
                sourceSize: Qt.size(80, 80)
                source: Qt.resolvedUrl("../../assets/polaris-core.svg")
                fillMode: Image.PreserveAspectFit
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "P.O.L.A.R.I.S."
                color: root.lightTheme ? "#252B4A" : "#EEF1FF"
                font.family: "Arial"
                font.pixelSize: 18
                font.letterSpacing: 3
            }
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: root.homeRequested()
        }
    }

    // Page links stay hidden on Home, which has its own quick actions.
    Navigation {
        Layout.leftMargin: 12
        visible: root.activePage !== "Home"
        activePage: root.activePage
        lightTheme: root.lightTheme
        onPageSelected: function(page) { root.pageSelected(page) }
    }

    Item { Layout.fillWidth: true }

    // Microphone action hands focus to the shared input.
    Item {
        Layout.preferredWidth: 32
        Layout.preferredHeight: 32
        scale: micArea.containsMouse ? 1.15 : 1
        Behavior on scale { NumberAnimation { duration: 120 } }

        Canvas {
            anchors.centerIn: parent
            width: 22; height: 22
            property color stroke: root.iconColor
            onStrokeChanged: requestPaint()
            onPaint: {
                    var ctx = getContext("2d")
                    ctx.reset()
                    ctx.strokeStyle = stroke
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
            onClicked: root.microphoneRequested()
        }
    }

    Rectangle {
        Layout.preferredWidth: 1
        Layout.preferredHeight: 25
        color: root.lightTheme ? "#747DA1" : "#5D6BA8"
    }

    // Gear opens the Settings page.
    Item {
        Layout.preferredWidth: 32
        Layout.preferredHeight: 32
        rotation: gearArea.containsMouse ? 60 : 0
        Behavior on rotation { NumberAnimation { duration: 350; easing.type: Easing.OutCubic } }

        Canvas {
            anchors.centerIn: parent
            width: 22; height: 22
            property color stroke: root.iconColor
            onStrokeChanged: requestPaint()
            onPaint: {
                var ctx = getContext("2d")
                ctx.reset()
                ctx.strokeStyle = stroke
                ctx.lineWidth = 1.8
                ctx.lineJoin = "round"
                ctx.beginPath()
                for (var i = 0; i < 32; ++i) {
                    var a = (i - 0.5) * Math.PI / 16
                    var r = i % 4 < 2 ? 10 : 7.5
                    ctx.lineTo(11 + Math.cos(a) * r, 11 + Math.sin(a) * r)
                }
                ctx.closePath()
                ctx.stroke()
                ctx.beginPath()
                ctx.arc(11, 11, 3, 0, 2 * Math.PI)
                ctx.stroke()
            }
        }

        MouseArea {
            id: gearArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.settingsRequested()
        }
    }
}
