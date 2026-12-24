import QtQuick
import QtQuick.Controls

ApplicationWindow {
    visible: true

    title: "P.O.L.A.R.I.S."
    width: 1000
    height: 650
    color: "#080817"

Text {
    text: "P.O.L.A.R.I.S."

    color: "#FFFFFF"

    font.pixelSize: 28
    font.bold: true

    anchors.top: parent.top
    anchors.left: parent.left
    anchors.margins: 32
}

Text {
    text: "Navigate Your Potential."

    color: "#B7B5C9"

    font.pixelSize: 13

    anchors.top: parent.top
    anchors.left: parent.left
    anchors.topMargin: 68
    anchors.leftMargin: 34
}

Rectangle {
    width: 180
    height: 180

    radius: 90

    color: "#151426"

    border.color: "#3989F5"
    border.width: 2

    anchors.centerIn: parent
}

Rectangle {
    width: 220
    height: 220

    radius: 110

    color: "transparent"

    border.color: "#7547E8"
    border.width: 1

    anchors.centerIn: parent
}

Text {
    text: "✦"

    color: "#3989F5"

    font.pixelSize: 64

    anchors.centerIn: parent
}
}