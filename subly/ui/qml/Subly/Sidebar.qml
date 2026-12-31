import QtQuick
import QtQuick.Layouts

Rectangle {
    id: sidebar
    property int page: 0
    signal pageRequested(int index)

    implicitWidth: 252
    color: Theme.sidebar

    Rectangle {
        anchors.right: parent.right
        width: 1
        height: parent.height
        color: Theme.border
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 14
        anchors.topMargin: 20
        spacing: 4

        Row {
            Layout.leftMargin: 8
            Layout.bottomMargin: 22
            spacing: 12
            Image {
                source: app.logo
                width: 44
                height: 44
                sourceSize: Qt.size(132, 132)
                fillMode: Image.PreserveAspectFit
                smooth: true
                mipmap: true
            }
            AppText {
                height: 44
                text: "Subly"
                font.family: Theme.displayFont
                font.pixelSize: 25
                font.weight: Font.Bold
            }
        }

        NavItem {
            objectName: "nav0"
            Layout.fillWidth: true
            text: "Home"
            glyph: Glyph.home
            selected: sidebar.page === 0
            onClicked: sidebar.pageRequested(0)
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.margins: 10
            implicitHeight: 1
            color: Theme.border
        }
        Repeater {
            model: [
                { title: "Movies subtitles", glyph: Glyph.movie, page: movies },
                { title: "TV Show subtitles", glyph: Glyph.tv, page: tvshows },
                { title: "Fix subtitles time", glyph: Glyph.clock, page: sync },
                { title: "Rename episodes", glyph: Glyph.rename, page: rename },
                { title: "Clean file names", glyph: Glyph.clean, page: clean }
            ]
            NavItem {
                required property var modelData
                required property int index
                objectName: "nav" + (index + 1)
                Layout.fillWidth: true
                text: modelData.title
                glyph: modelData.glyph
                selected: sidebar.page === index + 1
                busyProgress: modelData.page.running ? modelData.page.progress : -1
                onClicked: sidebar.pageRequested(index + 1)
            }
        }
        Item { Layout.fillHeight: true }
        NavItem {
            objectName: "nav6"
            Layout.fillWidth: true
            text: "Activity log"
            glyph: Glyph.activity
            selected: sidebar.page === 6
            onClicked: sidebar.pageRequested(6)
        }
        NavItem {
            objectName: "nav7"
            Layout.fillWidth: true
            text: "Settings"
            glyph: Glyph.settings
            selected: sidebar.page === 7
            onClicked: sidebar.pageRequested(7)
        }
        RowLayout {
            Layout.margins: 12
            Layout.bottomMargin: 2
            spacing: 8
            Rectangle {
                implicitWidth: 8
                implicitHeight: 8
                radius: 4
                color: app.checkingTools ? Theme.textFaint
                     : app.ffmpeg.available ? Theme.success : Theme.danger
            }
            AppText {
                Layout.fillWidth: true
                font.pixelSize: 12
                color: Theme.textFaint
                elide: Text.ElideRight
                text: app.checkingTools ? "Looking for FFmpeg…"
                    : app.ffmpeg.available ? "FFmpeg ready" : "FFmpeg not found"
            }
            AppText {
                font.pixelSize: 12
                color: Theme.textFaint
                text: "v" + app.version
            }
        }
    }
}
