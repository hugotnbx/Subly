import QtQuick
import QtQuick.Layouts
import Subly

FilesPage {
    id: page
    controller: rename
    title: "Rename episodes"
    description: "Preview and apply consistent episode file names."
    dropHint: "Drop videos, SRT files or a folder"
    videosLabel: "videos"
    videosFilter: "MP4 and MKV videos (*.mp4 *.mkv)"

    empty.glyph: Glyph.rename
    empty.title: "Drop videos and subtitles here"
    empty.detail: "MP4, MKV and SRT files are renamed together from the episode number in their name."
    empty.examples: [
        { glyph: Glyph.video, name: "show.1x01.mkv", note: "becomes  Series - S01E01.mp4" },
        { glyph: Glyph.captions, name: "show S1 E1 french.srt", note: "becomes  Series - S01E01 fr.srt" },
        { glyph: Glyph.captions, name: "show S1E2.srt", note: "no language: English, or French with (1)" }
    ]

    form: Surface {
        Layout.fillWidth: true
        implicitHeight: fields.implicitHeight + 32
        ColumnLayout {
            id: fields
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 18 }
            spacing: 8
            AppText { text: "Series name and year"; strong: true }
            TextInputBox {
                objectName: "seriesField"
                Layout.fillWidth: true
                enabled: !rename.running
                placeholderText: "The Bear (2022)"
                text: rename.series
                invalid: rename.seriesProblem !== ""
                onTextEdited: rename.series = text
                Accessible.name: "Series name and year"
            }
            AppText {
                visible: rename.seriesProblem !== ""
                text: rename.seriesProblem
                color: Theme.danger
                font.pixelSize: 13
            }
        }
    }

    delegate: Surface {
        id: row
        required property var model
        readonly property bool failed: model.status === "failed"
        width: ListView.view.width - 12
        implicitHeight: 54
        color: hover.hovered ? Theme.surfaceHover : Theme.surface
        border.color: failed ? Theme.danger : Theme.border
        HoverHandler { id: hover }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 16
            anchors.rightMargin: 10
            spacing: 14
            Icon {
                glyph: row.model.kind === "video" ? Glyph.video : Glyph.captions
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
            AppText {
                id: after
                objectName: "newName"
                Layout.fillWidth: true
                Layout.preferredWidth: 100
                text: row.failed ? row.model.message : row.model.target
                strong: rename.seriesReady && !row.failed
                color: row.failed ? Theme.danger : rename.seriesReady ? Theme.text : Theme.textFaint
                elide: Text.ElideMiddle
                HoverHandler { id: afterHover }
                Tip { visible: afterHover.hovered && after.truncated; text: after.text }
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
                enabled: !rename.running
                opacity: enabled && (hover.hovered || visualFocus) ? 1 : 0
                onClicked: rename.remove(row.model.path)
            }
        }
    }

    bar.readyText: {
        const parts = []
        if (rename.videoCount) parts.push(rename.videoCount + (rename.videoCount === 1 ? " video" : " videos"))
        if (rename.subtitleCount) parts.push(rename.subtitleCount + (rename.subtitleCount === 1 ? " subtitle" : " subtitles"))
        return parts.length ? parts.join(" and ") + " to rename" : "Nothing to rename"
    }
    bar.readyDetail: rename.jobCount === 0 ? "The reasons are listed above."
                   : !rename.seriesReady ? "Enter the series name to see the new names."
                   : "MKV files get an .mp4 name without being converted."
    bar.actionText: "Rename files"
    bar.actionGlyph: Glyph.rename
    bar.runningText: "Renaming"
    bar.onActionRequested: page.confirm({
        title: rename.jobCount === 1 ? "Rename 1 file?" : "Rename " + rename.jobCount + " files?",
        text: "The files get the names shown in the preview. Subly cannot undo this. A file is never overwritten: if a name is already taken, the file keeps its current name.",
        accept: "Rename files",
        action: () => rename.start()
    })
}
