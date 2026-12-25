import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Routine manager with active filters, templates, and persistence.
Item {
    id: root

    property color accentColor: "#7547E8"
    property bool lightTheme: false
    property string selectedTab: "Active"
    property string feedback: ""

    ListModel { id: routineModel }

    // Load routines from local storage or add starter examples.
    function loadRoutines() {
        var saved = JSON.parse(systemController.load_collection("routines"))
        var initial = saved === null ? [
            { recordId: 1, title: "Morning Routine", frequency: "Daily", time: "7:00 AM", active: true },
            { recordId: 2, title: "Study Session", frequency: "Weekdays", time: "7:00 PM", active: true },
            { recordId: 3, title: "Bedtime Routine", frequency: "Daily", time: "11:00 PM", active: true }
        ] : saved
        for (var i = 0; i < initial.length; ++i)
            routineModel.append(initial[i])
        if (saved === null)
            saveRoutines()
    }

    function saveRoutines() {
        var rows = []
        for (var i = 0; i < routineModel.count; ++i)
            rows.push(routineModel.get(i))
        if (!systemController.save_collection("routines", JSON.stringify(rows)))
            feedback = "Couldn't save routines."
    }

    function addRoutine(title) {
        var name = title.trim()
        if (name.length === 0) {
            feedback = "Enter a routine name first."
            return
        }
        routineModel.append({
            recordId: Date.now(),
            title: name,
            frequency: frequencyPicker.currentText,
            time: timeInput.text.trim() || "Any time",
            active: true
        })
        saveRoutines()
        routineName.clear()
        feedback = "Routine added."
    }

    function addTemplate(title, frequency, time) {
        routineModel.append({
            recordId: Date.now(),
            title: title,
            frequency: frequency,
            time: time,
            active: true
        })
        saveRoutines()
        feedback = title + " added."
    }

    Component.onCompleted: loadRoutines()

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 10

        // Header and routine views.
        RowLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 40
            ColumnLayout {
                spacing: 2
                Text {
                    text: "Routines"
                    color: root.lightTheme ? "#252B4A" : "#F0F2FF"
                    font.family: "Arial"
                    font.pixelSize: 22
                    font.bold: true
                }
                Text {
                    text: "Build better habits, automatically."
                    color: root.lightTheme ? "#59617F" : "#AEB8D8"
                    font.family: "Arial"
                    font.pixelSize: 11
                }
            }
            Item { Layout.fillWidth: true }
            PageTabs {
                tabs: ["Active", "All", "Templates"]
                currentTab: root.selectedTab
                accentColor: root.accentColor
                onSelected: function(tab) {
                    root.selectedTab = tab
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                currentIndex: root.selectedTab === "Templates" ? 1 : 0

                // Active and all routine lists.
                DashboardCard {
                    id: routineCard
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    title: root.selectedTab === "Active" ? "Active Routines" : "All Routines"

                    ListView {
                        id: routineList
                        anchors.fill: parent
                        model: routineModel
                        clip: true
                        spacing: 4

                        delegate: RowLayout {
                            required property int index
                            required property string title
                            required property string frequency
                            required property string time
                            required property bool active
                            width: routineList.width
                            height: root.selectedTab === "Active" && !active ? 0 : 46
                            visible: root.selectedTab !== "Active" || active
                            spacing: 9

                            Rectangle {
                                Layout.preferredWidth: 29
                                Layout.preferredHeight: 29
                                radius: 8
                                color: "#151B49"
                                Text {
                                    anchors.centerIn: parent
                                    text: title.length > 0 ? title.charAt(0).toUpperCase() : "•"
                                    color: root.accentColor
                                    font.family: "Arial"
                                    font.bold: true
                                }
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                Text {
                                    text: title
                                    color: "#E1E7FF"
                                    font.family: "Arial"
                                    font.pixelSize: 11
                                }
                                Text {
                                    text: frequency + " · " + time
                                    color: "#8F9BBE"
                                    font.family: "Arial"
                                    font.pixelSize: 9
                                }
                            }

                            Switch {
                                checked: active
                                onToggled: {
                                    routineModel.setProperty(index, "active", checked)
                                    saveRoutines()
                                }
                            }
                        }
                    }
                }

                // Built-in templates can be added to the user's routine list.
                DashboardCard {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    title: "Routine Templates"
                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8

                        Repeater {
                            model: [
                                { title: "Morning Stretch", frequency: "Daily", time: "7:00 AM" },
                                { title: "Focused Study", frequency: "Weekdays", time: "7:00 PM" },
                                { title: "Wind Down", frequency: "Daily", time: "10:30 PM" }
                            ]

                            delegate: RowLayout {
                                required property var modelData
                                Layout.fillWidth: true
                                Text {
                                    text: modelData.title + " · " + modelData.frequency
                                    color: "#D8E0FC"
                                    font.family: "Arial"
                                    font.pixelSize: 11
                                    Layout.fillWidth: true
                                }
                                CosmicButton {
                                    text: "Add"
                                    outlined: true
                                    accentColor: root.accentColor
                                    onClicked: addTemplate(modelData.title, modelData.frequency, modelData.time)
                                }
                            }
                        }
                    }
                }
            }

            // Create new routines and choose a schedule.
            DashboardCard {
                Layout.preferredWidth: 1
                Layout.minimumWidth: 250
                Layout.fillHeight: true
                title: "Add Routine"

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8
                    TextField {
                        id: routineName
                        Layout.fillWidth: true
                        placeholderText: "Routine name"
                        color: "#E7EBFF"
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }
                    ComboBox {
                        id: frequencyPicker
                        Layout.fillWidth: true
                        model: ["Daily", "Weekdays", "Weekly"]
                    }
                    TextField {
                        id: timeInput
                        Layout.fillWidth: true
                        placeholderText: "Time (e.g. 7:00 AM)"
                        text: "8:00 AM"
                        color: "#E7EBFF"
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }
                    CosmicButton {
                        Layout.fillWidth: true
                        text: "Create Routine"
                        accentColor: root.accentColor
                        onClicked: addRoutine(routineName.text)
                    }
                    Text {
                        Layout.fillWidth: true
                        text: root.feedback
                        color: "#91A2D8"
                        font.family: "Arial"
                        font.pixelSize: 9
                        wrapMode: Text.Wrap
                    }
                }
            }
        }
    }
}
