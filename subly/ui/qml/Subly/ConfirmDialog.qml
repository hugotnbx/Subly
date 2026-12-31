import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic

Popup {
    id: dialog
    property string title
    property string text
    property string acceptText: "Continue"
    property string rejectText: "Cancel"
    property bool danger: false
    property var onAccept: null

    function ask(options) {
        title = options.title
        text = options.text
        acceptText = options.accept
        rejectText = options.reject ?? "Cancel"
        danger = options.danger ?? false
        onAccept = options.action
        open()
    }

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(460, parent ? parent.width - 48 : 460)
    padding: 26
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape
    onOpened: acceptButton.forceActiveFocus()

    Overlay.modal: Rectangle {
        color: Theme.scrim
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
    background: Rectangle {
        color: Theme.panel
        radius: 16
        border.color: Theme.borderStrong
    }
    enter: Transition {
        NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.fast }
        NumberAnimation { property: "scale"; from: 0.96; to: 1; duration: Theme.normal; easing.type: Easing.OutCubic }
    }
    exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: Theme.fast } }

    contentItem: ColumnLayout {
        spacing: 12
        AppText {
            Layout.fillWidth: true
            text: dialog.title
            font.family: Theme.displayFont
            font.pixelSize: 20
            strong: true
            wrapMode: Text.Wrap
        }
        AppText {
            Layout.fillWidth: true
            text: dialog.text
            color: Theme.textMuted
            wrapMode: Text.Wrap
            lineHeight: 1.2
        }
        Row {
            Layout.alignment: Qt.AlignRight
            Layout.topMargin: 12
            spacing: 10
            AppButton {
                objectName: "rejectButton"
                text: dialog.rejectText
                onClicked: dialog.close()
            }
            AppButton {
                id: acceptButton
                objectName: "acceptButton"
                kind: dialog.danger ? "danger" : "primary"
                text: dialog.acceptText
                Keys.onReturnPressed: clicked()
                Keys.onEnterPressed: clicked()
                onClicked: {
                    dialog.close()
                    if (dialog.onAccept) dialog.onAccept()
                }
            }
        }
    }
}
