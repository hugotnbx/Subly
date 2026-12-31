import QtQuick

// Shows what the offset does: speech stays in place, subtitles slide over it.
Item {
    id: root
    property real offset: 0
    property real shift: offset / span
    Behavior on shift { NumberAnimation { duration: 350; easing.type: Easing.OutCubic } }
    // Seconds shown: grows with the offset so that the shift stays visible.
    readonly property real span: Math.max(8, Math.abs(offset) * 3.2)
    readonly property var cues: [[0.30, 0.13], [0.47, 0.09], [0.60, 0.15]]

    implicitHeight: 150
    clip: true
    Accessible.role: Accessible.Graphic
    Accessible.name: "Preview of the subtitle shift"

    Repeater {
        id: wave
        model: Math.floor(root.width / 9)
        Rectangle {
            required property int index
            readonly property real at: index * 9 / root.width
            readonly property bool speech: root.cues.some(c => at >= c[0] && at <= c[0] + c[1])
            x: index * 9
            width: 4
            radius: 2
            height: speech ? 14 + 34 * Math.abs(Math.sin(index * 1.7) * Math.cos(index * 0.6)) : 5
            y: 34 - height / 2
            opacity: speech ? 1 : 0.35
            gradient: Gradient {
                GradientStop { position: 0; color: speech ? Theme.cyan : Theme.borderStrong }
                GradientStop { position: 1; color: speech ? Theme.blue : Theme.borderStrong }
            }
        }
    }
    Rectangle { y: 72; width: parent.width; height: 1; color: Theme.border }
    Repeater {
        model: root.cues
        Item {
            required property var modelData
            y: 88
            height: 40
            x: modelData[0] * root.width
            width: modelData[1] * root.width
            Rectangle {
                anchors.fill: parent
                radius: 7
                color: "transparent"
                border.color: Theme.borderStrong
                opacity: root.offset === 0 ? 0 : 0.7
            }
            Rectangle {
                x: root.shift * root.width
                width: parent.width
                height: parent.height
                radius: 7
                color: Theme.blue
                Column {
                    anchors.centerIn: parent
                    width: parent.width - 20
                    spacing: 5
                    Rectangle { width: parent.width; height: 4; radius: 2; color: "#D8F3FF" }
                    Rectangle { width: parent.width * 0.65; height: 4; radius: 2; color: "#D8F3FF" }
                }
            }
        }
    }
}
