import QtQuick
import QtQuick.Templates as T

T.ScrollBar {
    id: bar
    implicitWidth: 10
    implicitHeight: 10
    padding: 2
    minimumSize: 0.08
    visible: size < 1

    contentItem: Rectangle {
        radius: 3
        color: Theme.borderStrong
        opacity: bar.pressed ? 1 : bar.hovered ? 0.9 : 0.55
        Behavior on opacity { NumberAnimation { duration: Theme.fast } }
    }
}
