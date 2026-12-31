import QtQuick
import QtQuick.Dialogs

// Native system dialogs. The result always goes through the same signal.
Item {
    id: root
    signal picked(list<url> urls)

    function chooseFolder() {
        folderDialog.currentFolder = app.lastFolder
        folderDialog.open()
    }
    function chooseFiles(title, filter, single) {
        fileDialog.title = title
        fileDialog.nameFilters = [filter]
        fileDialog.fileMode = single ? FileDialog.OpenFile : FileDialog.OpenFiles
        fileDialog.currentFolder = app.lastFolder
        fileDialog.open()
    }

    FolderDialog {
        id: folderDialog
        objectName: "folderDialog"
        title: "Choose a folder"
        onAccepted: root.picked([selectedFolder])
    }
    FileDialog {
        id: fileDialog
        objectName: "fileDialog"
        onAccepted: root.picked(selectedFiles)
    }
}
