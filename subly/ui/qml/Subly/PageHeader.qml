import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: header
    property string title
    property string description
    default property alias actions: buttons.data

    spacing: 4

    RowLayout {
        Layout.fillWidth: true
        Layout.minimumHeight: 40
        spacing: 24
        AppText {
            Layout.fillWidth: true
            text: header.title
            font.family: Theme.displayFont
            font.pixelSize: 28
            strong: true
            elide: Text.ElideRight
            Accessible.role: Accessible.Heading
        }
        Row {
            id: buttons
            spacing: 10
        }
    }
    AppText {
        Layout.fillWidth: true
        text: header.description
        color: Theme.textMuted
        wrapMode: Text.Wrap
    }
}
