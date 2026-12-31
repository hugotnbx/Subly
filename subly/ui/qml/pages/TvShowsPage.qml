import QtQuick
import Subly

FilesPage {
    id: page
    controller: tvshows
    title: "TV Show subtitles"
    description: "Import TV Show episodes and add their matching English or French SRT files."
    dropHint: "Drop episodes, SRT files or a folder"
    videosLabel: "episodes"
    videosFilter: "Videos (" + app.videoPatterns + ")"
    sectionRole: "season"

    empty.glyph: Glyph.tv
    empty.title: "Drop a season here"
    empty.detail: "Episodes and subtitles are paired by their SxxExx number and language. The result is always an MP4."
    empty.examples: [
        { glyph: Glyph.video, name: "Show.S01E01.1080p.mp4", note: "the episode" },
        { glyph: Glyph.captions, name: "Show S01E01 en.srt", note: "en, eng or english" },
        { glyph: Glyph.captions, name: "Show S01E01 fr.srt", note: "fr, fre or french" }
    ]

    sectionHeader: AppText {
        required property string section
        width: ListView.view.width
        height: 38
        text: section
        strong: true
        color: Theme.textMuted
    }

    delegate: RowCard {
        required property var model
        width: ListView.view.width - 12
        name: model.name
        target: model.target
        note: model.note
        status: model.status
        message: model.message
        progress: model.progress
        removable: !tvshows.running
        onRemoveRequested: tvshows.remove(model.path)
        leading: Rectangle {
            width: Math.max(76, code.implicitWidth + 20); height: 32; radius: 8
            color: Theme.blueSoft
            AppText { id: code; anchors.centerIn: parent; text: model.episode; strong: true; color: Theme.accentText }
        }
        details: [
            LanguageChip { code: "English"; file: model.english },
            LanguageChip { code: "French"; file: model.french }
        ]
    }

    bar.readyText: tvshows.jobCount === 0 ? "No episode has matching subtitles yet"
                 : tvshows.jobCount === 1 ? "1 episode ready" : tvshows.jobCount + " episodes ready"
    bar.readyDetail: tvshows.jobCount === 0 ? "The reasons are listed above."
                   : "Episodes are replaced and renamed. Their SRT files are deleted after success."
    bar.actionText: "Add subtitles"
    bar.actionGlyph: Glyph.captions
    bar.runningText: "Adding subtitles"
    bar.onActionRequested: page.confirm({
        title: tvshows.jobCount === 1 ? "Add subtitles to 1 episode?" : "Add subtitles to " + tvshows.jobCount + " episodes?",
        text: "When an episode succeeds, the new MP4 replaces the original video and its SRT files are permanently deleted. If it fails, everything is kept.",
        accept: "Add subtitles",
        action: () => tvshows.start()
    })
}
