import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import QtQuick.Shapes
import Subly

Item {
    id: page
    signal pageRequested(int index)

    // A soft light behind the logo, fading into the background.
    Shape {
        width: 900
        height: 620
        x: -260
        y: -300
        opacity: Theme.dark ? 0.55 : 0.35
        ShapePath {
            strokeWidth: 0
            strokeColor: "transparent"
            fillGradient: RadialGradient {
                centerX: 450; centerY: 310; centerRadius: 310
                focalX: 450; focalY: 310
                GradientStop { position: 0; color: Theme.dark ? "#1D4FA8" : "#BFD6FF" }
                GradientStop { position: 1; color: "transparent" }
            }
            PathRectangle { width: 900; height: 620 }
        }
    }

    Flickable {
        id: scroll
        anchors.fill: parent
        contentHeight: Math.max(height, content.implicitHeight + 2 * Theme.margin)
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ThinScrollBar {}

        ColumnLayout {
            id: content
            width: Math.min(parent.width - 2 * Theme.margin, 980)
            anchors.centerIn: parent
            spacing: 34

            RowLayout {
                spacing: 26
                Image {
                    source: app.logo
                    Layout.preferredWidth: 104
                    Layout.preferredHeight: 104
                    sourceSize: Qt.size(312, 312)
                    fillMode: Image.PreserveAspectFit
                    mipmap: true
                    Accessible.role: Accessible.Graphic
                    Accessible.name: "Subly logo"
                }
                ColumnLayout {
                    spacing: 6
                    AppText {
                        text: "Welcome to Subly"
                        font.family: Theme.displayFont
                        font.pixelSize: 36
                        font.weight: Font.Bold
                    }
                    AppText {
                        Layout.fillWidth: true
                        text: "Put the right subtitles in your movies and shows, on time and under clean names."
                        font.pixelSize: 15
                        color: Theme.textMuted
                        wrapMode: Text.Wrap
                    }
                }
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 16
                rowSpacing: 16
                uniformCellWidths: true
                Repeater {
                    model: [
                        { title: "Movies subtitles", glyph: Glyph.movie,
                          text: "Import Movies and add their matching English or French SRT files." },
                        { title: "TV Show subtitles", glyph: Glyph.tv,
                          text: "Import TV Show episodes and add their matching English or French SRT files." },
                        { title: "Fix subtitles time", glyph: Glyph.clock,
                          text: "Advance or delay embedded subtitles." },
                        { title: "Rename episodes", glyph: Glyph.rename,
                          text: "Preview and apply consistent episode file names." },
                        { title: "Clean file names", glyph: Glyph.clean,
                          text: "Guess clean names for movies, episodes, audio and SRT files." }
                    ]
                    FeatureCard {
                        required property var modelData
                        required property int index
                        objectName: "card" + (index + 1)
                        Layout.fillWidth: true
                        Layout.columnSpan: wide ? 2 : 1
                        wide: index === 4
                        title: modelData.title
                        description: modelData.text
                        glyph: modelData.glyph
                        onClicked: page.pageRequested(index + 1)
                    }
                }
            }

            Surface {
                objectName: "ffmpegMissing"
                Layout.fillWidth: true
                visible: !app.checkingTools && !app.ffmpeg.available
                implicitHeight: 72
                border.color: Theme.warning
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 14
                    Icon { glyph: Glyph.warning; size: 20; color: Theme.warning }
                    AppText {
                        Layout.fillWidth: true
                        text: "FFmpeg was not found. Only Rename episodes and Clean file names work without it."
                        wrapMode: Text.Wrap
                    }
                    AppButton { text: "Set up FFmpeg"; onClicked: page.pageRequested(7) }
                }
            }
        }
    }
}
