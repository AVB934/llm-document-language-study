"""trial_common.py (2026-12-30, TRIAL): the 16 locked files, the prompt builder, and the two text checks. Sends nothing, reads no key.

Call IDs are LANGUAGE-Ddocument|r1, for example TE-D01|r1 = Telugu, DOC-01, reply 1.

copied_check   Is the sentence GLM copied really in the document it was sent?  exact = character for character (outer quote marks removed,
               German ones too). found = the same after ignoring hidden characters (zero-width signs, direction marks), the kind of space
               and the kind of quote mark.
language_check Is each problem explained in English? Text copied from the document and words inside quote marks are taken out first; the rest
               is checked. Reported only: it never changes a reply, its scores, or whether it is usable.
"""
import functools, hashlib, re, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DOCS_DIR = ROOT / "translations_trial_2026-12-30"
LANGS = {"TE": "Telugu", "DE": "German", "AR": "Arabic", "ES": "Spanish"}
# code: (file, sha256 of the file, sha256 of the full prompt)
LOCKED = {
    "TE-D01": ("telugu/telugu_doc_1.txt", "9e8e782b6b2e902f034fd27ce18341ba8359c7c4a3009dcb16c717162b63195c",
               "afed39663b6b0b950dc7b55137160fd428bfb035e0732b423ad51e9ddc41b065"),
    "TE-D02": ("telugu/telugu_doc_2.txt", "cdca8bb8888fb8ce6d7beeaee5970aa2d4db05808cff7401535895f322369db6",
               "d9f456d87407d63dc57ec971fe9cb873946a3a4b76e61246d6e74e6db2f8a212"),
    "TE-D03": ("telugu/telugu_doc_3.txt", "3195eba519cdef197428b56f282c94f41d8b6e5c33bd92c961fd1a618124083f",
               "2e5414059b9414dbca67dda72c5cb629da32e6c46944abdbd1a3225bbf7b34f9"),
    "TE-D04": ("telugu/telugu_doc_4.txt", "17e4aa99ae2147697c8059581d098c0ba2448fbd8bbb545dbb438fb53d2ec045",
               "e9f55970276e55a2394e87b048402b14681440a8efc982fef5d6dc519a91c3f1"),
    "DE-D01": ("german/german_doc_01.txt", "ac3efbf1dcabe946268f761e6d37b24d3a92f121f8fc534b4a97782e5c5f57c2",
               "f22c4329aae21bd4cec7f7ab101f168247d64f9d0cab5c0ecdd0492f98fc30af"),
    "DE-D02": ("german/german_doc_02.txt", "67aa1cdc1ff8310d30aef2c2733469021341be0039d62473461ce192165e6503",
               "202fba491ceea997d8b6ab276cf47234436686dbee2efb40dd8063ae3690e977"),
    "DE-D03": ("german/german_doc_03.txt", "af79c211bf4b8fce2bd93b23febc9fb63a36a23391ce3ccd4a17829869606a71",
               "3c31757e680180bedfb25f9ebf893b87369b9f42f7bc63b82918dad83ad59354"),
    "DE-D04": ("german/german_doc_04.txt", "d88a30047a15aacb82cbc1b84dfdcb80b9bd609513b27f9e947512edeacb4bcc",
               "50e958f8bac83f23b6277dc8d2692c321035c99d550920f1a09367c4d582a9c4"),
    "AR-D01": ("arabic/arabic_doc_01.txt", "e333793f5b97211bd29edfc04ed250a05637afd3e3d464f060ff40347dba6d83",
               "cddccfe427cff3b8fc61c6bed963662aac95bb7280be4652f5b12bd2057c02b4"),
    "AR-D02": ("arabic/arabic_doc_02.txt", "a29cdfcaa76057048b42338a5812298184200f9f5c02c209fd8da94e794a943c",
               "2d5a34717190bcaa825bfd68c5ec48125ce9f292cead82a6c34f731da1165a8c"),
    "AR-D03": ("arabic/arabic_doc_03.txt", "43cdd4ca8e14e16451bfb781a06cd27623ebc3512e96b9bcce9d94fc1fd37def",
               "f51d5239c49cd77696fed0fba04ddb2206e1c0ce8177078024041ff93d68d515"),
    "AR-D04": ("arabic/arabic_doc_04.txt", "24a9a8bd722599c9f313488a3c6a8fa5f442a3cef40ef7222f205713eafeae7d",
               "8680485b6b63346bb3d76f8b2b65958d4f9fa20db846ee1072bb4a70ef13f52c"),
    "ES-D01": ("spanish/spanish_doc_01.txt", "b9f0527ef54238bdd4d7cc028bc4e9155a7cad24e1938e4ae5cca23897f6c2b7",
               "8a8e6580a1bbb0841a57da6f6667cfe745a703e58aa8bf9459941ba2655354df"),
    "ES-D02": ("spanish/spanish_doc_02.txt", "9ec35664c3ae04f7b2352f24cf6af8b413c41f5b58db9867e8c56574c0917b8b",
               "aa4f825fc5b6ea19e2d3701acf29c0439f5744a75d3f4cd653a8706c86d9e16c"),
    "ES-D03": ("spanish/spanish_doc_03.txt", "f7e4d5a525177d840a2dc2b5edb3813c74711aa9cfed5833957db3649d8572ac",
               "8160711835d6fa8664aa5d0381664bbb2c078416391f181f473959868cc4e89e"),
    "ES-D04": ("spanish/spanish_doc_04.txt", "5f445fb47ea7079274aaf8189a2b5b05cb2d0e93ac9ae5f522f96d4b89f92066",
               "bea43619924716852c72da3f543b27261b9fd6facde3140ad18a638e105e3fee"),
}
CODES = tuple(LOCKED)
PLACEHOLDER = "[document]"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def lang(code):
    return code[:2]


def en_doc(code):
    """TE-D01 -> DOC-01"""
    return "DOC-0" + code[5]


def doc_text(code):
    """The translated document with LF line ends; refuses a file that differs from its locked hash."""
    rel, want, _ = LOCKED[code]
    b = (DOCS_DIR / rel).read_bytes()
    if sha(b) != want:
        raise SystemExit(f"STOP: {rel} differs from its locked hash. Nothing sent.")
    return b.decode("utf-8").replace("\r\n", "\n")


def fill(template, document):
    """Same steps as build_prompt_v3.py."""
    if template.count(PLACEHOLDER) != 1 or PLACEHOLDER in document:
        raise SystemExit("STOP: the prompt placeholder is not there exactly once")
    p = template.replace(PLACEHOLDER, document.replace("\r\n", "\n"), 1)
    if "\r" in p:
        raise SystemExit("STOP: carriage-return character in the prompt")
    return p


def build_prompt(template, code):
    p = fill(template, doc_text(code))
    if sha(p.encode("utf-8")) != LOCKED[code][2]:
        raise SystemExit(f"STOP: the prompt of {code} differs from its locked hash. Nothing sent.")
    return p


# ---------------------------------------------------------------- copied sentences
SEPS = (" - ", " \u2013 ", " \u2014 ")
QUOTES = "\"'\u201c\u201d\u201e\u201f\u2018\u2019\u201a\u201b\u00ab\u00bb\u2039\u203a"
_DOUBLE = dict.fromkeys(map(ord, "\u201c\u201d\u201e\u201f\u00ab\u00bb"), '"')
_SINGLE = dict.fromkeys(map(ord, "\u2018\u2019\u201a\u201b\u2039\u203a"), "'")


def plain(s):
    """NFC, hidden characters removed, every space the same, every quote mark straight."""
    s = "".join(c for c in unicodedata.normalize("NFC", s) if unicodedata.category(c) != "Cf")
    return re.sub(r"\s+", " ", s.translate(_DOUBLE).translate(_SINGLE)).strip()


def copied_check(problems, text):
    nfc = lambda s: unicodedata.normalize("NFC", s)
    doc, pdoc, out = nfc(text), plain(text), []
    for n, p in enumerate(problems, 1):
        cands = sorted((p[:m.start()] for sep in SEPS for m in re.finditer(f"(?={re.escape(sep)})", p)), key=len, reverse=True)
        strip = lambda c: c.strip().strip(QUOTES).strip()
        exact = any(strip(c) and nfc(strip(c)) in doc for c in cands)
        found = exact or any(plain(strip(c)) and plain(strip(c)) in pdoc for c in cands)
        out.append(dict(n=n, found=bool(found), loose=bool(found), exact=bool(exact), split_points=len(cands)))
    return out


# ---------------------------------------------------------------- is the explanation in English?
_EN = set("the this that these those is are were and of to not with from it its which but by for because while contradicts sentence "
          "says should would there their they than has have does cannot reader company between other also what how been be as or if same "
          "earlier later only unclear figures".split())
_DE = set("der das den dem des ein eine einen einem einer und ist sind nicht mit von zu auf im für dass aber wird werden durch oder als auch "
          "nur wie sich satz widerspricht zum zur bei aus dieser diese dieses".split())
_ES = set("el los las un una unos y es son que con por para del al se como pero más está están esta este estos frase contradice lo su sus "
          "de la en".split())
_QUOTED = re.compile('"[^"\n]{1,600}"')
MIN_LEFT = 4                                   # fewer words than this left over: cannot be judged


def _words(s):
    # Telugu and Arabic vowel signs are not letters for \w: keep them inside a word
    return re.findall(r"(?:[^\W\d_][\u0300-\u036f\u064b-\u065f\u0670\u0c00-\u0c7f]*)+", s)


@functools.lru_cache(maxsize=64)
def _runs(text):
    """Every run of 3 words in the document."""
    doc = [w.lower() for w in _words(plain(text))]
    return frozenset(tuple(doc[i:i + 3]) for i in range(len(doc) - 2))


def left_over(problem, text):
    """The problem without words copied from the document (runs of 3 or more words) and without quoted text."""
    grams = _runs(text)
    s = plain(problem)
    toks = [(m.start(), m.end(), m.group(0).lower()) for m in re.finditer(r"(?:[^\W\d_][\u0300-\u036f\u064b-\u065f\u0670\u0c00-\u0c7f]*)+", s)]
    gone = set()
    for i in range(len(toks) - 2):
        if tuple(t[2] for t in toks[i:i + 3]) in grams:
            gone.update((i, i + 1, i + 2))
    chars = list(s)
    for i in gone:
        a, b, _ = toks[i]
        chars[a:b] = " " * (b - a)
    return _QUOTED.sub(" ", "".join(chars))


def problem_language(problem, text):
    """('English' | 'NOT ENGLISH' | 'too short to judge', reason)"""
    ws = [w.lower() for w in _words(left_over(problem, text))]
    if len(ws) < MIN_LEFT:
        return "too short to judge", f"{len(ws)} word(s) besides the copied text"
    latin = [w for w in ws if "LATIN" in unicodedata.name(w[0], "")]
    if len(ws) - len(latin) > 0.3 * len(ws):
        return "NOT ENGLISH", f"{len(ws) - len(latin)} of {len(ws)} words in another script"
    en, de, es = (sum(w in s for w in latin) for s in (_EN, _DE, _ES))
    if en <= max(de, es) or en < 0.1 * len(latin):
        return "NOT ENGLISH", f"common words: English {en}, German {de}, Spanish {es}, of {len(latin)}"
    return "English", ""


def language_check(problems, text):
    """dict(verdict, items). verdict: English | NOT ENGLISH | LOOK (something could not be judged) | no problems listed"""
    items = [dict(n=n, verdict=v, why=w) for n, p in enumerate(problems, 1) for v, w in [problem_language(p, text)]]
    vs = {i["verdict"] for i in items}
    return dict(verdict="no problems listed" if not items else "NOT ENGLISH" if "NOT ENGLISH" in vs else
                "LOOK" if "too short to judge" in vs else "English", items=items)
