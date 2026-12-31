import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T

T.Button {
    id: card
    property string title
    property string description
    property string glyph
    property bool wide: false  // one low card on its own row

    hoverEnabled: true
    implicitHeight: wide ? 92 : 176
    padding: 22
    Accessible.name: title
    Accessible.description: description

    background: Surface {
        color: card.hovered ? Theme.surfaceHover : Theme.surface
        border.color: card.visualFocus ? Theme.cyan : card.hovered ? Theme.blue : Theme.border
        border.width: card.visualFocus ? 2 : 1
    }

    contentItem: GridLayout {
        columnSpacing: 16
        rowSpacing: 6
        Rectangle {
            Layout.row: 0
            Layout.column: 0
            Layout.rowSpan: card.wide ? 2 : 1
            Layout.bottomMargin: card.wide ? 0 : 10
            implicitWidth: 46
            implicitHeight: 46
            radius: 11
            gradient: Gradient {
                GradientStop { position: 0; color: "#1899F5" }
                GradientStop { position: 1; color: "#1D4FF0" }
            }
            Icon { anchors.centerIn: parent; glyph: card.glyph; size: 21; color: "white" }
        }
        Icon {
            Layout.row: 0
            Layout.column: 2
            Layout.rowSpan: card.wide ? 2 : 1
            Layout.alignment: Qt.AlignRight | Qt.AlignVCenter
            Layout.bottomMargin: card.wide ? 0 : 10
            glyph: Glyph.arrow
            size: 15
            color: card.hovered ? Theme.accentText : Theme.textFaint
            transform: Translate {
                x: card.hovered ? 0 : -6
                Behavior on x { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
            }
        }
        AppText {
            Accessible.ignored: true  // the button already says it
            Layout.row: card.wide ? 0 : 1
            Layout.column: card.wide ? 1 : 0
            Layout.columnSpan: card.wide ? 1 : 3
            Layout.fillWidth: true
            text: card.title
            font.family: Theme.displayFont
            font.pixelSize: 18
            strong: true
        }
        AppText {
            Accessible.ignored: true  // the button already says it
            Layout.row: card.wide ? 1 : 2
            Layout.column: card.wide ? 1 : 0
            Layout.columnSpan: card.wide ? 1 : 3
            Layout.fillWidth: true
            Layout.fillHeight: true
            text: card.description
            color: Theme.textMuted
            wrapMode: Text.Wrap
            verticalAlignment: Text.AlignTop
            lineHeight: 1.15
        }
    }
}
