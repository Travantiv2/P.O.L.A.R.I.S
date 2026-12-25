import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "pages"

ApplicationWindow {
    id: appWindow

    property string currentTime: systemController.get_current_time()
    property string currentDate: systemController.get_current_date()
    property string activePage: "Home"

    visible: true
    title: "P.O.L.A.R.I.S."
    width: 1000
    height: 650
    color: "#080817"

    Header {
        id: mainHeader
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: 32
        activePage: appWindow.activePage

        onPageSelected: function(page) {
            appWindow.activePage = page
        }
    }

    StackLayout {
        anchors.top: mainHeader.bottom
        anchors.topMargin: 40
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.leftMargin: 32
        anchors.rightMargin: 32
        anchors.bottomMargin: 32

        currentIndex:
            activePage === "Home" ? 0 :
            activePage === "Learning" ? 1 :
            activePage === "Activities" ? 2 :
            activePage === "Routines" ? 3 : 4

        HomePage {
            currentDate: appWindow.currentDate
            currentTime: appWindow.currentTime
        }
        LearningPage {}
        ActivitiesPage {}
        RoutinesPage {}
        InsightsPage {}
    }

    Timer {
        interval: 1000
        running: true
        repeat: true

        onTriggered: {
            currentTime = systemController.get_current_time()
            currentDate = systemController.get_current_date()
        }
    }
}
