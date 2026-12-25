import QtQuick
import QtQuick.Layouts

RowLayout {
    id: root

    property string activePage: "Home"
    signal pageSelected(string page)

    ColumnLayout {
        Text {
            text: "P.O.L.A.R.I.S."
            color: "#FFFFFF"
            font.pixelSize: 28
            font.bold: true
        }

        Text {
            text: "Navigate Your Potential."
            color: "#B7B5C9"
            font.pixelSize: 13
        }
    }

    Item {
        Layout.fillWidth: true
    }

    Navigation {
        activePage: root.activePage
        onPageSelected: function(page) {
            root.pageSelected(page)
        }
    }
}
