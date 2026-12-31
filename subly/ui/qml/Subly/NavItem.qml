import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

T.Button {
    id: item

    property string glyph
    property bool selected: false
    property real busyProgress: -1

    implicitHeight: 44
    hoverEnabled: true
    Accessible.name: text

    contentItem: RowLayout {
        spacing: 12
        Icon {
            Layout.leftMargin: 14
            Layout.preferredWidth: 20
            glyph: item.glyph
            size: 17
            color: item.selected ? Theme.accentText : Theme.textMuted
        }
        AppText {
            Accessible.ignored: true  // the button already says it
            Layout.fillWidth: true
            text: item.text
            strong: item.selected
            color: item.selected || item.hovered ? Theme.text : Theme.textMuted
            elide: Text.ElideRight
        }
        AppText {
            Accessible.ignored: true  // the button already says it
            Layout.rightMargin: 12
            visible: item.busyProgress >= 0
            text: Math.floor(item.busyProgress * 100) + "%"
            font.pixelSize: 12
            strong: true
            color: Theme.accentText
        }
    }

    background: Rectangle {
        radius: Theme.radiusSmall
        color: item.selected ? Theme.blueSoft : Theme.control
        opacity: item.selected ? 1 : item.hovered || item.visualFocus ? 0.6 : 0
        border.width: item.visualFocus ? 2 : 0
        border.color: Theme.cyan
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }

        Rectangle {
            width: 3
            height: item.selected ? 20 : 0
            radius: 2
            anchors.verticalCenter: parent.verticalCenter
            color: Theme.accentText
            Behavior on height { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutBack } }
        }
    }
}
