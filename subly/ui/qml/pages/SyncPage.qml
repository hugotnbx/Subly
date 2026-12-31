import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Subly

Item {
    id: page
    signal confirm(var options)
    readonly property bool hasVideo: sync.videoName !== ""
    readonly property bool finished: sync.phase === "finished"
    readonly property bool succeeded: sync.resultStatus === "done"

    FilePickers { id: pickers; objectName: "pickers"; onPicked: urls => sync.addUrls(urls) }
    function pickVideo() { pickers.chooseFiles("Choose a video", "MP4 videos (*.mp4)", true) }

    function apply() {
        page.confirm({
            title: "Shift the subtitles?",
            text: "The original video is replaced by the corrected one after success. If it fails, the original is kept.",
            accept: "Shift subtitles",
            action: () => sync.start()
        })
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.margin
        anchors.topMargin: 28
        anchors.bottomMargin: 24
        spacing: 18

        PageHeader {
            Layout.fillWidth: true
            title: "Fix subtitles time"
            description: "Advance or delay embedded subtitles."
            AppButton {
                visible: page.hasVideo
                enabled: !sync.running
                text: "Change video"
                glyph: Glyph.video
                onClicked: page.pickVideo()
            }
        }

        EmptyState {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !page.hasVideo
            glyph: Glyph.clock
            title: "Drop a video here"
            detail: "Choose an MP4 whose embedded subtitles are too early or too late. A folder works too if it contains a single MP4."
            AppButton { objectName: "chooseVideo"; kind: "primary"; text: "Choose a video"; glyph: Glyph.video; onClicked: page.pickVideo() }
            AppButton { objectName: "chooseFolder"; text: "Choose a folder"; glyph: Glyph.folder; onClicked: pickers.chooseFolder() }
        }

        Flickable {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: page.hasVideo
            contentHeight: body.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ThinScrollBar {}

            ColumnLayout {
                id: body
                width: parent.width
                spacing: 16

                Surface {
                    Layout.fillWidth: true
                    implicitHeight: 84
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 16
                        Rectangle {
                            implicitWidth: 48; implicitHeight: 48; radius: 12
                            color: Theme.blueSoft
                            Icon { anchors.centerIn: parent; glyph: Glyph.video; size: 21; color: Theme.accentText }
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 3
                            AppText {
                                objectName: "videoName"
                                Layout.fillWidth: true
                                text: sync.videoName
                                strong: true
                                font.pixelSize: 15
                                elide: Text.ElideMiddle
                            }
                            AppText {
                                Layout.fillWidth: true
                                color: Theme.textMuted
                                font.pixelSize: 13
                                elide: Text.ElideMiddle
                                text: sync.info.known ? [sync.info.duration, sync.info.video].filter(Boolean).join("  ·  ")
                                                      : sync.videoFolder
                            }
                        }
                        Row {
                            spacing: 8
                            Repeater {
                                model: sync.info.subtitles
                                Rectangle {
                                    required property string modelData
                                    width: track.implicitWidth + 22
                                    height: 28
                                    radius: 14
                                    color: Theme.blueSoft
                                    AppText { id: track; anchors.centerIn: parent; text: modelData; font.pixelSize: 12; strong: true }
                                }
                            }
                            AppText {
                                objectName: "noSubtitles"
                                visible: sync.info.known && sync.info.subtitles.length === 0
                                text: "No embedded subtitles"
                                color: Theme.warning
                                strong: true
                                font.pixelSize: 13
                            }
                        }
                    }
                }

                Surface {
                    Layout.fillWidth: true
                    implicitHeight: editor.implicitHeight + 48
                    ColumnLayout {
                        id: editor
                        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 24 }
                        spacing: 18

                        RowLayout {
                            Layout.alignment: Qt.AlignHCenter
                            spacing: 8
                            Repeater {
                                model: [-1, -0.5, -0.1]
                                AppButton {
                                    required property real modelData
                                    objectName: "nudge" + modelData
                                    enabled: !sync.running
                                    text: "−" + Math.abs(modelData)
                                    onClicked: sync.nudge(modelData)
                                }
                            }
                            TextInputBox {
                                id: field
                                objectName: "offsetField"
                                Layout.preferredWidth: 190
                                Layout.leftMargin: 10
                                Layout.rightMargin: 10
                                implicitHeight: 64
                                rightPadding: 40
                                leftPadding: 40
                                horizontalAlignment: TextInput.AlignHCenter
                                enabled: !sync.running
                                font.family: Theme.displayFont
                                font.pixelSize: 30
                                font.weight: Font.DemiBold
                                placeholderText: "0"
                                text: sync.offset
                                invalid: text !== "" && text !== "-" && text !== "+" && !sync.offsetValid
                                maximumLength: 12
                                Accessible.name: "Offset in seconds"
                                onTextEdited: {
                                    // The comma of a French keyboard is the decimal point here.
                                    const at = cursorPosition
                                    const typed = text.replace(",", ".")
                                    sync.offset = typed
                                    if (text !== typed) text = typed
                                    cursorPosition = at
                                }
                                Keys.onUpPressed: sync.nudge(0.1)
                                Keys.onDownPressed: sync.nudge(-0.1)
                                onAccepted: if (sync.canStart) page.apply()
                                AppText {
                                    anchors.right: parent.right
                                    anchors.rightMargin: 16
                                    height: parent.height
                                    text: "s"
                                    color: Theme.textFaint
                                    font.pixelSize: 18
                                }
                            }
                            Repeater {
                                model: [0.1, 0.5, 1]
                                AppButton {
                                    required property real modelData
                                    objectName: "nudge+" + modelData
                                    enabled: !sync.running
                                    text: "+" + modelData
                                    onClicked: sync.nudge(modelData)
                                }
                            }
                        }
                        AppText {
                            objectName: "offsetMeaning"
                            Layout.alignment: Qt.AlignHCenter
                            font.pixelSize: 15
                            color: field.invalid ? Theme.danger : Theme.textMuted
                            text: {
                                if (field.invalid) return "Enter a number of seconds, for example -1.5 or 2."
                                if (!sync.offsetValid) return "Negative shows the subtitles earlier, positive shows them later."
                                const s = sync.offsetSeconds
                                if (s === 0) return "The subtitles stay where they are."
                                return "Subtitles will appear " + parseFloat(Math.abs(s).toFixed(3)) + " s " + (s < 0 ? "earlier." : "later.")
                            }
                        }
                        SubtitleTimeline {
                            Layout.fillWidth: true
                            Layout.topMargin: 6
                            offset: sync.offsetSeconds
                        }
                    }
                }
            }
        }

        Surface {
            Layout.fillWidth: true
            visible: page.hasVideo
            implicitHeight: 76
            color: Theme.panel
            border.color: page.finished ? Theme.statusColor(sync.resultStatus) : Theme.border
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 18
                spacing: 16
                StatusLabel { visible: page.finished; status: sync.resultStatus }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    AppText {
                        objectName: "syncSummary"
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        strong: true
                        text: sync.cancelling ? "Stopping…"
                            : sync.running ? "Shifting subtitles…  " + Math.floor(sync.progress * 100) + "%"
                            : page.finished ? sync.resultMessage
                            : sync.canStart ? "Ready to shift the subtitles" : "Choose how far to shift the subtitles"
                    }
                    ProgressLine { Layout.fillWidth: true; visible: sync.running; value: sync.progress }
                    AppText {
                        Layout.fillWidth: true
                        visible: !sync.running && !page.finished
                        text: "Video and audio are copied without quality loss."
                        color: Theme.textMuted
                        font.pixelSize: 13
                        elide: Text.ElideRight
                    }
                }
                AppButton {
                    objectName: "cancelButton"
                    visible: sync.running
                    enabled: !sync.cancelling
                    text: "Cancel"
                    glyph: Glyph.close
                    onClicked: sync.cancel()
                }
                AppButton {
                    objectName: "againButton"
                    visible: page.finished
                    text: page.succeeded ? "Shift again" : "Try again"
                    glyph: Glyph.refresh
                    onClicked: sync.again()
                }
                AppButton {
                    objectName: "newButton"
                    visible: page.finished
                    kind: "primary"
                    text: "Start over"
                    onClicked: { sync.clear(); sync.again() }
                }
                AppButton {
                    objectName: "startButton"
                    visible: sync.phase === "ready"
                    enabled: sync.canStart
                    kind: "primary"
                    text: "Shift subtitles"
                    glyph: Glyph.clock
                    onClicked: page.apply()
                }
            }
        }
    }

    DropHere {
        hint: "Drop an MP4 video"
        active: !sync.running
        onUrlsDropped: urls => sync.addUrls(urls)
    }
}
