import QtQuick

// Reusable framed surface for dashboard content.
Rectangle {
    id: root

    property string title: ""
    property string subtitle: ""
    property color accentColor: "#7547E8"
    default property alias content: cardContent.data

    radius: 12
    gradient: Gradient {
        GradientStop { position: 0; color: "#E6111740" }
        GradientStop { position: 1; color: "#E6080C24" }
    }
    border.color: "#3A458F"
    border.width: 1

    // Soft top-edge highlight
    Rectangle {
        anchors.top: parent.top
        anchors.horizontalCenter: parent.horizontalCenter
        width: parent.width * 0.6
        height: 1
        color: root.accentColor
        opacity: 0.8
    }

    // Card heading and optional supporting text.
    Column {
        id: cardHeading
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.margins: 16
        anchors.topMargin: 14
        spacing: 4

        Text {
            width: parent.width
            text: root.title
            color: "#F0F2FF"
            font.family: "Arial"
            font.pixelSize: 15
            font.bold: true
            elide: Text.ElideRight
            visible: text.length > 0
        }

        Text {
            width: parent.width
            text: root.subtitle
            color: "#AAB4D8"
            font.family: "Arial"
            font.pixelSize: 11
            wrapMode: Text.WordWrap
            visible: text.length > 0
        }
    }

    // Page-specific controls are placed inside the content area.
    Item {
        id: cardContent
        anchors.fill: parent
        anchors.leftMargin: 14
        anchors.rightMargin: 14
        anchors.bottomMargin: 12
        anchors.topMargin: root.title || root.subtitle ? cardHeading.height + 24 : 12
    }
}
