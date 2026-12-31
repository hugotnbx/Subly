import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

// Listed files that the rules leave untouched, each with its reason.
Column {
    id: root
    property var model
    property bool removable: true
    property bool open: true
    signal removeRequested(string path)

    visible: model.count > 0
    spacing: 2
    topPadding: 14
    bottomPadding: 8

    T.Button {
        id: toggle
        width: parent.width
        height: 36
        hoverEnabled: true
        onClicked: root.open = !root.open
        Accessible.name: label.text
        contentItem: Row {
            spacing: 9
            Icon {
                height: parent.height
                glyph: Glyph.chevron
                size: 11
                color: Theme.textMuted
                rotation: root.open ? 0 : -90
                Behavior on rotation { NumberAnimation { duration: Theme.fast } }
            }
            AppText {
                id: label
                Accessible.ignored: true  // the button already says it
                height: parent.height
                strong: true
                color: toggle.hovered || toggle.visualFocus ? Theme.text : Theme.textMuted
                text: root.model.count === 1 ? "1 file will be left as is"
                                             : root.model.count + " files will be left as is"
            }
        }
    }
    Repeater {
        model: root.open ? root.model : null
        Item {
            id: entry
            required property string path
            required property string name
            required property string reason
            width: root.width
            height: 38
            HoverHandler { id: hover }
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 10
                spacing: 12
                AppText {
                    id: fileName
                    Layout.preferredWidth: entry.width * 0.4
                    text: entry.name
                    color: Theme.textMuted
                    font.pixelSize: 13
                    elide: Text.ElideMiddle
                    HoverHandler { id: nameHover }
                    Tip { visible: nameHover.hovered && fileName.truncated; text: entry.name }
                }
                AppText {
                    id: why
                    Layout.fillWidth: true
                    text: entry.reason
                    color: Theme.textFaint
                    font.pixelSize: 13
                    elide: Text.ElideRight
                    HoverHandler { id: whyHover }
                    Tip { visible: whyHover.hovered && why.truncated; text: entry.reason }
                }
                IconButton {
                    text: "Remove from list"
                    glyph: Glyph.close
                    size: 11
                    enabled: root.removable
                    opacity: root.removable && (hover.hovered || visualFocus) ? 1 : 0
                    onClicked: root.removeRequested(entry.path)
                }
            }
        }
    }
}
