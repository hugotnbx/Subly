import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Subly
import "pages"

ApplicationWindow {
    id: window
    property int page: 0
    property bool closing: false

    title: "Subly"
    width: 1220
    height: 800
    minimumWidth: 980
    minimumHeight: 660
    visible: false
    color: Theme.background

    Binding { target: Theme; property: "dark"; value: app.dark }

    function openPage(index) { page = index }
    function confirm(options) { dialog.ask(options) }

    onClosing: close => {
        if (app.busy && !closing) {
            close.accepted = false
            dialog.ask({
                title: "Stop and close Subly?",
                text: "The file being processed will be cancelled. Its source files are kept.",
                accept: "Stop and close", reject: "Keep working", danger: true,
                action: () => { window.closing = true; window.close() }
            })
        }
    }

    Shortcut {
        sequence: "F11"
        onActivated: window.visibility = window.visibility === Window.FullScreen ? Window.Maximized
                                                                                 : Window.FullScreen
    }

    Connections {
        target: app
        function onNotified(kind, title, text) { toasts.show(kind, title, text) }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Sidebar {
            Layout.fillHeight: true
            z: 1
            page: window.page
            onPageRequested: index => window.openPage(index)
        }

        StackLayout {
            id: stack
            objectName: "stack"
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: window.page
            onCurrentIndexChanged: appear.restart()

            Dashboard { objectName: "page0"; onPageRequested: index => window.openPage(index) }
            MoviesPage { objectName: "page1"; onConfirm: options => window.confirm(options) }
            TvShowsPage { objectName: "page2"; onConfirm: options => window.confirm(options) }
            SyncPage { objectName: "page3"; onConfirm: options => window.confirm(options) }
            RenamePage { objectName: "page4"; onConfirm: options => window.confirm(options) }
            CleanPage { objectName: "page5"; onConfirm: options => window.confirm(options) }
            ActivityPage { objectName: "page6" }
            SettingsPage { objectName: "page7" }

            transform: Translate { id: slide }
            ParallelAnimation {
                id: appear
                NumberAnimation { target: stack; property: "opacity"; from: 0; to: 1; duration: Theme.normal }
                NumberAnimation {
                    target: slide; property: "y"; from: 14; to: 0
                    duration: Theme.normal; easing.type: Easing.OutCubic
                }
            }
        }
    }

    Toasts {
        id: toasts
        anchors { right: parent.right; top: parent.top; bottom: parent.bottom; margins: 22; bottomMargin: 124 }
        z: 50
    }
    ConfirmDialog { id: dialog; objectName: "confirmDialog" }
}
