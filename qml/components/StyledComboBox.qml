import QtQuick
import QtQuick.Controls

// Dark themed selector shared by the page forms.
ComboBox {
    id: root

    implicitHeight: 34
    font.family: "Arial"
    font.pixelSize: 11

    contentItem: Text {
        leftPadding: 9
        rightPadding: 26
        text: root.displayText
        color: "#E7EBFF"
        font: root.font
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    indicator: Canvas {
        x: root.width - width - 10
        y: (root.height - height) / 2
        width: 10
        height: 7
        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            ctx.strokeStyle = "#AEB8D8"
            ctx.lineWidth = 1.5
            ctx.lineCap = "round"
            ctx.lineJoin = "round"
            ctx.beginPath()
            ctx.moveTo(1, 1)
            ctx.lineTo(5, 5)
            ctx.lineTo(9, 1)
            ctx.stroke()
        }
    }

    background: Rectangle {
        radius: 7
        color: "#080D21"
        border.color: root.activeFocus ? root.palette.highlight : "#29376B"
    }

    delegate: ItemDelegate {
        required property int index
        required property string modelData
        width: root.width
        height: 31
        highlighted: root.highlightedIndex === index
        contentItem: Text {
            text: modelData
            color: "#E7EBFF"
            font: root.font
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            color: parent.highlighted ? "#25205E" : "#10162E"
        }
    }

    popup: Popup {
        y: root.height - 1
        width: root.width
        padding: 2
        implicitHeight: Math.min(contentItem.implicitHeight + 4, 190)

        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: root.popup.visible ? root.delegateModel : null
            currentIndex: root.highlightedIndex
            ScrollIndicator.vertical: ScrollIndicator {}
        }

        background: Rectangle {
            radius: 7
            color: "#10162E"
            border.color: "#29376B"
        }
    }
}
