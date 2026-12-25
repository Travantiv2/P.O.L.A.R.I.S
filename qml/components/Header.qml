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

    spacing: 14

    // Clickable brand returns the user to the dashboard.
    Item {
        Layout.preferredWidth: 210
        Layout.preferredHeight: 48

        Image {
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            width: 42
            height: 42
            source: Qt.resolvedUrl("../../assets/polaris-core.svg")
            fillMode: Image.PreserveAspectFit
            smooth: true
        }

        Text {
            anchors.left: parent.left
            anchors.leftMargin: 52
            anchors.verticalCenter: parent.verticalCenter
            text: "P.O.L.A.R.I.S."
            color: root.lightTheme ? "#252B4A" : "#E5EBFF"
            font.family: "Arial"
            font.pixelSize: 18
            font.letterSpacing: 2
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: root.homeRequested()
        }
    }

    // Page links stay hidden on Home, which has its own quick actions.
    Navigation {
        Layout.fillWidth: true
        Layout.preferredWidth: visible ? implicitWidth : 0
        visible: root.activePage !== "Home"
        activePage: root.activePage
        lightTheme: root.lightTheme
        onPageSelected: function(page) {
            root.pageSelected(page)
        }
    }

    Item {
        Layout.fillWidth: root.activePage === "Home"
        Layout.preferredWidth: root.activePage === "Home" ? 1 : 0
    }

    // Microphone action hands focus to the shared input.
    Item {
        Layout.preferredWidth: 28
        Layout.preferredHeight: 32

        Canvas {
            anchors.centerIn: parent
            width: 22
            height: 22
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = root.lightTheme ? "#394263" : "#C7D4FF"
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
            onClicked: root.microphoneRequested()
        }
    }

    Rectangle {
        Layout.preferredWidth: 1
        Layout.preferredHeight: 25
        color: root.lightTheme ? "#747DA1" : "#53618D"
    }

    // Gear opens the Settings page.
    Item {
        Layout.preferredWidth: 30
        Layout.preferredHeight: 32

        Canvas {
            anchors.centerIn: parent
            width: 22
            height: 22
            onPaint: {
                var ctx = getContext("2d")
                ctx.clearRect(0, 0, width, height)
                ctx.strokeStyle = root.lightTheme ? "#394263" : "#C7D4FF"
                ctx.lineWidth = 1.6
                ctx.lineJoin = "round"
                ctx.beginPath()
                for (var i = 0; i < 24; ++i) {
                    var angle = i * Math.PI / 12
                    var radius = i % 3 === 0 ? 9 : 7
                    var x = 11 + Math.cos(angle) * radius
                    var y = 11 + Math.sin(angle) * radius
                    if (i === 0)
                        ctx.moveTo(x, y)
                    else
                        ctx.lineTo(x, y)
                }
                ctx.closePath()
                ctx.stroke()
                ctx.beginPath()
                ctx.arc(11, 11, 2.5, 0, 2 * Math.PI)
                ctx.stroke()
            }
        }

        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: root.settingsRequested()
        }
    }
}
