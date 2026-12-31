import QtQuick
import QtQuick.Layouts
import Subly

FilesPage {
    id: page
    controller: clean
    title: "Clean file names"
    description: "Guess clean names for movies, episodes, audio and SRT files."
    dropHint: "Drop videos, audio, SRT files or a folder"
    videosLabel: "videos or audio"
    videosFilter: "Videos and audio (" + app.videoPatterns + " " + app.audioPatterns + ")"

    empty.glyph: Glyph.clean
    empty.title: "Drop files with messy names here"
    empty.detail: "Subly keeps the title, year, episode and language. You can correct every name first."
    empty.examples: [
        { glyph: Glyph.captions, name: "Adults.2025.S01E01.1080p.WEB.h264-GRACE-en.srt", note: "becomes  Adults (2025) - S01E01 en.srt" },
        { glyph: Glyph.video, name: "Heat.1995.1080p.BluRay.x264-GRP.mkv", note: "becomes  Heat (1995).mkv" }
    ]

    delegate: Surface {
        id: row
        required property var model
        readonly property bool failed: model.status === "failed"
        width: ListView.view.width - 12
        implicitHeight: 58
        color: hover.hovered ? Theme.surfaceHover : Theme.surface
        border.color: failed ? Theme.danger : Theme.border
        HoverHandler { id: hover }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16
            anchors.rightMargin: 10
            spacing: 14
            Icon {
                glyph: row.model.kind === "video" ? Glyph.video
                     : row.model.kind === "audio" ? Glyph.audio : Glyph.captions
                size: 16
                color: Theme.accentText
            }
            AppText {
                id: before
                Layout.fillWidth: true
                Layout.preferredWidth: 100
                text: row.model.name
                color: Theme.textMuted
                elide: Text.ElideMiddle
                HoverHandler { id: beforeHover }
                Tip { visible: beforeHover.hovered && before.truncated; text: before.text }
            }
            Icon { glyph: Glyph.arrow; size: 12; color: Theme.textFaint }
            TextInputBox {
                id: after
                objectName: "cleanName"
                Layout.fillWidth: true
                Layout.preferredWidth: 100
                visible: !row.failed
                implicitHeight: 38
                font.pixelSize: 14
                readOnly: clean.phase !== "ready"
                text: row.model.target
                Accessible.name: "New name of " + row.model.name
                onEditingFinished: {
                    const typed = text
                    if (readOnly || typed === row.model.target)
                        return
                    text = Qt.binding(() => row.model.target)
                    clean.correct(row.model.path, typed)
                }
                Keys.onEscapePressed: {
                    text = Qt.binding(() => row.model.target)
                    focus = false
                }
            }
            AppText {
                Layout.fillWidth: row.failed
                Layout.preferredWidth: row.failed ? 100 : 40
                text: row.failed ? row.model.message : row.model.extension
                color: row.failed ? Theme.danger : Theme.textFaint
                elide: Text.ElideRight
            }
            AppText {
                visible: row.model.note !== "" && row.model.status === "pending"
                text: row.model.note
                font.pixelSize: 12
                color: row.model.note.startsWith("Already") ? Theme.textFaint : Theme.warning
            }
            StatusLabel {
                visible: row.model.status !== "pending"
                status: row.model.status
            }
            IconButton {
                objectName: "removeRow"
                text: "Remove from list"
                glyph: Glyph.close
                size: 12
                enabled: !clean.running
                opacity: enabled && (hover.hovered || visualFocus) ? 1 : 0
                onClicked: clean.remove(row.model.path)
            }
        }
    }

    bar.readyText: clean.changeCount === 0 ? "No name to change"
                 : clean.changeCount === 1 ? "1 name to change" : clean.changeCount + " names to change"
    bar.readyDetail: "These are guesses: check them, and click a name to correct it."
    bar.actionText: "Clean names"
    bar.actionGlyph: Glyph.clean
    bar.runningText: "Renaming"
    bar.onActionRequested: page.confirm({
        title: clean.changeCount === 1 ? "Rename 1 file?" : "Rename " + clean.changeCount + " files?",
        text: "The files get the names shown in the list. Subly cannot undo this. A file is never overwritten: if a name is already taken, the file keeps its current name.",
        accept: "Clean names",
        action: () => clean.start()
    })
}
