import QtQuick
import QtQuick.Templates as T

T.TextField {
    id: field
    property bool invalid: false

    implicitHeight: 42
    leftPadding: 14
    rightPadding: 14
    verticalAlignment: TextInput.AlignVCenter
    color: Theme.text
    placeholderTextColor: Theme.textFaint
    selectionColor: Theme.blue
    selectedTextColor: "white"
    font.family: Theme.textFont
    font.pixelSize: 15
    selectByMouse: true
    hoverEnabled: true

    background: Rectangle {
        radius: Theme.radiusSmall
        color: Theme.panel
        border.width: field.activeFocus ? 2 : 1
        border.color: field.invalid ? Theme.danger
                    : field.activeFocus ? Theme.blue
                    : field.hovered ? Theme.borderStrong : Theme.border
    }

    AppText {
        x: field.leftPadding
        height: parent.height
        width: parent.width - field.leftPadding - field.rightPadding
        visible: field.text === "" && field.preeditText === ""
        text: field.placeholderText
        color: field.placeholderTextColor
        font: field.font
        elide: Text.ElideRight
        horizontalAlignment: field.horizontalAlignment
    }
}
