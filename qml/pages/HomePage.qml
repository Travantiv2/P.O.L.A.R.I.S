
import QtQuick
import QtQuick.Layouts
import "../components"

// ==========================================
// P.O.L.A.R.I.S. HOMEPAGE
// ==========================================

Item {
    id: root

    // ==========================================
    // PAGE PROPERTIES
    // ==========================================

    property string currentDate: ""
    property string currentTime: ""

    property color accentColor: "#7547E8"
    property bool lightTheme: false
    property bool animationsEnabled: true

    readonly property bool animating: animationsEnabled && visible
    readonly property string clockText: currentTime.replace(/^0/, "")
    readonly property var clockParts: clockText.split(" ")

    signal pageSelected(string page)

    function greetingText(tick) {
        return String(systemController.get_greeting())
            .replace(/[.!]\s*$/, "") + "."
    }

    // ==========================================
    // BACKGROUND ACCENT
    // ==========================================

    Rectangle {
        width: 420
        height: 420

        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        anchors.horizontalCenterOffset: 100

        radius: width / 2

        color: root.accentColor
        opacity: root.lightTheme ? 0.025 : 0.045

        visible: !root.lightTheme
    }

    // ==========================================
    // MAIN CONTENT
    // ==========================================

    RowLayout {
        id: mainContent

        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom

        anchors.leftMargin: 24
        anchors.rightMargin: 24
        anchors.topMargin: 24
        anchors.bottomMargin: 12

        spacing: 12

        // ======================================
        // LEFT SIDE
        // ======================================

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.preferredWidth: 4
            Layout.minimumWidth: 280

            spacing: 0

            // CLOCK

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4

                RowLayout {
                    spacing: 9

                    Text {
                        text: root.clockParts[0] || ""

                        color: root.lightTheme
                            ? "#202642" : "#F1F3FF"

                        font.family: "Arial"
                        font.pixelSize: 54
                        font.weight: Font.Light
                    }

                    Text {
                        visible: root.clockParts.length > 1

                        text: root.clockParts.length > 1
                            ? root.clockParts[1].toUpperCase() : ""

                        color: root.lightTheme
                            ? "#68718F" : "#B7B9DA"

                        font.family: "Arial"
                        font.pixelSize: 17

                        Layout.alignment: Qt.AlignBottom
                        Layout.bottomMargin: 9
                    }
                }

                Text {
                    text: root.currentDate

                    color: root.lightTheme
                        ? "#66708F" : "#A7A9C9"

                    font.family: "Arial"
                    font.pixelSize: 13
                }
            }

            // GREETING

            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 25

                spacing: 12

                Rectangle {
                    Layout.preferredWidth: 3
                    Layout.preferredHeight: 53

                    radius: 2
                    color: root.accentColor
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4

                    Text {
                        text: root.greetingText(root.currentTime)

                        color: root.lightTheme
                            ? "#252B4A" : "#F0F0FF"

                        font.family: "Georgia"
                        font.pixelSize: 23
                        font.italic: true
                    }

                    Text {
                        text: "Let's make it productive."

                        color: root.lightTheme
                            ? "#69718D" : "#B7B9D8"

                        font.family: "Arial"
                        font.pixelSize: 13
                    }
                }
            }

            // QUICK ACCESS TITLE

            Text {
                Layout.topMargin: 32

                text: "QUICK ACCESS"

                color: root.lightTheme
                    ? "#737C99" : "#8986B0"

                font.family: "Arial"
                font.pixelSize: 10
                font.letterSpacing: 2
                font.bold: true
            }

            // QUICK ACCESS COMPONENTS

            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 14

                spacing: 9

                HomeShortcut {
                    label: "Learning"
                    page: "Learning"
                    iconName: "learning"
                    accentColor: root.accentColor
                    lightTheme: root.lightTheme
                    onSelected: root.pageSelected(page)
                }

                HomeShortcut {
                    label: "Activities"
                    page: "Activities"
                    iconName: "activities"
                    accentColor: root.accentColor
                    lightTheme: root.lightTheme
                    onSelected: root.pageSelected(page)
                }

                HomeShortcut {
                    label: "Routines"
                    page: "Routines"
                    iconName: "routines"
                    accentColor: root.accentColor
                    lightTheme: root.lightTheme
                    onSelected: root.pageSelected(page)
                }

                HomeShortcut {
                    label: "Scheduling"
                    page: "Scheduling"
                    iconName: "scheduling"
                    accentColor: root.accentColor
                    lightTheme: root.lightTheme
                    onSelected: root.pageSelected(page)
                }
            }

            // FLEXIBLE EMPTY SPACE

            Item {
                Layout.fillHeight: true
            }
        }

        // ======================================
        // RIGHT SIDE - NORTH STAR
        // ======================================

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            Layout.preferredWidth: 5
            Layout.minimumWidth: 250

            PolarisEmblem {
                id: northStar

                anchors.centerIn: parent

                emblemSize: Math.max(
                    210,
                    Math.min(
                        330,
                        Math.min(parent.width, parent.height) * 0.78
                    )
                )

                agentState: "idle"
                visible: true
            }

            // EMBLEM LABEL

            Column {
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.top: northStar.bottom
                anchors.topMargin: -8

                spacing: 6

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter

                    text: "P . O . L . A . R . I . S ."

                    color: root.lightTheme
                        ? "#55517E" : "#D0C8EE"

                    font.pixelSize: 12
                    font.letterSpacing: 3
                }

                Text {
                    anchors.horizontalCenter: parent.horizontalCenter

                    text: "NAVIGATE YOUR POTENTIAL"

                    color: root.lightTheme
                        ? "#858BA3" : "#8179AB"

                    font.pixelSize: 9
                    font.letterSpacing: 2
                }
            }
        }
    }

}
