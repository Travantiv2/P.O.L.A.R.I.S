import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

Item {
    id: root

    property color accentColor: "#7547E8"
    property string detectedTimeZone: "UTC"
    property string selectedTheme: "Dark"
    property string selectedAccent: "#7547E8"
    property string errorText: ""

    signal completed(string displayName, string timeZone, string themeMode, string accentColor)

    Rectangle {
        anchors.fill: parent
        color: "#D9030615"
    }

    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width - 32, 590)
        height: Math.min(parent.height - 32, 490)
        radius: 20
        color: "#0B1028"
        border.color: root.accentColor
        border.width: 1

        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 28
            spacing: 12

            Text {
                Layout.fillWidth: true
                text: "Welcome to P.O.L.A.R.I.S."
                color: "#F0F2FF"
                font.family: "Arial"
                font.pixelSize: 24
                font.bold: true
                wrapMode: Text.Wrap
            }

            Text {
                Layout.fillWidth: true
                text: "Your local command center for learning, activities, routines, and the goals ahead. Your organizer works without an AI model or internet connection."
                color: "#B8C2E1"
                font.family: "Arial"
                font.pixelSize: 12
                wrapMode: Text.Wrap
            }

            Text {
                Layout.fillWidth: true
                text: "What should P.O.L.A.R.I.S. call you?"
                color: "#E1E7FF"
                font.family: "Arial"
                font.pixelSize: 11
                font.bold: true
            }

            TextField {
                id: displayNameField
                Layout.fillWidth: true
                placeholderText: "Display name"
                maximumLength: 64
                color: "#E7EBFF"
                font.pixelSize: 12
                background: Rectangle {
                    radius: 8
                    color: "#080D21"
                    border.color: displayNameField.activeFocus ? root.accentColor : "#29376B"
                }
            }

            Text {
                Layout.fillWidth: true
                text: "Detected time zone: " + root.detectedTimeZone
                color: "#AEB8D8"
                font.family: "Arial"
                font.pixelSize: 10
                wrapMode: Text.Wrap
            }

            Text {
                Layout.fillWidth: true
                text: "Choose your starting theme"
                color: "#E1E7FF"
                font.family: "Arial"
                font.pixelSize: 11
                font.bold: true
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Repeater {
                    model: ["Dark", "Light", "Auto"]
                    delegate: PolarisButton {
                        required property string modelData
                        Layout.fillWidth: true
                        text: modelData
                        outlined: root.selectedTheme !== modelData
                        accentColor: root.selectedAccent
                        onClicked: root.selectedTheme = modelData
                    }
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 10
                Repeater {
                    model: ["#7547E8", "#3989F5", "#18A999", "#E05F73", "#D18B26", "#48B9C9"]
                    delegate: Rectangle {
                        required property string modelData
                        width: 25
                        height: 25
                        radius: 13
                        color: modelData
                        border.color: root.selectedAccent === modelData ? "#FFFFFF" : "#59658C"
                        border.width: root.selectedAccent === modelData ? 2 : 1
                        Accessible.name: "Select accent color " + modelData
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.selectedAccent = parent.modelData
                        }
                    }
                }
            }

            Item { Layout.fillHeight: true }

            Text {
                Layout.fillWidth: true
                text: root.errorText
                color: "#FF9AAB"
                font.family: "Arial"
                font.pixelSize: 10
                wrapMode: Text.Wrap
                visible: text.length > 0
            }

            PolarisButton {
                Layout.fillWidth: true
                text: "Create Local Profile"
                accentColor: root.selectedAccent
                enabled: displayNameField.text.trim().length > 0
                onClicked: root.completed(
                    displayNameField.text,
                    root.detectedTimeZone,
                    root.selectedTheme,
                    root.selectedAccent
                )
            }
        }
    }
}
