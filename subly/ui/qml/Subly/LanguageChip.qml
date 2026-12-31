import QtQuick

// One language slot of a video: filled when its SRT was found.
Rectangle {
    id: chip
    property string code
    property string file
    property bool showFile: false
    readonly property bool found: file !== ""

    implicitWidth: content.implicitWidth + 18
    implicitHeight: 26
    radius: 13
    color: found ? Theme.blueSoft : "transparent"
    border.width: 1
    border.color: found ? Theme.blue : Theme.border
    Accessible.role: Accessible.StaticText
    Accessible.name: code + (found ? ": " + file : ": no subtitles")

    Row {
        id: content
        anchors.centerIn: parent
        spacing: 6
        Icon {
            height: parent.height
            glyph: chip.found ? Glyph.check : Glyph.remove
            size: 11
            color: chip.found ? Theme.accentText : Theme.textFaint
        }
        AppText {
            text: chip.code
            strong: true
            font.pixelSize: 12
            color: chip.found ? Theme.text : Theme.textFaint
        }
    }

    HoverHandler { id: hover }
    Tip { visible: hover.hovered; text: chip.found ? chip.file : "No " + chip.code + " subtitles" }
}
