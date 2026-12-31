import QtQuick
import QtQuick.Layouts

// Bottom bar of a page: what will happen, progress, and the main button.
Surface {
    id: bar
    property var controller
    property string readyText
    property string readyDetail
    property string actionText
    property string actionGlyph: Glyph.check
    property string runningText: "Working…"
    signal actionRequested()

    implicitHeight: 76
    color: Theme.panel

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 20
        anchors.rightMargin: 18
        spacing: 18

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 5
            AppText {
                objectName: "summary"
                Layout.fillWidth: true
                strong: true
                elide: Text.ElideRight
                text: {
                    const c = bar.controller
                    if (c.phase === "running")
                        return c.cancelling ? "Stopping…"
                             : bar.runningText + "  " + Math.min(c.finishedCount + 1, c.jobCount) + " of " + c.jobCount
                    if (c.phase === "finished")
                        return c.doneCount + " of " + c.jobCount + " completed"
                    return bar.readyText
                }
            }
            ProgressLine {
                Layout.fillWidth: true
                visible: bar.controller.phase === "running"
                value: bar.controller.progress
            }
            AppText {
                Layout.fillWidth: true
                visible: text !== "" && bar.controller.phase !== "running"
                font.pixelSize: 13
                color: bar.controller.failedCount > 0 ? Theme.danger : Theme.textMuted
                elide: Text.ElideRight
                text: {
                    const c = bar.controller
                    if (c.phase !== "finished")
                        return bar.readyDetail
                    const parts = []
                    if (c.failedCount) parts.push(c.failedCount + " failed, files kept")
                    if (c.cancelledCount) parts.push(c.cancelledCount + " cancelled")
                    return parts.join("  ·  ")
                }
            }
        }
        AppButton {
            objectName: "cancelButton"
            visible: bar.controller.running
            enabled: !bar.controller.cancelling
            text: "Cancel"
            glyph: Glyph.close
            onClicked: bar.controller.cancel()
        }
        AppButton {
            objectName: "retryButton"
            visible: bar.controller.phase === "finished" && bar.controller.doneCount < bar.controller.jobCount
            text: "Try again"
            glyph: Glyph.refresh
            onClicked: bar.controller.refresh()
        }
        AppButton {
            objectName: "newButton"
            visible: bar.controller.phase === "finished"
            kind: "primary"
            text: "Start over"
            onClicked: bar.controller.clear()
        }
        AppButton {
            objectName: "startButton"
            visible: bar.controller.phase === "ready"
            enabled: bar.controller.canStart
            kind: "primary"
            text: bar.actionText
            glyph: bar.actionGlyph
            onClicked: bar.actionRequested()
        }
    }
}
