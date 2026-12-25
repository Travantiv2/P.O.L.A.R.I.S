import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

// Calendar for selecting days, reviewing events, and adding appointments.
Item {
    id: root

    property color accentColor: "#7547E8"
    property bool lightTheme: false
    property string selectedTab: "Calendar"
    property string selectedDate: currentDateKey()
    property string feedback: ""

    ListModel { id: eventModel }
    ListModel { id: calendarModel }

    function pad(value) {
        return ("0" + value).slice(-2)
    }

    function dateKey(year, month, day) {
        return year + "-" + pad(month + 1) + "-" + pad(day)
    }

    function currentDateKey() {
        var today = new Date()
        return dateKey(today.getFullYear(), today.getMonth(), today.getDate())
    }

    function eventCountFor(date) {
        var count = 0
        for (var i = 0; i < eventModel.count; ++i) {
            if (eventModel.get(i).eventDate === date)
                count++
        }
        return count
    }

    function nextEventIndex() {
        var today = currentDateKey()
        var candidate = -1
        var candidateDate = "9999-12-31"
        for (var i = 0; i < eventModel.count; ++i) {
            var eventDate = eventModel.get(i).eventDate
            if (eventDate >= today && eventDate < candidateDate) {
                candidate = i
                candidateDate = eventDate
            }
        }
        return candidate
    }

    function rebuildCalendar() {
        calendarModel.clear()
        var firstWeekday = new Date(viewYear, viewMonth, 1).getDay()
        var monthDays = new Date(viewYear, viewMonth + 1, 0).getDate()
        var previousMonthDays = new Date(viewYear, viewMonth, 0).getDate()

        for (var index = 0; index < 42; ++index) {
            var day = index - firstWeekday + 1
            var inMonth = day >= 1 && day <= monthDays
            var cellDate
            if (day < 1)
                cellDate = new Date(viewYear, viewMonth - 1, previousMonthDays + day)
            else if (day > monthDays)
                cellDate = new Date(viewYear, viewMonth + 1, day - monthDays)
            else
                cellDate = new Date(viewYear, viewMonth, day)

            var cellKey = dateKey(cellDate.getFullYear(), cellDate.getMonth(), cellDate.getDate())
            calendarModel.append({
                date: cellKey,
                dayNumber: cellDate.getDate(),
                inMonth: inMonth,
                hasEvent: eventCountFor(cellKey) > 0
            })
        }
    }

    function changeMonth(delta) {
        var date = new Date(viewYear, viewMonth + delta, 1)
        viewYear = date.getFullYear()
        viewMonth = date.getMonth()
        rebuildCalendar()
    }

    function saveEvents() {
        var rows = []
        for (var i = 0; i < eventModel.count; ++i)
            rows.push(eventModel.get(i))
        if (!systemController.save_collection("events", JSON.stringify(rows)))
            feedback = "Couldn't save calendar events."
        rebuildCalendar()
    }

    function loadEvents() {
        var saved = JSON.parse(systemController.load_collection("events"))
        var today = new Date()
        var initial = saved === null ? [
            { recordId: 1, title: "Focus Block", eventDate: currentDateKey(), eventTime: "2:00 PM" },
            { recordId: 2, title: "Project Deadline", eventDate: dateKey(today.getFullYear(), today.getMonth(), today.getDate() + 3), eventTime: "9:00 AM" }
        ] : saved
        for (var i = 0; i < initial.length; ++i)
            eventModel.append(initial[i])
        if (saved === null)
            saveEvents()
        else
            rebuildCalendar()
    }

    function addEvent() {
        var title = eventName.text.trim()
        if (title.length === 0) {
            feedback = "Enter an event name first."
            return
        }
        var dateText = eventDate.text.trim()
        var parsedDate = new Date(dateText + "T00:00:00")
        if (!/^\d{4}-\d{2}-\d{2}$/.test(dateText)
                || isNaN(parsedDate.getTime())
                || dateKey(parsedDate.getFullYear(), parsedDate.getMonth(), parsedDate.getDate()) !== dateText) {
            feedback = "Use a date in YYYY-MM-DD format."
            return
        }
        eventModel.append({
            recordId: Date.now(),
            title: title,
            eventDate: dateText,
            eventTime: eventTime.text.trim() || "Any time"
        })
        saveEvents()
        eventName.clear()
        feedback = "Event added."
    }

    function removeEvent(index) {
        eventModel.remove(index)
        saveEvents()
    }

    function monthTitle() {
        var monthNames = [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ]
        return monthNames[viewMonth] + " " + viewYear
    }

    property int viewYear: new Date().getFullYear()
    property int viewMonth: new Date().getMonth()

    Component.onCompleted: loadEvents()

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 8
        spacing: 10

        // Scheduling title and the three calendar views.
        ColumnLayout {
            Layout.fillWidth: true
            Layout.preferredHeight: 76
            spacing: 5

            PageHeading {
                iconName: "scheduling"
                title: "Scheduling"
                subtitle: "Plan your time. Stay on track."
                accentColor: root.accentColor
                lightTheme: root.lightTheme
            }

            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                PillTabs {
                    tabs: ["Calendar", "Upcoming", "Events"]
                    currentTab: root.selectedTab
                    accentColor: root.accentColor
                    onSelected: function(tab) {
                        root.selectedTab = tab
                    }
                }
            }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex:
                root.selectedTab === "Calendar" ? 0 :
                root.selectedTab === "Upcoming" ? 1 : 2

            // Month grid and the selected day's event list.
            Item {
                RowLayout {
                    anchors.fill: parent
                    spacing: 12

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 3
                        title: monthTitle()

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 5

                            RowLayout {
                                Layout.fillWidth: true
                                Text {
                                    text: "Sun   Mon   Tue   Wed   Thu   Fri   Sat"
                                    color: "#8794B7"
                                    font.family: "Arial"
                                    font.pixelSize: 9
                                    Layout.fillWidth: true
                                }
                                PolarisButton {
                                    text: "‹"
                                    outlined: true
                                    accentColor: root.accentColor
                                    onClicked: changeMonth(-1)
                                }
                                PolarisButton {
                                    text: "›"
                                    outlined: true
                                    accentColor: root.accentColor
                                    onClicked: changeMonth(1)
                                }
                            }

                            GridView {
                                id: monthGrid
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                model: calendarModel
                                cellWidth: width / 7
                                cellHeight: height / 6
                                interactive: false

                                delegate: Rectangle {
                                    required property string date
                                    required property int dayNumber
                                    required property bool inMonth
                                    required property bool hasEvent
                                    width: monthGrid.cellWidth - 3
                                    height: monthGrid.cellHeight - 3
                                    radius: 5
                                    color: date === root.selectedDate ? root.accentColor : "#080E25"
                                    border.color: date === root.selectedDate ? "#B7A8FF" : "#1C2A55"

                                    Text {
                                        anchors.centerIn: parent
                                        text: dayNumber
                                        color: inMonth ? "#D5DDF8" : "#596584"
                                        font.family: "Arial"
                                        font.pixelSize: 10
                                    }
                                    Rectangle {
                                        visible: hasEvent
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        anchors.bottom: parent.bottom
                                        anchors.bottomMargin: 3
                                        width: 4
                                        height: 4
                                        radius: 2
                                        color: "#53BFFF"
                                    }
                                    MouseArea {
                                        anchors.fill: parent
                                        onClicked: {
                                            root.selectedDate = date
                                            eventDate.text = date
                                        }
                                    }
                                }
                            }
                        }
                    }

                    DashboardCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 2
                        title: "Next Event"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 10

                            Rectangle {
                                Layout.alignment: Qt.AlignHCenter
                                Layout.preferredWidth: 54
                                Layout.preferredHeight: 54
                                radius: 12
                                color: "#151B49"
                                border.color: root.accentColor
                                Text {
                                    anchors.centerIn: parent
                                    text: root.nextEventIndex() < 0
                                          ? "—"
                                          : eventModel.get(root.nextEventIndex()).eventDate.slice(8, 10)
                                    color: "#E1E7FF"
                                    font.family: "Arial"
                                    font.pixelSize: 22
                                    font.bold: true
                                }
                            }

                            Text {
                                Layout.fillWidth: true
                                text: root.nextEventIndex() < 0
                                      ? "You're all caught up."
                                      : eventModel.get(root.nextEventIndex()).title
                                color: "#E1E7FF"
                                font.family: "Arial"
                                font.pixelSize: 15
                                font.bold: true
                                horizontalAlignment: Text.AlignHCenter
                                wrapMode: Text.Wrap
                            }

                            Text {
                                Layout.fillWidth: true
                                text: root.nextEventIndex() < 0
                                      ? "No upcoming events on your calendar."
                                      : eventModel.get(root.nextEventIndex()).eventDate
                                        + " · " + eventModel.get(root.nextEventIndex()).eventTime
                                color: "#9EABD0"
                                font.family: "Arial"
                                font.pixelSize: 10
                                horizontalAlignment: Text.AlignHCenter
                                wrapMode: Text.Wrap
                            }

                            Item { Layout.fillHeight: true }

                            PolarisButton {
                                Layout.fillWidth: true
                                text: "View Upcoming"
                                accentColor: root.accentColor
                                onClicked: root.selectedTab = "Upcoming"
                            }
                            PolarisButton {
                                Layout.fillWidth: true
                                text: "Manage Events"
                                outlined: true
                                accentColor: root.accentColor
                                onClicked: root.selectedTab = "Events"
                            }
                        }
                    }
                }
            }

            // Date-sorted list of upcoming events.
            DashboardCard {
                title: "Upcoming Events"
                ListView {
                    id: upcomingList
                    anchors.fill: parent
                    model: eventModel
                    clip: true
                    spacing: 5
                    delegate: RowLayout {
                        required property int index
                        required property string title
                        required property string eventDate
                        required property string eventTime
                        width: upcomingList.width
                        height: 36
                        Rectangle {
                            Layout.preferredWidth: 28
                            Layout.preferredHeight: 28
                            radius: 7
                            color: "#151B49"
                            Text {
                                anchors.centerIn: parent
                                text: eventDate.slice(8, 10)
                                color: "#DDE5FF"
                                font.family: "Arial"
                                font.pixelSize: 10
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
                                text: eventDate + " · " + eventTime
                                color: "#8F9BBE"
                                font.family: "Arial"
                                font.pixelSize: 9
                            }
                        }
                        PolarisButton {
                            text: "View"
                            outlined: true
                            onClicked: {
                                root.selectedDate = eventDate
                                root.viewYear = Number(eventDate.slice(0, 4))
                                root.viewMonth = Number(eventDate.slice(5, 7)) - 1
                                rebuildCalendar()
                                root.selectedTab = "Calendar"
                            }
                        }
                    }
                }
            }

            // Full event list for reviewing or deleting scheduled items.
            DashboardCard {
                title: "All Events"
                RowLayout {
                    anchors.fill: parent
                    spacing: 10

                    ListView {
                        id: allEventsList
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.preferredWidth: 2
                        model: eventModel
                        clip: true
                        spacing: 4
                        delegate: RowLayout {
                            required property int index
                            required property string title
                            required property string eventDate
                            required property string eventTime
                            width: allEventsList.width
                            height: 34
                            Text {
                                text: eventDate
                                color: "#9EABD0"
                                font.family: "Arial"
                                font.pixelSize: 10
                            }
                            Text {
                                text: title
                                color: "#E1E7FF"
                                font.family: "Arial"
                                font.pixelSize: 11
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }
                            Text {
                                text: eventTime
                                color: "#9EABD0"
                                font.family: "Arial"
                                font.pixelSize: 10
                            }
                            PolarisButton {
                                text: "Remove"
                                outlined: true
                                onClicked: removeEvent(index)
                            }
                        }
                    }

                    DashboardCard {
                        Layout.preferredWidth: 1
                        Layout.minimumWidth: 235
                        Layout.fillHeight: true
                        title: "Add Event"

                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 7
                            TextField {
                                id: eventName
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                placeholderText: "Event name"
                                color: "#E7EBFF"
                                font.pixelSize: 11
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }
                            TextField {
                                id: eventDate
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: root.selectedDate
                                placeholderText: "YYYY-MM-DD"
                                color: "#E7EBFF"
                                font.pixelSize: 11
                                background: Rectangle {
                                    radius: 7
                                    color: "#080D21"
                                    border.color: "#29376B"
                                }
                            }
                            TextField {
                                id: eventTime
                                Layout.fillWidth: true
                                Layout.fillHeight: false
                                text: "9:00 AM"
                                placeholderText: "Time"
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
                                text: "Add Event"
                                accentColor: root.accentColor
                                onClicked: addEvent()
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
    }
}
