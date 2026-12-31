import QtQuick

// Accepts files and folders dropped anywhere on a page.
DropArea {
    id: area
    property string hint: "Drop to add"
    property bool active: true
    signal urlsDropped(list<url> urls)

    anchors.fill: parent
    keys: ["text/uri-list"]
    enabled: active
    onDropped: drop => {
        if (drop.hasUrls) {
            drop.accept(Qt.CopyAction)
            area.urlsDropped(drop.urls)
        }
    }

    Rectangle {
        anchors.fill: parent
        anchors.margins: 14
        radius: 18
        z: 100
        color: Theme.dark ? "#E60F1C38" : "#F2E4EDFF"
        border.width: 2
        border.color: Theme.blue
        opacity: area.containsDrag ? 1 : 0
        visible: opacity > 0
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
        Column {
            anchors.centerIn: parent
            spacing: 14
            Icon { anchors.horizontalCenter: parent.horizontalCenter; glyph: Glyph.drop; size: 38; color: Theme.accentText }
            AppText { text: area.hint; strong: true; font.pixelSize: 18 }
        }
    }
}
