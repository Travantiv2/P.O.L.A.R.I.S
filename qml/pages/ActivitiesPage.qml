import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Activity list with period filters and a working add form.
Item {
    id: root

    property color accentColor: "#7547E8"
    property bool lightTheme: false
    property string searchQuery: ""
    property string selectedPeriod: "Today"
    property string feedback: ""

    ListModel {
        id: activityModel
    }

    // Load persisted activities or seed the first-use list.
    function loadActivities() {
        var saved = JSON.parse(systemController.load_collection("activities"))
        var initial = saved === null ? [
            { recordId: 1, title: "Python Practice", category: "Coding", duration: "15 min", period: "Today", completed: false },
            { recordId: 2, title: "Workout", category: "Health", duration: "30 min", period: "Today", completed: false },
            { recordId: 3, title: "Project Work", category: "Development", duration: "45 min", period: "Today", completed: false }
        ] : saved

        for (var i = 0; i < initial.length; ++i)
            activityModel.append(initial[i])
        if (saved === null)
            saveActivities()
    }

    // Save all current activities in the user's local app data.
    function saveActivities() {
        var rows = []
        for (var i = 0; i < activityModel.count; ++i)
            rows.push(activityModel.get(i))
        if (!systemController.save_collection("activities", JSON.stringify(rows)))
            feedback = "Couldn't save activities. Check local storage permissions."
    }

    // Add a new activity after validating the required name.
    function addActivity() {
        var title = activityName.text.trim()
        if (title.length === 0) {
            feedback = "Enter an activity name first."
            return
        }

        activityModel.append({
            recordId: Date.now(),
            title: title,
            category: categoryPicker.currentText,
            duration: durationInput.text.trim() || "30 min",
            period: selectedPeriod,
            completed: false
        })
        saveActivities()
        activityName.clear()
        feedback = "Activity added."
    }

    Component.onCompleted: loadActivities()

    // Page heading and period selectors.
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 10

        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 76
            spacing: 5

            PageHeading {
                iconName: "activities"
                title: "Activities"
                subtitle: "Plan, track, and get things done."
                accentColor: root.accentColor
                lightTheme: root.lightTheme
            }

            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }

                PillTabs {
                    tabs: ["Today", "This Week", "This Month"]
                    currentTab: root.selectedPeriod
                    accentColor: root.accentColor
                    onSelected: function(tab) {
                        root.selectedPeriod = tab
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            // Existing tasks and completion controls.
            DashboardCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 2
                title: selectedPeriod + "'s Activities"

                ListView {
                    id: activityList
                    anchors.fill: parent
                    clip: true
                    spacing: 5
                    model: activityModel

                    delegate: Item {
                        required property int index
                        required property int recordId
                        required property string title
                        required property string category
                        required property string duration
                        required property string period
                        required property bool completed

                        readonly property bool matchesSearch:
                            root.searchQuery.trim().length === 0
                            || title.toLowerCase().indexOf(root.searchQuery.trim().toLowerCase()) >= 0
                            || category.toLowerCase().indexOf(root.searchQuery.trim().toLowerCase()) >= 0
                        visible: (root.searchQuery.trim().length > 0
                                  || period === root.selectedPeriod)
                                 && matchesSearch
                        width: activityList.width
                        height: visible ? 44 : 0

                        RowLayout {
                            anchors.fill: parent
                            spacing: 8

                            Rectangle {
                                Layout.preferredWidth: 7
                                Layout.preferredHeight: 7
                                radius: 4
                                color: root.accentColor
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                Text {
                                    text: title
                                    color: completed ? "#7883A5" : "#E1E7FF"
                                    font.family: "Arial"
                                    font.pixelSize: 11
                                    font.strikeout: completed
                                }
                                Text {
                                    text: duration + " · " + category
                                    color: "#8F9BBE"
                                    font.family: "Arial"
                                    font.pixelSize: 9
                                }
                            }

                            CheckBox {
                                id: activityCheck
                                checked: completed
                                onToggled: {
                                    activityModel.setProperty(index, "completed", checked)
                                    saveActivities()
                                }
                                indicator: Rectangle {
                                    implicitWidth: 16
                                    implicitHeight: 16
                                    radius: 8
                                    color: activityCheck.checked ? root.accentColor : "transparent"
                                    border.color: activityCheck.checked ? root.accentColor : "#A7B2D3"
                                    border.width: 1
                                    Text {
                                        anchors.centerIn: parent
                                        text: "✓"
                                        color: "#FFFFFF"
                                        font.pixelSize: 10
                                        visible: activityCheck.checked
                                    }
                                }
                                contentItem: Item {}
                            }
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: activityModel.count === 0
                        text: "No activities match this view."
                        color: "#8995B8"
                        font.family: "Arial"
                        font.pixelSize: 11
                    }
                }
            }

            // Form for creating a new activity.
            DashboardCard {
                Layout.preferredWidth: 1
                Layout.minimumWidth: 250
                Layout.fillHeight: true
                title: "Add Activity"

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 8

                    TextField {
                        id: activityName
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        placeholderText: "Activity name"
                        color: "#E7EBFF"
                        font.pixelSize: 11
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }

                    StyledComboBox {
                        id: categoryPicker
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        model: ["Coding", "Health", "Development", "Personal"]
                    }

                    TextField {
                        id: durationInput
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        placeholderText: "Duration (e.g. 30 min)"
                        text: "30 min"
                        color: "#E7EBFF"
                        font.pixelSize: 11
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }

                    PolarisButton {
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        text: "Add Activity"
                        accentColor: root.accentColor
                        onClicked: addActivity()
                    }

                    Item { Layout.fillHeight: true }

                    Text {
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        text: root.feedback
                        color: root.feedback.indexOf("Couldn't") === 0 ? "#FF9AAB" : "#91A2D8"
                        font.family: "Arial"
                        font.pixelSize: 9
                        wrapMode: Text.Wrap
                    }
                }
            }
        }
    }
}
