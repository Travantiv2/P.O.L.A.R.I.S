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
    property string selectedFilter: "Open"
    property string editingId: ""
    property string feedback: ""
    property bool feedbackError: false
    property string historyText: ""

    ListModel {
        id: activityModel
    }

    function loadActivities() {
        const saved = JSON.parse(systemController.list_activities())
        activityModel.clear()
        for (let i = 0; i < saved.length; ++i)
            activityModel.append({
                recordId: String(saved[i].id),
                title: String(saved[i].title),
                description: String(saved[i].description),
                notes: String(saved[i].notes),
                category: String(saved[i].category || "Uncategorized"),
                priority: String(saved[i].priority),
                startsAt: String(saved[i].starts_at_utc || ""),
                dueAt: String(saved[i].due_at_utc || ""),
                estimatedMinutes: saved[i].estimated_minutes === null
                                  ? 0 : Number(saved[i].estimated_minutes),
                status: String(saved[i].status),
                completed: saved[i].status === "completed",
                overdue: Boolean(saved[i].is_overdue)
            })
    }

    function filteredStatus(status) {
        if (root.selectedFilter === "All")
            return true
        if (root.selectedFilter === "Open")
            return status === "open" || status === "in_progress"
        return status === root.selectedFilter.toLowerCase()
    }

    function hasVisibleActivities() {
        for (let i = 0; i < activityModel.count; ++i) {
            const activity = activityModel.get(i)
            if (filteredStatus(activity.status) && matchesSearch(activity))
                return true
        }
        return false
    }

    function matchesSearch(activity) {
        const query = root.searchQuery.trim().toLowerCase()
        return query.length === 0
                || activity.title.toLowerCase().indexOf(query) >= 0
                || activity.category.toLowerCase().indexOf(query) >= 0
                || activity.description.toLowerCase().indexOf(query) >= 0
                || activity.notes.toLowerCase().indexOf(query) >= 0
    }

    function editActivity(recordId) {
        for (let i = 0; i < activityModel.count; ++i) {
            const activity = activityModel.get(i)
            if (activity.recordId !== recordId)
                continue
            root.editingId = recordId
            activityName.text = activity.title
            descriptionInput.text = activity.description
            notesInput.text = activity.notes
            categoryInput.text = activity.category === "Uncategorized"
                    ? "" : activity.category
            priorityPicker.currentIndex = priorityPicker.model.indexOf(activity.priority)
            startsAtInput.text = activity.startsAt
            dueAtInput.text = activity.dueAt
            durationInput.text = activity.estimatedMinutes > 0
                    ? String(activity.estimatedMinutes) : ""
            return
        }
    }

    function showActivityHistory(recordId) {
        const serialized = systemController.list_activity_history(recordId)
        if (serialized.length === 0)
            return
        const history = JSON.parse(serialized)
        root.historyText = history.map(function(event) {
            return event.action + " · "
                    + event.occurred_at.replace("T", " ").replace("Z", " UTC")
        }).join("\n")
        activityHistory.open()
    }

    function activityPayload() {
        const estimateText = durationInput.text.trim()
        if (estimateText.length > 0
                && (!/^[0-9]+$/.test(estimateText) || Number(estimateText) <= 0)) {
            feedback = "Estimated duration must be a positive whole number of minutes."
            feedbackError = true
            return null
        }
        return {
            title: activityName.text.trim(),
            description: descriptionInput.text.trim(),
            notes: notesInput.text.trim(),
            category: categoryInput.text.trim(),
            priority: priorityPicker.currentText,
            starts_at_utc: startsAtInput.text.trim(),
            due_at_utc: dueAtInput.text.trim(),
            estimated_minutes: estimateText.length > 0 ? Number(estimateText) : null
        }
    }

    function saveActivity() {
        const title = activityName.text.trim()
        if (title.length === 0) {
            feedback = "Enter an activity name first."
            feedbackError = true
            return
        }
        const payload = activityPayload()
        if (payload === null)
            return
        const wasEditing = root.editingId.length > 0
        let saved
        if (wasEditing)
            saved = systemController.update_activity(root.editingId, JSON.stringify(payload))
        else
            saved = systemController.create_activity(JSON.stringify(payload)).length > 0
        if (!saved)
            return
        loadActivities()
        clearForm()
        feedback = wasEditing ? "Activity updated." : "Activity added."
        feedbackError = false
    }

    function clearForm() {
        root.editingId = ""
        activityName.clear()
        descriptionInput.clear()
        notesInput.clear()
        startsAtInput.clear()
        dueAtInput.clear()
        durationInput.clear()
        categoryInput.text = "Personal"
        priorityPicker.currentIndex = 1
    }

    function changeActivityState(recordId, status) {
        let saved = false
        if (status === "completed")
            saved = systemController.complete_activity(recordId)
        else if (status === "open")
            saved = systemController.reopen_activity(recordId)
        else if (status === "archived")
            saved = systemController.archive_activity(recordId)
        else if (status === "restored")
            saved = systemController.restore_activity(recordId)
        if (saved) {
            feedback = status === "completed" ? "Activity completed."
                    : status === "open" ? "Activity reopened."
                    : status === "archived" ? "Activity archived."
                    : "Activity restored."
            feedbackError = false
        }
    }

    Component.onCompleted: loadActivities()

    Connections {
        target: systemController
        function onActivitiesChanged() {
            root.loadActivities()
        }
        function onOperationFailed(message) {
            root.feedback = message
            root.feedbackError = true
        }
    }

    Dialog {
        id: deleteConfirmation
        property string activityId: ""
        anchors.centerIn: Overlay.overlay
        modal: true
        title: "Delete Activity?"
        standardButtons: Dialog.Yes | Dialog.No
        contentItem: Text {
            text: "This permanently removes the activity. Its completion and change history will be retained."
            color: "#DCE4FF"
            wrapMode: Text.Wrap
            width: 360
        }
        onAccepted: {
            if (systemController.delete_activity(activityId)) {
                if (root.editingId === activityId)
                    root.clearForm()
                root.feedback = "Activity deleted."
                root.feedbackError = false
            }
        }
    }

    Dialog {
        id: activityHistory
        anchors.centerIn: Overlay.overlay
        modal: true
        title: "Activity History"
        standardButtons: Dialog.Ok
        contentItem: ScrollView {
            implicitWidth: 360
            implicitHeight: 260
            clip: true

            Text {
                width: 340
                text: root.historyText
                color: "#DCE4FF"
                font.family: "Arial"
                font.pixelSize: 11
                wrapMode: Text.Wrap
            }
        }
    }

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
                    tabs: ["Open", "Completed", "Archived", "All"]
                    currentTab: root.selectedFilter
                    accentColor: root.accentColor
                    onSelected: function(tab) {
                        root.selectedFilter = tab
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 12

            // Activities and their persisted status transitions.
            DashboardCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 2
                title: root.selectedFilter + " Activities"

                ListView {
                    id: activityList
                    anchors.fill: parent
                    clip: true
                    spacing: 5
                    model: activityModel

                    delegate: Item {
                        required property int index
                        required property string recordId
                        required property string title
                        required property string description
                        required property string notes
                        required property string category
                        required property string priority
                        required property string startsAt
                        required property string dueAt
                        required property int estimatedMinutes
                        required property string status
                        required property bool completed
                        required property bool overdue

                        readonly property bool matchesSearch:
                            root.matchesSearch({
                                title: title,
                                category: category,
                                description: description,
                                notes: notes
                            })
                        visible: root.filteredStatus(status) && matchesSearch
                        width: activityList.width
                        height: visible ? 58 : 0

                        RowLayout {
                            anchors.fill: parent
                            spacing: 8

                            Rectangle {
                                Layout.preferredWidth: 7
                                Layout.preferredHeight: 7
                                radius: 4
                                color: overdue ? "#FF718D" : root.accentColor
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2
                                Text {
                                    text: overdue ? title + " · OVERDUE" : title
                                    color: completed ? "#7883A5" : "#E1E7FF"
                                    font.family: "Arial"
                                    font.pixelSize: 11
                                    font.strikeout: completed
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                                Text {
                                    text: category + " · " + priority
                                          + (estimatedMinutes > 0 ? " · " + estimatedMinutes + " min" : "")
                                          + (dueAt.length > 0
                                             ? " · Due " + dueAt.replace("T", " ").replace("Z", " UTC")
                                             : "")
                                    color: "#8F9BBE"
                                    font.family: "Arial"
                                    font.pixelSize: 9
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }
                            }

                            CheckBox {
                                id: activityCheck
                                checked: completed
                                enabled: status !== "archived"
                                Accessible.name: completed ? "Reopen " + title : "Complete " + title
                                onToggled: {
                                    if (checked)
                                        root.changeActivityState(recordId, "completed")
                                    else
                                        root.changeActivityState(recordId, "open")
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

                            ToolButton {
                                text: "✎"
                                Accessible.name: "Edit " + title
                                onClicked: root.editActivity(recordId)
                            }

                            ToolButton {
                                text: status === "archived" ? "↺" : "⌑"
                                Accessible.name: status === "archived"
                                                ? "Restore " + title : "Archive " + title
                                onClicked: {
                                    if (status === "archived")
                                        root.changeActivityState(recordId, "restored")
                                    else
                                        root.changeActivityState(recordId, "archived")
                                }
                            }

                            ToolButton {
                                text: "⧉"
                                Accessible.name: "Duplicate " + title
                                onClicked: {
                                    if (systemController.duplicate_activity(recordId).length > 0) {
                                        root.feedback = "Activity duplicated."
                                        root.feedbackError = false
                                    }
                                }
                            }

                            ToolButton {
                                text: "◷"
                                Accessible.name: "View history for " + title
                                onClicked: root.showActivityHistory(recordId)
                            }

                            ToolButton {
                                text: "×"
                                Accessible.name: "Delete " + title
                                onClicked: {
                                    deleteConfirmation.activityId = recordId
                                    deleteConfirmation.open()
                                }
                            }
                        }
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: !root.hasVisibleActivities()
                        text: "No activities match this view."
                        color: "#8995B8"
                        font.family: "Arial"
                        font.pixelSize: 11
                    }
                }
            }

            // Validated activity create and edit form.
            DashboardCard {
                Layout.preferredWidth: 1
                Layout.minimumWidth: 250
                Layout.fillHeight: true
                title: root.editingId.length > 0 ? "Edit Activity" : "Add Activity"

                ScrollView {
                    anchors.fill: parent
                    clip: true
                    contentWidth: availableWidth

                    ColumnLayout {
                        width: parent.width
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

                    TextField {
                        id: descriptionInput
                        Layout.fillWidth: true
                        placeholderText: "Description (optional)"
                        color: "#E7EBFF"
                        font.pixelSize: 11
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }

                    TextArea {
                        id: notesInput
                        Layout.fillWidth: true
                        Layout.preferredHeight: 56
                        placeholderText: "Notes (optional)"
                        color: "#E7EBFF"
                        font.pixelSize: 11
                        wrapMode: TextArea.Wrap
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: notesInput.activeFocus ? root.accentColor : "#29376B"
                        }
                    }

                    TextField {
                        id: categoryInput
                        Layout.fillWidth: true
                        placeholderText: "Category (optional)"
                        text: "Personal"
                        color: "#E7EBFF"
                        font.pixelSize: 11
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }

                    StyledComboBox {
                        id: priorityPicker
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        model: ["low", "normal", "high", "urgent"]
                        currentIndex: 1
                    }

                    TextField {
                        id: startsAtInput
                        Layout.fillWidth: true
                        placeholderText: "Start ISO 8601 time (optional)"
                        color: "#E7EBFF"
                        font.pixelSize: 10
                        ToolTip.visible: hovered
                        ToolTip.text: "Include a time-zone offset, for example 2026-12-25T09:00:00-05:00."
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }

                    TextField {
                        id: dueAtInput
                        Layout.fillWidth: true
                        placeholderText: "Due ISO 8601 time (optional)"
                        color: "#E7EBFF"
                        font.pixelSize: 10
                        ToolTip.visible: hovered
                        ToolTip.text: "Include a time-zone offset, for example 2026-12-25T11:00:00-05:00."
                        background: Rectangle {
                            radius: 7
                            color: "#080D21"
                            border.color: "#29376B"
                        }
                    }

                    TextField {
                        id: durationInput
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        placeholderText: "Estimated duration in minutes"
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
                        text: root.editingId.length > 0 ? "Save Changes" : "Add Activity"
                        accentColor: root.accentColor
                        onClicked: saveActivity()
                    }

                    PolarisButton {
                        Layout.fillWidth: true
                        Layout.fillHeight: false
                        visible: root.editingId.length > 0
                        outlined: true
                        text: "Cancel Edit"
                        accentColor: root.accentColor
                        onClicked: clearForm()
                    }

                    Item { Layout.fillHeight: true }

                        Text {
                            Layout.fillWidth: true
                            Layout.fillHeight: false
                            text: root.feedback
                            color: root.feedbackError ? "#FF9AAB" : "#91A2D8"
                            font.family: "Arial"
                            font.pixelSize: 9
                            wrapMode: Text.Wrap
                        }
                    }
                }
            }
        }
    }
}
