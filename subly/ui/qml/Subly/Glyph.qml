pragma Singleton
import QtQuick

// Icons of Segoe Fluent Icons, the font that ships with Windows 11, and the
// matching ones of the bundled Fluent System Icons for every other system.
QtObject {
    readonly property string home: Theme.bundledIcons ? "\uF480" : "\uE80F"
    readonly property string movie: Theme.bundledIcons ? "\uE82C" : "\uE8B2"
    readonly property string tv: Theme.bundledIcons ? "\uEDC2" : "\uE7F4"
    readonly property string clock: Theme.bundledIcons ? "\uED88" : "\uE916"
    readonly property string rename: Theme.bundledIcons ? "\uF669" : "\uE8AC"
    readonly property string settings: Theme.bundledIcons ? "\uF6A9" : "\uE713"
    readonly property string activity: Theme.bundledIcons ? "\uE9E0" : "\uE9D9"
    readonly property string folder: Theme.bundledIcons ? "\uF418" : "\uE8B7"
    readonly property string add: Theme.bundledIcons ? "\uF109" : "\uE710"
    readonly property string remove: Theme.bundledIcons ? "\uEBD0" : "\uE738"
    readonly property string close: Theme.bundledIcons ? "\uF369" : "\uE711"
    readonly property string check: Theme.bundledIcons ? "\uF294" : "\uE73E"
    readonly property string success: Theme.bundledIcons ? "\uF298" : "\uE930"
    readonly property string warning: Theme.bundledIcons ? "\uF869" : "\uE7BA"
    readonly property string error: Theme.bundledIcons ? "\uF3F1" : "\uE783"
    readonly property string info: Theme.bundledIcons ? "\uF4A3" : "\uE946"
    readonly property string arrow: Theme.bundledIcons ? "\uF181" : "\uE72A"
    readonly property string chevron: Theme.bundledIcons ? "\uF2A3" : "\uE70D"
    readonly property string video: Theme.bundledIcons ? "\uF84C" : "\uE714"
    readonly property string captions: Theme.bundledIcons ? "\uE379" : "\uE7F0"
    readonly property string copy: Theme.bundledIcons ? "\uF32B" : "\uE8C8"
    readonly property string clear: Theme.bundledIcons ? "\uF34C" : "\uE74D"
    readonly property string refresh: Theme.bundledIcons ? "\uF13D" : "\uE72C"
    readonly property string drop: Theme.bundledIcons ? "\uF150" : "\uE896"
    readonly property string audio: Theme.bundledIcons ? "\uE854" : "\uE8D6"
    readonly property string clean: Theme.bundledIcons ? "\uEE37" : "\uEA99"
}
