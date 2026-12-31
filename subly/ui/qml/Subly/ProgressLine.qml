import QtQuick

Rectangle {
    id: line
    property real value: 0
    // Animated instead of the width, which also changes with the layout.
    property real shown: value
    Behavior on shown { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }

    implicitHeight: 6
    radius: height / 2
    color: Theme.control
    Accessible.role: Accessible.ProgressBar
    Accessible.name: Math.round(value * 100) + "%"

    Rectangle {
        width: Math.max(line.shown > 0 ? parent.height : 0, parent.width * line.shown)
        height: parent.height
        radius: parent.radius
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Theme.blue }
            GradientStop { position: 1; color: Theme.cyan }
        }
    }
}
