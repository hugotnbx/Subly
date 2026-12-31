"""Clean file names: guess the real title behind a release name.

    Adults.2025.S01E01.1080p.WEB.h264-GRACE-en.srt -> Adults (2025) - S01E01 en.srt
    Heat.1995.REMASTERED.1080p.BluRay.x264-GRP.mkv -> Heat (1995).mkv

Only names change, never the content or the extension. A guess can be wrong, so
the interface shows it first and lets the user correct it.
"""
from __future__ import annotations

import datetime
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from .formats import AUDIO_EXTENSIONS, is_subtitle
from .models import Ignored, Listing
from .renaming import RenameJob, find_conflicts

_LANGUAGES = {
    "en": "en eng english", "fr": "fr fre fra french français francais vf vff vfq vostfr truefrench",
    "es": "es spa spanish español", "de": "de ger deu german", "it": "it ita italian",
    "pt": "pt por portuguese ptbr", "nl": "nl dut nld dutch", "pl": "pl pol polish",
    "ru": "ru rus russian", "ar": "ar ara arabic", "ja": "ja jpn japanese", "ko": "ko kor korean",
    "zh": "zh chi zho chinese", "tr": "tr tur turkish", "sv": "sv swe swedish",
    "da": "da dan danish", "no": "no nor norwegian", "fi": "fi fin finnish", "hi": "hin hindi",
}
LANGUAGE_CODES = {word: code for code, words in _LANGUAGES.items() for word in words.split()}

# Hearing-impaired versions and similar notes at the end of subtitle names.
_SUBTITLE_NOTES = {"sdh", "cc", "hi", "sub", "subs", "full"}
_FORCED = "forced"

# Never part of a title: the title stops at the first one.
_RELEASE_TAG = re.compile(
    r"""(?ix) (?<![^\s]) (?:
        \d{3,4}[pi] | 4k | uhd | [xh][ ]?26[45] | hevc | avc | xvid | divx | av1 | vp9
      | web[ -]?(?:dl|rip) | blu[ -]?ray | b[dr]rip | hd(?:tv|rip|cam|ts) | dvd(?:rip|scr|[59r])? | remux
      | hdr(?:10)?\+? | sdr | dolby | \d{1,2}[ -]?bits? | atmos | truehd | dts(?:-?\w+)? | flac
      | (?:aac|ac3|e-?ac-?3|dd[p+]?|ddpa?)(?:[ ]?\d(?:[ ]\d)?)? | opus | mp3 | amzn | dsnp | hmax | atvp | pcok
      | proper | repack | rerip | remastered | unrated | uncut | vostfr | truefrench | multisubs?
    ) (?![^\s-])"""
)
# Tags that are also ordinary words: dropped only right before a release tag.
_WEAK_TAGS = {
    "web", "multi", "nf", "max", "extended", "internal", "limited", "complete", "directors",
    "director's", "cut", "theatrical", "edition", "imax", "dual", "dubbed", "subbed", "audio",
    "hdtv", "cam", "ts", "vf", "vff", "vfq", "french", "english", "german", "spanish", "italian",
    "ita", "eng", "fre", "10", "8",
}
_EPISODE = re.compile(
    r"(?<![a-z0-9])s(\d{1,2})[\s-]*e(\d{1,4})(?:[\s-]*e(\d{1,4}))?(?!\d)", re.IGNORECASE)
_EPISODE_X = re.compile(r"(?<![a-z0-9])(\d{1,2})x(\d{2,3})(?![a-z0-9])", re.IGNORECASE)
_YEAR = re.compile(r"(?<![\w])\(?((?:19|20)\d{2})\)?(?![\w])")
_SMALL_WORDS = {
    "a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "vs", "with",
    "de", "des", "du", "et", "la", "le", "les", "un", "une",
}


def guess_name(filename: str) -> str | None:
    """Return the cleaned file name, or ``None`` when no title can be found."""
    stem, extension = os.path.splitext(filename)
    text = _to_words(stem)
    has_language = is_subtitle(filename) or extension.lower() in AUDIO_EXTENSIONS
    suffix = ""
    if has_language:
        text, suffix = _split_language(text)

    episode = _EPISODE.search(text) or _EPISODE_X.search(text)
    if episode:
        head, tail = text[:episode.start()], text[episode.end():]
        tag = _RELEASE_TAG.search(head)
        if tag and tag.start() > 0:
            head = head[:tag.start()]
        title, year = _split_year(head)
    else:
        title, year, tail = _split_movie(text)

    title = _tidy_title(title)
    only_tags = not year and _RELEASE_TAG.search(title) and all(
        word.lower() in _WEAK_TAGS for word in _RELEASE_TAG.sub(" ", title).split())
    if not title or only_tags:
        return None
    name = f"{title} ({year})" if year else title
    if episode:
        name += " - S{:02d}E{:02d}".format(int(episode[1]), int(episode[2]))
        if episode.re is _EPISODE and episode[3]:
            name += f"-E{int(episode[3]):02d}"
    if has_language and not suffix:
        suffix = _language_in(tail)
    return name + suffix + extension.lower()


def _to_words(stem: str) -> str:
    text = re.sub(r"\(\d\)$", "", stem.strip())  # copy number added by a browser
    text = re.sub(r"^\s*(?:\[[^\]]*\]|\{[^}]*\})[\s._-]*(?=\S)", "", text)  # [group] or [site]
    text = re.sub(r"^\s*www\.\S+?\.[a-z]{2,4}[\s._-]+", "", text, flags=re.IGNORECASE)
    # "S.W.A.T" and "E.T" lose their dots as separators, not as initials.
    text = re.sub(
        r"(?<![^\s._])(?:[A-Z]\.){2,}|(?<![^\s._])(?:[A-Z]\.)+[A-Z](?=[\s._]|$)",
        lambda match: match[0].rstrip(".").replace(".", "\0") + "\0 ", text)
    if not re.search(r"[\s._]", text) and text.count("-") >= 3:
        text = text.replace("-", " ")
    text = re.sub(r"_|\.(?!\s)|\.$", " ", text)
    text = re.sub(r"[\[\]{}]", " ", text)
    return re.sub(r"\s+", " ", text.replace("\0", ".")).strip()


def _split_language(text: str) -> tuple[str, str]:
    """Take ``en``, ``fr forced``, ``eng sdh``... off the end of the name."""
    text = re.sub(r"(?<=[\s-])(en|fr|pt|es|de|nl|zh)-(?:[A-Z]{2}|419)$", r"\1", text)
    code, forced, rest = "", False, text
    while match := re.search(r"(?:^|[\s-])\(?([^\W\d_]+)\)?$", rest):
        word = match[1].lower()
        if word == _FORCED:
            forced = True
        elif not code and word in LANGUAGE_CODES:
            code = LANGUAGE_CODES[word]
        elif word not in _SUBTITLE_NOTES:
            break
        elif code:
            break
        if not rest[:match.start()].strip(" -"):
            return text, ""  # the whole name is a language: it is the title
        rest = rest[:match.start()].rstrip(" -")
    if not code:
        # "Movie hi.srt" alone is Hindi; after another language it is a note.
        return (rest, " forced") if forced else (text, "")
    return rest, f" {code}" + (" forced" if forced else "")


def _language_in(tail: str) -> str:
    """Language given among the release tags: ``S01E01 FRENCH 1080p``."""
    for word in re.findall(r"[^\W\d_]{3,}|(?<!\w)VF(?!\w)", tail):
        if code := LANGUAGE_CODES.get(word.lower()):
            return f" {code}"
    return ""


def _years(text: str) -> list[re.Match[str]]:
    latest = datetime.date.today().year + 1
    return [match for match in _YEAR.finditer(text) if int(match[1]) <= latest]


def _split_year(text: str) -> tuple[str, str]:
    """``Show 2025`` -> ``Show``, ``2025``. A leading year is a title: ``1923``."""
    years = [match for match in _years(text) if text[:match.start()].strip(" -(")]
    if not years:
        return text, ""
    return text[:years[-1].start()], years[-1][1]


def _split_movie(text: str) -> tuple[str, str, str]:
    tag = next((m for m in _RELEASE_TAG.finditer(text) if m.start() > 0), None)
    head, tail = (text[:tag.start()], text[tag.start():]) if tag else (text, "")
    title, year = _split_year(head)
    if year:
        tail = text[len(title):]
    elif tag:
        words = head.split()
        while len(words) > 1 and words[-1].strip("()-").lower() in _WEAK_TAGS:
            tail = f"{words.pop()} {tail}"
        title = " ".join(words)
    return title, year, tail


def _tidy_title(title: str) -> str:
    title = title.strip(" -_,(")
    if title.count("(") != title.count(")"):
        title = title.replace("(", "").replace(")", "")
    title = re.sub(r"\(\s*\)", "", title)
    title = re.sub(r"\s+", " ", title).strip()
    words = title.split(" ")
    if title.islower() or (title.isupper() and len(words) > 1 and "." not in title):
        title = " ".join(
            word.lower() if index and word.lower() in _SMALL_WORDS else word[:1].upper() + word[1:].lower()
            for index, word in enumerate(words))
    return title


@dataclass(frozen=True)
class CleanPlan:
    jobs: list[RenameJob] = field(default_factory=list)
    ignored: list[Ignored] = field(default_factory=list)


def plan(listings: list[Listing], corrections: Mapping[str, str] | None = None) -> CleanPlan:
    """``corrections`` maps a file path to the name (no extension) typed by the user."""
    corrections = corrections or {}
    result = CleanPlan()
    for listing in listings:
        operations = []
        for file in listing.names:
            path = os.path.join(listing.folder, file)
            typed = corrections.get(path)
            extension = os.path.splitext(file)[1].lower()
            new_name = typed + extension if typed else guess_name(file)
            if new_name:
                operations.append((file, new_name))
            else:
                result.ignored.append(Ignored(path, "No title could be found in this name."))
        conflicts = find_conflicts(listing.folder, operations)
        result.jobs.extend(
            RenameJob(listing.folder, file, new_name, conflict=conflict)
            for (file, new_name), conflict in zip(operations, conflicts)
        )
    return result
