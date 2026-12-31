import QtQuick
import QtQuick.Templates as T

T.Button {
    id: control

    property string glyph
    // "primary", "secondary" or "danger"
    property string kind: "secondary"
    readonly property bool filled: kind !== "secondary"

    implicitWidth: row.implicitWidth + leftPadding + rightPadding
    implicitHeight: 40
    leftPadding: glyph ? 14 : 18
    rightPadding: 18
    opacity: enabled ? 1 : 0.45
    scale: pressed ? 0.98 : 1
    hoverEnabled: true
    Accessible.name: text

    Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    Behavior on scale { NumberAnimation { duration: 80 } }

    contentItem: Item {
        Row {
            id: row
            anchors.centerIn: parent
            spacing: 9
            Icon {
                visible: control.glyph !== ""
                glyph: control.glyph
                color: label.color
                height: label.height
            }
            AppText {
                Accessible.ignored: true  // the button already says it
                id: label
                text: control.text
                strong: true
                color: control.filled ? "white" : Theme.text
            }
        }
    }

    background: Rectangle {
        radius: Theme.radiusSmall
        color: {
            if (control.kind === "primary")
                return control.pressed ? Theme.bluePressed : control.hovered ? Theme.blueHover : Theme.blue
            if (control.kind === "danger")
                return control.hovered ? "#D43A56" : "#C22744"
            return control.hovered ? Theme.controlHover : Theme.control
        }
        border.width: control.filled ? 0 : 1
        border.color: control.hovered ? Theme.borderStrong : Theme.border
        Behavior on color { ColorAnimation { duration: Theme.fast } }

        Rectangle {
            anchors.fill: parent
            anchors.margins: -3
            radius: parent.radius + 3
            color: "transparent"
            border.width: 2
            border.color: Theme.cyan
            visible: control.visualFocus
        }
    }
}
