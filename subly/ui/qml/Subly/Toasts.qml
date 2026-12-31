import QtQuick
import QtQuick.Layouts

Item {
    id: root
    width: 380

    function show(kind, title, text) {
        if (list.count >= 4)
            list.remove(0)
        list.append({ kind: kind, title: title, body: text })
    }

    ListModel { id: list }

    Column {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        spacing: 10
        move: Transition { NumberAnimation { property: "y"; duration: Theme.normal; easing.type: Easing.OutCubic } }

        Repeater {
            model: list
            Surface {
                id: toast
                required property int index
                required property string kind
                required property string title
                required property string body
                readonly property color tint: kind === "success" ? Theme.success : kind === "error" ? Theme.danger
                                            : kind === "warning" ? Theme.warning : Theme.accentText
                objectName: "toast"
                width: root.width
                height: column.implicitHeight + 28
                color: Theme.control
                border.color: Theme.borderStrong
                Accessible.role: Accessible.AlertMessage
                Accessible.name: title + ". " + body

                NumberAnimation on opacity { from: 0; to: 1; duration: Theme.normal }
                transform: Translate {
                    NumberAnimation on x { from: 40; to: 0; duration: Theme.normal; easing.type: Easing.OutCubic }
                }

                Timer {
                    interval: toast.kind === "error" ? 9000 : 5000
                    running: !hover.hovered
                    onTriggered: list.remove(toast.index)
                }
                HoverHandler { id: hover }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 16
                    anchors.rightMargin: 8
                    spacing: 13
                    Icon {
                        size: 18
                        color: toast.tint
                        glyph: toast.kind === "success" ? Glyph.success : toast.kind === "error" ? Glyph.error
                             : toast.kind === "warning" ? Glyph.warning : Glyph.info
                    }
                    ColumnLayout {
                        id: column
                        Layout.fillWidth: true
                        spacing: 2
                        AppText { Layout.fillWidth: true; text: toast.title; strong: true; wrapMode: Text.Wrap }
                        AppText {
                            Layout.fillWidth: true
                            visible: text !== ""
                            text: toast.body
                            color: Theme.textMuted
                            font.pixelSize: 13
                            wrapMode: Text.Wrap
                        }
                    }
                    IconButton {
                        text: "Dismiss"
                        glyph: Glyph.close
                        size: 11
                        onClicked: list.remove(toast.index)
                    }
                }
            }
        }
    }
}
