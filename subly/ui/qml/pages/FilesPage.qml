import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Subly

// Skeleton of the pages that work on a list of files.
Item {
    id: page
    property var controller
    property string title
    property string description
    property string dropHint
    property string videosLabel
    property string videosFilter
    property string sectionRole: ""
    property Component delegate
    property Component sectionHeader: null
    property alias form: formSlot.data
    property alias bar: bar
    property alias empty: empty
    signal confirm(var options)

    FilePickers { id: pickers; objectName: "pickers"; onPicked: urls => page.controller.addUrls(urls) }

    component AddButtons: Row {
        id: buttons
        property bool primary: false
        spacing: 10
        AppButton {
            objectName: "chooseFolder"
            enabled: !page.controller.running
            kind: buttons.primary ? "primary" : "secondary"
            text: buttons.primary ? "Choose a folder" : "Folder"
            glyph: Glyph.folder
            onClicked: pickers.chooseFolder()
        }
        AppButton {
            objectName: "addVideos"
            enabled: !page.controller.running
            text: "Add " + page.videosLabel
            glyph: Glyph.add
            onClicked: pickers.chooseFiles("Add " + page.videosLabel, page.videosFilter, false)
        }
        AppButton {
            objectName: "addSubtitles"
            enabled: !page.controller.running
            text: "Add subtitles"
            glyph: Glyph.add
            onClicked: pickers.chooseFiles("Add subtitles", "SRT subtitles (*.srt)", false)
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Theme.margin
        anchors.topMargin: 28
        anchors.bottomMargin: 24
        spacing: 18

        PageHeader {
            Layout.fillWidth: true
            title: page.title
            description: page.description
            AddButtons { visible: page.controller.hasFiles }
        }
        ColumnLayout {
            id: formSlot
            Layout.fillWidth: true
            visible: page.controller.hasFiles && children.length > 0
        }
        EmptyState {
            id: empty
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !page.controller.hasFiles
            AddButtons { primary: true }
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.bottomMargin: -8
            visible: page.controller.hasFiles
            spacing: 8
            Icon { glyph: Glyph.folder; size: 14; color: Theme.textFaint }
            AppText {
                Layout.fillWidth: true
                text: page.controller.location
                color: Theme.textFaint
                font.pixelSize: 13
                elide: Text.ElideMiddle
            }
            IconButton {
                objectName: "refreshButton"
                text: "Refresh"
                glyph: Glyph.refresh
                enabled: !page.controller.running
                onClicked: page.controller.refresh()
            }
            IconButton {
                objectName: "clearButton"
                text: "Clear the list"
                glyph: Glyph.clear
                enabled: !page.controller.running
                onClicked: page.controller.clear()
            }
        }
        ListView {
            id: list
            objectName: "fileList"
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: page.controller.hasFiles
            clip: true
            spacing: 8
            model: page.controller.rows
            delegate: page.delegate
            boundsBehavior: Flickable.StopAtBounds
            section.property: page.sectionRole
            section.delegate: page.sectionHeader
            ScrollBar.vertical: ThinScrollBar {}
            footer: IgnoredFiles {
                width: list.width - 12
                model: page.controller.ignored
                removable: !page.controller.running
                onRemoveRequested: path => page.controller.remove(path)
            }
        }
        ActionBar {
            id: bar
            Layout.fillWidth: true
            visible: page.controller.hasFiles
            controller: page.controller
        }
    }

    DropHere {
        hint: page.dropHint
        active: !page.controller.running
        onUrlsDropped: urls => page.controller.addUrls(urls)
    }
}
