import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Persistent appearance, notification, voice, privacy, and about settings.
Item {
    id: root

    property color accentColor: "#7547E8"
    property string themeMode: "Dark"
    property bool lightTheme: false
    property string activeSection: "Appearance"
    property string feedback: ""
    property var preferences: ({
        notificationsEnabled: true,
        soundEnabled: true,
        voiceEnabled: false,
        analyticsEnabled: false,
        voiceSensitivity: 0.6
    })

    signal accentColorSelected(string color)
    signal themeSelected(string mode)

    // Load preferences saved from the previous session.
    function loadPreferences() {
        var saved = JSON.parse(systemController.load_collection("preferences"))
        if (saved !== null) {
            root.preferences = saved
            return
        }
        savePreferences()
    }

    // Store appearance and privacy preferences locally.
    function savePreferences() {
        var values = {
            themeMode: root.themeMode,
            accentColor: root.accentColor,
            notificationsEnabled: root.preferences.notificationsEnabled,
            soundEnabled: root.preferences.soundEnabled,
            voiceEnabled: root.preferences.voiceEnabled,
            analyticsEnabled: root.preferences.analyticsEnabled,
            voiceSensitivity: root.preferences.voiceSensitivity
        }
        if (!systemController.save_collection("preferences", JSON.stringify(values)))
            feedback = "Couldn't save settings."
        else
            feedback = "Settings saved locally."
    }

    function setTheme(mode) {
        root.themeSelected(mode)
        savePreferences()
    }

    function setAccent(color) {
        root.accentColorSelected(color)
        savePreferences()
    }

    function updatePreference(name, value) {
        var changed = root.preferences
        changed[name] = value
        root.preferences = changed
        savePreferences()
    }

    Component.onCompleted: loadPreferences()

    // Settings navigation and section content.
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 10

        PageHeading {
            Layout.fillWidth: true
            Layout.preferredHeight: 44
            iconName: "settings"
            title: "Settings"
            subtitle: "Customize your experience."
            accentColor: root.accentColor
            lightTheme: root.lightTheme
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            // Settings sections.
            DashboardCard {
                Layout.preferredWidth: 170
                Layout.fillHeight: true
                title: "Preferences"

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 5

                    Repeater {
                        model: [
                            { title: "Appearance", icon: "◐" },
                            { title: "Notifications", icon: "♧" },
                            { title: "Voice & Audio", icon: "♫" },
                            { title: "Privacy", icon: "◈" },
                            { title: "About", icon: "ⓘ" }
                        ]

                        delegate: Rectangle {
                            required property var modelData
                            Layout.fillWidth: true
                            Layout.preferredHeight: 32
                            radius: 8
                            color: root.activeSection === modelData.title ? "#211B50" : "transparent"
                            border.color: root.activeSection === modelData.title ? root.accentColor : "transparent"

                            Row {
                                anchors.left: parent.left
                                anchors.leftMargin: 9
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 8
                                Text {
                                    text: modelData.icon
                                    color: root.accentColor
                                    font.pixelSize: 13
                                }
                                Text {
                                    text: modelData.title
                                    color: root.activeSection === modelData.title ? "#FFFFFF" : "#B7C1DE"
                                    font.family: "Arial"
                                    font.pixelSize: 10
                                }
                            }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.activeSection = modelData.title
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    Text {
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        text: root.feedback
                        color: root.feedback.indexOf("Couldn't") === 0 ? "#FF9AAB" : "#8192BA"
                        font.family: "Arial"
                        font.pixelSize: 9
                        wrapMode: Text.Wrap
                    }
                }
            }

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex:
                    root.activeSection === "Appearance" ? 0 :
                    root.activeSection === "Notifications" ? 1 :
                    root.activeSection === "Voice & Audio" ? 2 :
                    root.activeSection === "Privacy" ? 3 : 4

                // Appearance controls with an emblem preview.
                Item {
                    RowLayout {
                        anchors.fill: parent
                        spacing: 8

                        DashboardCard {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            Layout.preferredWidth: 2
                            title: "Appearance"

                            ColumnLayout {
                                anchors.fill: parent
                                spacing: 10

                                Text {
                                    Layout.fillWidth: true
                                    text: "Choose your display mode"
                                    color: "#AEB8D8"
                                    font.family: "Arial"
                                    font.pixelSize: 10
                                    wrapMode: Text.Wrap
                                }

                                RowLayout {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: false
                                    spacing: 8
                                    PolarisButton {
                                        Layout.fillWidth: true
                                        Layout.preferredWidth: 1
                                        Layout.preferredHeight: 46
                                        Layout.fillHeight: false
                                        text: "Dark"
                                        iconText: "◐"
                                        outlined: root.themeMode !== "Dark"
                                        accentColor: root.accentColor
                                        onClicked: setTheme("Dark")
                                    }
                                    PolarisButton {
                                        Layout.fillWidth: true
                                        Layout.preferredWidth: 1
                                        Layout.preferredHeight: 46
                                        Layout.fillHeight: false
                                        text: "Light"
                                        iconText: "☼"
                                        outlined: root.themeMode !== "Light"
                                        accentColor: root.accentColor
                                        onClicked: setTheme("Light")
                                    }
                                    PolarisButton {
                                        Layout.fillWidth: true
                                        Layout.preferredWidth: 1
                                        Layout.preferredHeight: 46
                                        Layout.fillHeight: false
                                        text: "Auto"
                                        iconText: "◷"
                                        outlined: root.themeMode !== "Auto"
                                        accentColor: root.accentColor
                                        onClicked: setTheme("Auto")
                                    }
                                }

                                Text {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: false
                                    text: "Accent Color"
                                    color: "#AEB8D8"
                                    font.family: "Arial"
                                    font.pixelSize: 10
                                }

                                RowLayout {
                                    Layout.alignment: Qt.AlignHCenter
                                    Layout.fillHeight: false
                                    spacing: 12
                                    Repeater {
                                        model: ["#7547E8", "#3989F5", "#18A999", "#E05F73", "#D18B26", "#48B9C9"]
                                        delegate: Rectangle {
                                            required property string modelData
                                            width: 30
                                            height: 30
                                            radius: 15
                                            color: modelData
                                            border.color: root.accentColor === modelData ? "#FFFFFF" : "#59658C"
                                            border.width: root.accentColor === modelData ? 2 : 1
                                            MouseArea {
                                                anchors.fill: parent
                                                cursorShape: Qt.PointingHandCursor
                                                onClicked: setAccent(modelData)
                                            }
                                        }
                                    }
                                }

                                Item { Layout.fillHeight: true }
                            }
                        }

                        DashboardCard {
                            Layout.fillWidth: true
                            Layout.preferredWidth: 1
                            Layout.fillHeight: true
                            title: "Logo Preview"

                            ColumnLayout {
                                anchors.fill: parent
                                spacing: 4
                                Item {
                                    Layout.fillWidth: true
                                    Layout.fillHeight: true
                                    PolarisEmblem {
                                        anchors.centerIn: parent
                                        emblemSize: Math.max(100, Math.min(parent.width, parent.height, 180))
                                        agentState: "idle"
                                    }
                                }
                                Text {
                                    Layout.fillWidth: true
                                    text: "P . O . L . A . R . I . S ."
                                    color: "#DCE4FF"
                                    font.family: "Arial"
                                    font.pixelSize: 9
                                    horizontalAlignment: Text.AlignHCenter
                                }
                            }
                        }
                    }
                }

                // Notification preferences.
                DashboardCard {
                    title: "Notifications"
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8
                        Text {
                            Layout.fillHeight: false
                            text: "Choose how P.O.L.A.R.I.S. reminds you."
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                            Text {
                                text: "Routine and activity reminders"
                                color: "#E1E7FF"
                                font.family: "Arial"
                                font.pixelSize: 11
                                Layout.fillWidth: true
                            }
                            Switch {
                                checked: root.preferences.notificationsEnabled
                                onToggled: updatePreference("notificationsEnabled", checked)
                            }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                            Text {
                                text: "Play reminder sounds"
                                color: "#E1E7FF"
                                font.family: "Arial"
                                font.pixelSize: 11
                                Layout.fillWidth: true
                            }
                            Switch {
                                checked: root.preferences.soundEnabled
                                onToggled: updatePreference("soundEnabled", checked)
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

                // Voice preferences remain local and can be changed at any time.
                DashboardCard {
                    title: "Voice & Audio"
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 10
                        Text {
                            text: "Voice capture is not connected yet. These preferences are saved for the future assistant."
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                            Text {
                                text: "Enable voice interface"
                                color: "#E1E7FF"
                                font.family: "Arial"
                                font.pixelSize: 11
                                Layout.fillWidth: true
                            }
                            Switch {
                                checked: root.preferences.voiceEnabled
                                onToggled: updatePreference("voiceEnabled", checked)
                            }
                        }
                        Text {
                            text: "Input sensitivity"
                            color: "#C9D3F0"
                            font.family: "Arial"
                            font.pixelSize: 10
                            Layout.fillHeight: false
                        }
                        Slider {
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                            from: 0
                            to: 1
                            value: root.preferences.voiceSensitivity
                            onMoved: updatePreference("voiceSensitivity", value)
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

                // Privacy page explains where application data is kept.
                DashboardCard {
                    title: "Privacy"
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 9
                        Text {
                            text: "Your organizer data is stored locally on this device."
                            color: "#E1E7FF"
                            font.family: "Arial"
                            font.pixelSize: 11
                            Layout.fillHeight: false
                        }
                        Text {
                            text: "No account or cloud service is required. Optional diagnostics remain off unless you enable them."
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                            Text {
                                text: "Share anonymous diagnostics"
                                color: "#E1E7FF"
                                font.family: "Arial"
                                font.pixelSize: 11
                                Layout.fillWidth: true
                            }
                            Switch {
                                checked: root.preferences.analyticsEnabled
                                onToggled: updatePreference("analyticsEnabled", checked)
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

                // App information.
                DashboardCard {
                    title: "About P.O.L.A.R.I.S."
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8
                        Text {
                            text: "Personal Organizer for Learning, Activities, Routines, and Independent Scheduling."
                            color: "#E1E7FF"
                            font.family: "Arial"
                            font.pixelSize: 11
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                        }
                        Text {
                            text: "Version 0.1 · Designed for private, local-first organization."
                            color: "#9EABD0"
                            font.family: "Arial"
                            font.pixelSize: 10
                            Layout.fillHeight: false
                        }
                        Item { Layout.fillHeight: true }
                    }
                }
            }
        }
    }
}
