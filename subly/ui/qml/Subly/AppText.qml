import QtQuick

Text {
    property bool strong: false

    color: Theme.text
    font.family: Theme.textFont
    font.pixelSize: 14
    font.weight: strong ? Font.DemiBold : Font.Normal
    textFormat: Text.PlainText
    verticalAlignment: Text.AlignVCenter
    Accessible.role: Accessible.StaticText
    Accessible.name: text
}
