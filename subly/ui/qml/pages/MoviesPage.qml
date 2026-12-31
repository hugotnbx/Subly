import QtQuick
import Subly

FilesPage {
    id: page
    controller: movies
    title: "Movies subtitles"
    description: "Import Movies and add their matching English or French SRT files."
    dropHint: "Drop movies, SRT files or a folder"
    videosLabel: "movies"
    videosFilter: "Videos (" + app.videoPatterns + ")"

    empty.glyph: Glyph.movie
    empty.title: "Drop your movies here"
    empty.detail: "Subtitles with the same name as the movie are matched automatically. The result is always an MP4."
    empty.examples: [
        { glyph: Glyph.video, name: "Movie (2020).mp4", note: "the movie" },
        { glyph: Glyph.captions, name: "Movie (2020) en.srt", note: "English subtitles" },
        { glyph: Glyph.captions, name: "Movie (2020) fr.srt", note: "French subtitles" }
    ]

    delegate: RowCard {
        required property var model
        width: ListView.view.width - 12
        name: model.name
        target: model.target
        note: model.note
        status: model.status
        message: model.message
        progress: model.progress
        removable: !movies.running
        onRemoveRequested: movies.remove(model.path)
        leading: Rectangle {
            width: 40; height: 40; radius: 10
            color: Theme.blueSoft
            Icon { anchors.centerIn: parent; glyph: Glyph.movie; size: 18; color: Theme.accentText }
        }
        details: [
            LanguageChip { code: "English"; file: model.english },
            LanguageChip { code: "French"; file: model.french }
        ]
    }

    bar.readyText: movies.jobCount === 0 ? "No movie has matching subtitles yet"
                 : movies.jobCount === 1 ? "1 movie ready" : movies.jobCount + " movies ready"
    bar.readyDetail: movies.jobCount === 0 ? "The reasons are listed above."
                   : "Each movie gets its own folder. Source files are deleted after success."
    bar.actionText: "Add subtitles"
    bar.actionGlyph: Glyph.captions
    bar.runningText: "Adding subtitles"
    bar.onActionRequested: page.confirm({
        title: movies.jobCount === 1 ? "Add subtitles to 1 movie?" : "Add subtitles to " + movies.jobCount + " movies?",
        text: "Each result is an MP4 saved in a folder named after the movie. When a movie succeeds, its original video and SRT files are permanently deleted. If it fails, they are kept.",
        accept: "Add subtitles",
        action: () => movies.start()
    })
}
