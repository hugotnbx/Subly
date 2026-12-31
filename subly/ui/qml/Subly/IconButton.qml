import QtQuick
import QtQuick.Templates as T

T.Button {
    id: control

    property string glyph
    property int size: 15

    implicitWidth: 34
    implicitHeight: 34
    hoverEnabled: true
    opacity: enabled ? 1 : 0.4
    Accessible.name: text

    contentItem: Icon {
        glyph: control.glyph
        size: control.size
        color: control.hovered ? Theme.text : Theme.textMuted
    }
    background: Rectangle {
        radius: Theme.radiusSmall
        color: Theme.controlHover
        opacity: control.hovered || control.visualFocus ? 1 : 0
        border.width: control.visualFocus ? 2 : 0
        border.color: Theme.cyan
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }

    Tip { visible: control.hovered && control.text !== ""; text: control.text }
}
