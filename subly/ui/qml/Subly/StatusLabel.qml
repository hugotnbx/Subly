import QtQuick

Row {
    id: root
    property string status: "pending"
    property real progress: 0
    property string readyText: "Ready"

    spacing: 7
    Icon {
        id: icon
        height: label.height
        size: 14
        color: Theme.statusColor(root.status)
        glyph: ({ done: Glyph.success, warning: Glyph.warning, failed: Glyph.error,
                  cancelled: Glyph.close, running: Glyph.refresh })[root.status] ?? ""
        visible: glyph !== ""
        RotationAnimation on rotation {
            running: root.status === "running"
            from: 0; to: 360
            duration: 1400
            loops: Animation.Infinite
            onStopped: icon.rotation = 0
        }
    }
    AppText {
        id: label
        strong: true
        font.pixelSize: 13
        color: Theme.statusColor(root.status)
        text: ({ done: "Done", warning: "Done, check", failed: "Failed", cancelled: "Cancelled",
                 running: root.progress > 0 ? Math.floor(root.progress * 100) + "%" : "Working"
               })[root.status] ?? root.readyText
    }
}
