import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Persistent profile, planning, appearance, notification, and privacy settings.
Item {
    id: root

    property color accentColor: "#7547E8"
    property string themeMode: "Dark"
    property bool lightTheme: false
    property string activeSection: "Appearance"
    property string feedback: ""
    property bool feedbackError: false
    property var preferences: ({
        time_format: "12-hour",
        date_format: "month_day_year",
        first_day_of_week: "Monday",
        notifications_enabled: true,
        sound_enabled: true
    })
    property var profile: ({
        display_name: "",
        time_zone: "UTC"
    })

    signal accentColorSelected(string color)
    signal themeSelected(string mode)

    // Load persisted profile and settings values.
    function loadPreferences() {
        root.preferences = JSON.parse(systemController.load_settings())
        var savedProfile = JSON.parse(systemController.load_profile())
        root.profile = savedProfile !== null
                ? savedProfile
                : ({
                    display_name: "",
                    time_zone: systemController.get_local_time_zone()
                })
    }

    // Store settings as validated individual SQLite values.
    function savePreferences() {
        var values = {
            theme_mode: root.themeMode,
            accent_color: root.accentColor,
            time_format: root.preferences.time_format,
            date_format: root.preferences.date_format,
            first_day_of_week: root.preferences.first_day_of_week,
            notifications_enabled: root.preferences.notifications_enabled,
            sound_enabled: root.preferences.sound_enabled
        }
        if (!systemController.save_settings(JSON.stringify(values))) {
            feedback = "Settings could not be saved."
            feedbackError = true
        } else {
            feedback = "Settings saved locally."
            feedbackError = false
        }
    }

    function saveProfile() {
        var name = profileNameInput.text.trim()
        var timeZone = timeZoneInput.text.trim()
        if (!systemController.update_profile(name, timeZone))
            return
        root.profile = { display_name: name, time_zone: timeZone }
        feedback = "Profile saved locally."
        feedbackError = false
    }

    function resetSettings() {
        if (!systemController.reset_settings())
            return
        root.preferences = JSON.parse(systemController.load_settings())
        root.themeSelected(root.preferences.theme_mode)
        root.accentColorSelected(root.preferences.accent_color)
        feedback = "Settings restored to defaults."
        feedbackError = false
    }

    function setTheme(mode) {
        root.themeSelected(mode)
        var changed = {}
        for (const key in root.preferences)
            changed[key] = root.preferences[key]
        changed.theme_mode = mode
        root.preferences = changed
        savePreferences()
    }

    function setAccent(color) {
        root.accentColorSelected(color)
        var changed = {}
        for (const key in root.preferences)
            changed[key] = root.preferences[key]
        changed.accent_color = color
        root.preferences = changed
        savePreferences()
    }

    function updatePreference(name, value) {
        var changed = {}
        for (const key in root.preferences)
            changed[key] = root.preferences[key]
        changed[name] = value
        root.preferences = changed
        savePreferences()
    }

    Component.onCompleted: loadPreferences()

    Connections {
        target: systemController
        function onOperationFailed(message) {
            root.feedback = message
            root.feedbackError = true
        }
        function onProfileChanged() {
            root.loadPreferences()
        }
    }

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
                            { title: "Profile", icon: "◉" },
                            { title: "Appearance", icon: "◐" },
                            { title: "Planning", icon: "◷" },
                            { title: "Notifications", icon: "♧" },
                            { title: "Assistant", icon: "✧" },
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
                        color: root.feedbackError ? "#FF9AAB" : "#8192BA"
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
                    root.activeSection === "Profile" ? 0 :
                    root.activeSection === "Appearance" ? 1 :
                    root.activeSection === "Planning" ? 2 :
                    root.activeSection === "Notifications" ? 3 :
                    root.activeSection === "Assistant" ? 4 :
                    root.activeSection === "Privacy" ? 5 : 6

                // Edit the single local profile and its detected time zone.
                DashboardCard {
                    title: "Local Profile"
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 10
                        Text {
                            text: "Your profile stays on this device."
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                        }
                        TextField {
                            id: profileNameInput
                            Layout.fillWidth: true
                            text: root.profile.display_name
                            placeholderText: "Display name"
                            maximumLength: 64
                            color: "#E7EBFF"
                            background: Rectangle {
                                radius: 7
                                color: "#080D21"
                                border.color: profileNameInput.activeFocus ? root.accentColor : "#29376B"
                            }
                        }
                        TextField {
                            id: timeZoneInput
                            Layout.fillWidth: true
                            text: root.profile.time_zone
                            placeholderText: "Time zone, e.g. America/New_York"
                            color: "#E7EBFF"
                            background: Rectangle {
                                radius: 7
                                color: "#080D21"
                                border.color: timeZoneInput.activeFocus ? root.accentColor : "#29376B"
                            }
                        }
                        PolarisButton {
                            Layout.fillWidth: true
                            text: "Save Profile"
                            accentColor: root.accentColor
                            onClicked: saveProfile()
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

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

                // Calendar display defaults and user's preferred week start.
                DashboardCard {
                    title: "Planning Defaults"
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 10
                        Text {
                            text: "Choose how dates and times appear throughout your schedule."
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
                        }
                        Text {
                            text: "Time format"
                            color: "#E1E7FF"
                            font.family: "Arial"
                            font.pixelSize: 10
                        }
                        StyledComboBox {
                            Layout.fillWidth: true
                            model: ["12-hour", "24-hour"]
                            currentIndex: model.indexOf(root.preferences.time_format)
                            onActivated: function(index) {
                                updatePreference("time_format", model[index])
                            }
                        }
                        Text {
                            text: "Date format"
                            color: "#E1E7FF"
                            font.family: "Arial"
                            font.pixelSize: 10
                        }
                        StyledComboBox {
                            Layout.fillWidth: true
                            model: ["month_day_year", "day_month_year", "year_month_day"]
                            currentIndex: model.indexOf(root.preferences.date_format)
                            onActivated: function(index) {
                                updatePreference("date_format", model[index])
                            }
                        }
                        Text {
                            text: "First day of the week"
                            color: "#E1E7FF"
                            font.family: "Arial"
                            font.pixelSize: 10
                        }
                        StyledComboBox {
                            Layout.fillWidth: true
                            model: [
                                "Monday", "Tuesday", "Wednesday", "Thursday",
                                "Friday", "Saturday", "Sunday"
                            ]
                            currentIndex: model.indexOf(root.preferences.first_day_of_week)
                            onActivated: function(index) {
                                updatePreference("first_day_of_week", model[index])
                            }
                        }
                        PolarisButton {
                            Layout.fillWidth: true
                            outlined: true
                            text: "Restore Default Settings"
                            accentColor: root.accentColor
                            onClicked: resetSettings()
                        }
                        Item { Layout.fillHeight: true }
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
                                checked: root.preferences.notifications_enabled
                                onToggled: updatePreference("notifications_enabled", checked)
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
                                checked: root.preferences.sound_enabled
                                onToggled: updatePreference("sound_enabled", checked)
                            }
                        }
                        Item { Layout.fillHeight: true }
                    }
                }

                // Assistant controls are introduced only after organizer readiness.
                DashboardCard {
                    title: "Assistant Integration"
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8
                        Text {
                            text: "P.O.L.A.R.I.S. is being built as a complete local organizer first. Assistant models, voice, and memory will be added as a separate phase."
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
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
                            text: "Your organizer data is stored locally on this device at:"
                            color: "#E1E7FF"
                            font.family: "Arial"
                            font.pixelSize: 11
                            Layout.fillHeight: false
                        }
                        Text {
                            text: systemController.dataDirectory
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                        }
                        Text {
                            text: "No account, cloud service, or diagnostic upload is required."
                            color: "#AEB8D8"
                            font.family: "Arial"
                            font.pixelSize: 10
                            wrapMode: Text.Wrap
                            Layout.fillWidth: true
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
