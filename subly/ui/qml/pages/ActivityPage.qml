import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Subly

// FFmpeg commands and output, results and errors of this session.
Item {
    id: page

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.margin
        anchors.topMargin: 28
        anchors.bottomMargin: 24
        spacing: 18

        PageHeader {
            Layout.fillWidth: true
            title: "Activity log"
            description: "What Subly did since it was opened. Nothing is saved on the disk."
            AppButton {
                objectName: "copyActivity"
                text: "Copy all"; glyph: Glyph.copy; enabled: view.count > 0
                onClicked: app.copyActivity()
            }
            AppButton {
                objectName: "clearActivity"
                text: "Clear"; glyph: Glyph.clear; enabled: view.count > 0
                onClicked: app.activity.clear()
            }
        }
        Surface {
            Layout.fillWidth: true
            Layout.fillHeight: true
            color: Theme.panel

            ListView {
                id: view
                property bool follow: true
                objectName: "activityList"
                anchors.fill: parent
                anchors.margins: 16
                anchors.rightMargin: 8
                clip: true
                model: app.activity
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ThinScrollBar {}
                onMovementEnded: follow = atYEnd
                onCountChanged: if (follow) Qt.callLater(positionViewAtEnd)
                onVisibleChanged: if (visible && follow) Qt.callLater(positionViewAtEnd)
                delegate: AppText {
                    required property string line
                    required property string kind
                    width: ListView.view.width - 24
                    text: line
                    wrapMode: Text.WrapAnywhere
                    font.family: Theme.monoFont
                    font.pixelSize: 12
                    topPadding: kind === "title" ? 10 : 1
                    bottomPadding: 1
                    strong: kind === "title"
                    color: kind === "error" ? Theme.danger : kind === "warning" ? Theme.warning
                         : kind === "title" ? Theme.text : Theme.textMuted
                }
            }
            AppText {
                anchors.centerIn: parent
                visible: view.count === 0
                text: "FFmpeg commands and results will appear here."
                color: Theme.textFaint
            }
        }
    }
}
