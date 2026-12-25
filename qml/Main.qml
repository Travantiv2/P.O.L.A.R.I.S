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

Text {
    text: systemController.get_greeting()

    color: "#FFFFFF"

    font.pixelSize: 24
    font.bold: true

    anchors.top: parent.top
    anchors.left: parent.left
    anchors.topMargin: 120
    anchors.leftMargin: 32
}
}