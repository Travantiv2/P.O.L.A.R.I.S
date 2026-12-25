import QtQuick

// Reusable framed surface for dashboard content.
Rectangle {
    id: root

    property string title: ""
    property string subtitle: ""
    property color accentColor: "#7547E8"
    default property alias content: cardContent.data

    radius: 11
    color: "#090E25"
    border.color: "#29376B"
    border.width: 1

    // Card heading and optional supporting text.
    Column {
        id: cardHeading
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.leftMargin: 16
        anchors.topMargin: 13
        spacing: 3

        Text {
            text: root.title
            color: "#E8ECFF"
            font.family: "Arial"
            font.pixelSize: 14
            font.bold: true
            visible: text.length > 0
        }

        Text {
            text: root.subtitle
            color: "#9FAACC"
            font.family: "Arial"
            font.pixelSize: 11
            visible: text.length > 0
        }
    }

    // Page-specific controls are placed inside the content area.
    Item {
        id: cardContent
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: cardHeading.bottom
        anchors.bottom: parent.bottom
        anchors.leftMargin: 14
        anchors.rightMargin: 14
        anchors.topMargin: 9
        anchors.bottomMargin: 12
    }
}
