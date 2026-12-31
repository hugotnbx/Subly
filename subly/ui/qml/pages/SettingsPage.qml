import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Dialogs
import Subly

Item {
    id: page

    FileDialog {
        id: dialog
        objectName: "toolDialog"
        property string tool
        title: "Select " + tool
        nameFilters: Qt.platform.os === "windows" ? [tool + " (" + tool + "*.exe)", "Programs (*.exe)"]
                                                : [tool + " (" + tool + "*)", "All files (*)"]
        onAccepted: app.chooseTool(tool, selectedFile)
    }

    component ToolRow: RowLayout {
        id: row
        property string tool
        property string title
        property string purpose
        property var info
        spacing: 16
        Icon {
            glyph: app.checkingTools ? Glyph.refresh : row.info.available ? Glyph.success : Glyph.error
            size: 20
            color: app.checkingTools ? Theme.textFaint : row.info.available ? Theme.success : Theme.danger
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            AppText {
                Layout.fillWidth: true
                elide: Text.ElideRight
                strong: true
                text: row.info.available ? row.title + "  " + row.info.version
                    : app.checkingTools ? row.title : row.title + " not found"
            }
            AppText {
                Layout.fillWidth: true
                font.pixelSize: 13
                color: Theme.textMuted
                elide: Text.ElideMiddle
                text: row.info.available ? row.info.source + "  ·  " + row.info.path : row.purpose
            }
            AppText {
                Layout.fillWidth: true
                visible: row.info.ignoredPath !== ""
                font.pixelSize: 13
                color: Theme.warning
                elide: Text.ElideMiddle
                text: "The chosen file does not work: " + row.info.ignoredPath
            }
        }
        AppButton {
            objectName: "browse-" + row.tool
            text: "Browse"
            glyph: Glyph.folder
            enabled: !app.busy
            onClicked: { dialog.tool = row.tool; dialog.open() }
        }
    }

    Flickable {
        anchors.fill: parent
        contentHeight: content.implicitHeight + 60
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ThinScrollBar {}

        ColumnLayout {
            id: content
            x: Theme.margin
            y: 28
            width: Math.min(parent.width - 2 * Theme.margin, 860)
            spacing: 18

            PageHeader { Layout.fillWidth: true; title: "Settings"; description: "FFmpeg location and appearance." }

            Surface {
                Layout.fillWidth: true
                implicitHeight: toolsColumn.implicitHeight + 44
                ColumnLayout {
                    id: toolsColumn
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 22 }
                    spacing: 18
                    ToolRow {
                        Layout.fillWidth: true
                        tool: "ffmpeg"; title: "FFmpeg"; info: app.ffmpeg
                        purpose: "Needed to add or shift subtitles."
                    }
                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
                    ToolRow {
                        Layout.fillWidth: true
                        tool: "ffprobe"; title: "FFprobe"; info: app.ffprobe
                        purpose: "Optional. Shows the length and tracks of a video."
                    }
                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 16
                        AppText {
                            Layout.fillWidth: true
                            color: Theme.textMuted
                            font.pixelSize: 13
                            wrapMode: Text.Wrap
                            lineHeight: 1.2
                            text: "Subly tries the file you chose, then a folder named “ffmpeg” next to Subly, then the PATH of this computer. To use a portable copy, put FFmpeg and FFprobe in:\n" + app.portableFolder
                        }
                        AppButton {
                            objectName: "detectTools"
                            text: "Detect automatically"
                            glyph: Glyph.refresh
                            enabled: !app.checkingTools && !app.busy
                            onClicked: app.resetTools()
                        }
                    }
                }
            }

            Surface {
                Layout.fillWidth: true
                implicitHeight: 84
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 22
                    spacing: 10
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3
                        AppText { Layout.fillWidth: true; text: "Appearance"; strong: true }
                        AppText { Layout.fillWidth: true; text: "Color theme of the window."; color: Theme.textMuted; font.pixelSize: 13 }
                    }
                    AppButton { objectName: "darkTheme"; text: "Dark"; kind: app.dark ? "primary" : "secondary"; onClicked: app.dark = true }
                    AppButton { objectName: "lightTheme"; text: "Light"; kind: app.dark ? "secondary" : "primary"; onClicked: app.dark = false }
                }
            }
        }
    }
}
