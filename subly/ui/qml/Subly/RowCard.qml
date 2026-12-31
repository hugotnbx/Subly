import QtQuick
import QtQuick.Layouts

// One file of a list: leading item, two lines of text, details, status, remove.
Surface {
    id: card
    property alias leading: leadingSlot.data
    property alias details: detailSlot.data
    property string name
    property string target
    property string note
    property string status: "pending"
    property string message
    property real progress: 0
    property bool removable: true
    signal removeRequested()

    readonly property bool hasMessage: status === "failed" || status === "warning" || status === "cancelled"

    implicitHeight: 68
    color: hover.hovered ? Theme.surfaceHover : Theme.surface
    border.color: status === "failed" ? Theme.danger : status === "running" ? Theme.blue : Theme.border
    clip: true
    Accessible.role: Accessible.ListItem
    Accessible.name: name

    HoverHandler { id: hover }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 14
        anchors.rightMargin: 10
        spacing: 14

        Item {
            id: leadingSlot
            implicitWidth: childrenRect.width
            implicitHeight: childrenRect.height
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            AppText {
                id: nameLabel
                Layout.fillWidth: true
                text: card.name
                strong: true
                elide: Text.ElideMiddle
                HoverHandler { id: nameHover }
                Tip { visible: nameHover.hovered && nameLabel.truncated; text: card.name }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 7
                Icon {
                    glyph: card.hasMessage ? Glyph.info : Glyph.arrow
                    size: 11
                    color: card.hasMessage ? Theme.statusColor(card.status) : Theme.textFaint
                }
                AppText {
                    id: targetLabel
                    objectName: "rowDetail"
                    Layout.fillWidth: true
                    text: card.hasMessage ? card.message : card.target
                    color: card.hasMessage ? Theme.statusColor(card.status) : Theme.textMuted
                    font.pixelSize: 13
                    elide: card.hasMessage ? Text.ElideRight : Text.ElideMiddle
                    HoverHandler { id: targetHover }
                    Tip { visible: targetHover.hovered && targetLabel.truncated; text: targetLabel.text }
                }
            }
        }
        AppText {
            visible: card.note !== "" && card.status === "pending"
            text: card.note
            font.pixelSize: 12
            color: Theme.warning
        }
        Row {
            id: detailSlot
            spacing: 8
        }
        StatusLabel {
            Layout.preferredWidth: 96
            status: card.status
            progress: card.progress
        }
        IconButton {
            objectName: "removeRow"
            text: "Remove from list"
            glyph: Glyph.close
            size: 12
            enabled: card.removable
            opacity: card.removable && (hover.hovered || visualFocus) ? 1 : 0
            onClicked: card.removeRequested()
        }
    }

    ProgressLine {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
        height: 3
        visible: card.status === "running"
        value: card.progress
    }
}
