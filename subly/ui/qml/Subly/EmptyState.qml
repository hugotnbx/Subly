import QtQuick
import QtQuick.Layouts
import QtQuick.Shapes

// First screen of a page: where to drop, what to pick, how files must be named.
Item {
    id: root
    property string glyph
    property string title
    property string detail
    property var examples: []
    default property alias buttons: buttonRow.data

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: Theme.borderStrong
            strokeWidth: 1.5
            strokeStyle: ShapePath.DashLine
            dashPattern: [5, 5]
            fillColor: Theme.dark ? "#66111A2E" : "#99FFFFFF"
            PathRectangle { x: 1; y: 1; width: root.width - 2; height: root.height - 2; radius: 18 }
        }
    }

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 620)
        spacing: 10

        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            Layout.bottomMargin: 8
            implicitWidth: 72
            implicitHeight: 72
            radius: 20
            color: Theme.blueSoft
            Icon { anchors.centerIn: parent; glyph: root.glyph; size: 32; color: Theme.accentText }
        }
        AppText {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: root.title
            font.family: Theme.displayFont
            font.pixelSize: 21
            strong: true
            wrapMode: Text.Wrap
        }
        AppText {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignHCenter
            text: root.detail
            color: Theme.textMuted
            wrapMode: Text.Wrap
        }
        Row {
            id: buttonRow
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 12
            spacing: 10
        }
        Column {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 22
            spacing: 7
            visible: root.examples.length > 0
            Repeater {
                model: root.examples
                Row {
                    required property var modelData
                    spacing: 10
                    Icon { height: example.height; glyph: modelData.glyph; size: 13; color: Theme.accentText }
                    AppText { id: example; text: modelData.name; font.family: Theme.monoFont; font.pixelSize: 12 }
                    AppText { height: example.height; text: modelData.note; font.pixelSize: 12; color: Theme.textFaint }
                }
            }
        }
    }
}
