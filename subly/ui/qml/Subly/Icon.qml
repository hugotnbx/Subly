import QtQuick

Text {
    property string glyph
    property int size: 16

    text: glyph
    color: Theme.text
    font.family: Theme.iconFont
    font.pixelSize: Theme.bundledIcons ? Math.round(size * 1.2) : size
    horizontalAlignment: Text.AlignHCenter
    verticalAlignment: Text.AlignVCenter
    Accessible.ignored: true
}
