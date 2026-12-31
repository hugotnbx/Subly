import QtQuick
import QtQuick.Controls.Basic

ToolTip {
    id: tip
    delay: 500
    padding: 8
    leftPadding: 11
    rightPadding: 11

    contentItem: AppText {
        text: tip.text
        font.pixelSize: 12
        wrapMode: Text.Wrap
        width: Math.min(implicitWidth, 420)
    }
    background: Rectangle {
        color: Theme.control
        border.color: Theme.borderStrong
        radius: Theme.radiusSmall
    }
}
