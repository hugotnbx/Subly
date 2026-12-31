pragma Singleton
import QtQuick

// Every color, size and duration used by the interface.
QtObject {
    property bool dark: true

    readonly property color background: dark ? "#0B1020" : "#F5F7FC"
    readonly property color sidebar: dark ? "#0E1528" : "#EBF0F9"
    readonly property color panel: dark ? "#111A2E" : "#FFFFFF"
    readonly property color surface: dark ? "#17233A" : "#FFFFFF"
    readonly property color surfaceHover: dark ? "#1C2B48" : "#F3F7FF"
    readonly property color control: dark ? "#1E2D4A" : "#E9EFF9"
    readonly property color controlHover: dark ? "#273A5E" : "#DDE7F7"
    readonly property color border: dark ? "#22324F" : "#D9E1EE"
    readonly property color borderStrong: dark ? "#3A5078" : "#B4C2D8"

    readonly property color blue: "#246BFD"
    readonly property color blueHover: dark ? "#3D7DFF" : "#1A5DEB"
    readonly property color bluePressed: "#1C57D3"
    readonly property color blueSoft: dark ? "#1A2F5C" : "#DFE9FF"
    readonly property color cyan: "#22D3EE"
    readonly property color accentText: dark ? "#22D3EE" : "#0B63C9"

    readonly property color text: dark ? "#F5F7FF" : "#101B30"
    readonly property color textMuted: dark ? "#9AA9C0" : "#52627A"
    readonly property color textFaint: dark ? "#7E8EA8" : "#66758C"

    readonly property color success: dark ? "#34D399" : "#0B7A53"
    readonly property color warning: dark ? "#FBBF24" : "#8F5B00"
    readonly property color danger: dark ? "#FB7185" : "#C22744"
    readonly property color scrim: dark ? "#B3060A14" : "#66101B30"

    // Windows 11 fonts first, then what other systems have.
    readonly property var installedFonts: Qt.fontFamilies()
    readonly property string textFont: firstInstalled("Segoe UI Variable Text", "Segoe UI", "Inter", "Noto Sans")
    readonly property string displayFont: firstInstalled("Segoe UI Variable Display", "Segoe UI", "Inter", "Noto Sans")
    readonly property string monoFont: firstInstalled("Cascadia Mono", "Consolas", "Noto Sans Mono", "DejaVu Sans Mono")
    property bool bundledIcons: !installedFonts.includes("Segoe Fluent Icons")
    readonly property string iconFont: bundledIcons ? iconLoader.name : "Segoe Fluent Icons"
    readonly property FontLoader iconLoader: FontLoader { source: app.iconFont }

    function firstInstalled(...names) {
        return names.find(name => installedFonts.includes(name)) ?? Qt.application.font.family
    }

    readonly property int radius: 12
    readonly property int radiusSmall: 8
    readonly property int margin: 32
    readonly property int fast: 120
    readonly property int normal: 220

    function statusColor(status) {
        switch (status) {
        case "done": return success
        case "warning": return warning
        case "failed": return danger
        case "running": return accentText
        default: return textMuted
        }
    }
}
