"""Tokenise padapāṭha text and render its underlying svara."""

from .text import _CONSONANTS, _OTHER, _SIGNS, _VOWELS, clean


_VOWEL_LETTERS = set(_VOWELS.values())
_CONSONANT_LETTERS = set(_CONSONANTS.values())
_MARKS = {"॑": "S", "॒": "A"}
_SHORT = set("aiufx")
_DEVANAGARI_VOWELS = set(_VOWELS)
_DEVANAGARI_SIGNS = set(_SIGNS)
_DEVANAGARI_CONSONANTS = set(_CONSONANTS)
_TO_DEVANAGARI_VOWEL = {slp: letter for letter, slp in _VOWELS.items()}
_TO_DEVANAGARI_SIGN = {slp: letter for letter, slp in _SIGNS.items()}
_TO_DEVANAGARI_CONSONANT = {slp: letter for letter, slp in _CONSONANTS.items()}
_TO_DEVANAGARI_OTHER = {slp: letter for letter, slp in _OTHER.items() if slp}


def decode(text, after_svarita=False):
    """Return ``[SLP1 letter, underlying accent]`` tokens for Devanagari text."""
    text = clean(text)[0]
    tokens = []
    marks = []
    digits = []
    digit_marks = []
    last_vowel = None

    def add(letter):
        nonlocal last_vowel
        tokens.append([letter, None])
        marks.append(None)
        digits.append(None)
        digit_marks.append(False)
        if letter in _VOWEL_LETTERS:
            last_vowel = len(tokens) - 1

    for char in text:
        if char.isspace():
            continue
        if char in _DEVANAGARI_CONSONANTS:
            add(_CONSONANTS[char])
            add("a")
        elif char in _DEVANAGARI_VOWELS:
            add(_VOWELS[char])
        elif char in _DEVANAGARI_SIGNS:
            if not tokens or tokens[-1][0] != "a":
                raise ValueError(f"vowel sign without a consonant: {char}")
            tokens[-1][0] = _SIGNS[char]
            last_vowel = len(tokens) - 1
        elif char == "्":
            if tokens and tokens[-1][0] == "a":
                tokens.pop()
                marks.pop()
                digits.pop()
                digit_marks.pop()
                last_vowel = next(
                    (index for index in range(len(tokens) - 1, -1, -1) if tokens[index][0] in _VOWEL_LETTERS),
                    None,
                )
        elif char in _OTHER:
            if _OTHER[char]:
                add(_OTHER[char])
        elif char == "ऽ":
            tokens.append(["+", None])
            marks.append(None)
            digits.append(None)
            digit_marks.append(False)
        elif char in "१३":
            if last_vowel is not None:
                digits[last_vowel] = char
        elif char in _MARKS:
            if last_vowel is not None:
                if digits[last_vowel] == "३":
                    digit_marks[last_vowel] = True
                marks[last_vowel] = _MARKS[char]
        elif char in "।॥":
            continue
        else:
            raise ValueError(f"unknown Devanagari character: {char}")

    pracaya = after_svarita
    prev_u = False
    seen_svarita = False
    decoded = []
    for index, (token, mark) in enumerate(zip(tokens, marks)):
        letter = token[0]
        accent = None
        if letter in _VOWEL_LETTERS:
            digit = digits[index]
            kampa = digit == "१" or (digit == "३" and digit_marks[index])
            if kampa:
                accent = "S"
                pracaya = False
            elif mark == "S":
                accent = "A" if prev_u or seen_svarita else "S"
                pracaya = True
                seen_svarita = True
            elif mark == "A":
                accent = "A"
                pracaya = False
                seen_svarita = False
            else:
                accent = "A" if pracaya else "U"
                if accent == "U":
                    seen_svarita = False
            prev_u = accent == "U"
        decoded.append([letter, accent])
        if letter in _VOWEL_LETTERS and digits[index] == "३" and not digit_marks[index]:
            decoded.append(["3", None])
    return decoded


def _next_vowel(tokens, index):
    return next(
        (token[1] for token in tokens[index + 1 :] if token[0] in _VOWEL_LETTERS),
        None,
    )


def _svara_marks(tokens, level=()):
    marks = {}
    pracaya = False
    previous = None
    for index, token in enumerate(tokens):
        if token[0] not in _VOWEL_LETTERS:
            continue
        accent = token[1]
        following = _next_vowel(tokens, index)
        mark = ""
        if accent == "U":
            pracaya = False
        elif accent == "S":
            mark = "॑"
            if following in {"U", "S"} and index not in level:
                mark = "१॒॑" if token[0] in _SHORT else "॒३॒॑"
            pracaya = True
        elif accent == "A":
            if previous == "U":
                mark = "॒" if following in {"U", "S"} else "॑"
                pracaya = True
            elif pracaya:
                if following in {"U", "S"}:
                    mark = "॒"
            else:
                mark = "॒"
        previous = accent
        if mark:
            end = index
            if end + 1 < len(tokens) and tokens[end + 1][0] in {"1", "3"}:
                pass
            else:
                while end + 1 < len(tokens) and tokens[end + 1][0] in {"M", "H", "~"}:
                    end += 1
            marks[end] = mark
    return marks


def render(tokens, gaps=None, level=()):
    """Render decoded tokens as Devanagari, including their svara marks. gaps: {index: text to put before it}.
    level: indexes of svaritas said without kampa."""
    chunks = []
    gaps = gaps or {}  # a vowel after a gap is written in full: सुदुघाम्ऽइव
    for index, token in enumerate(tokens):
        letter = token[0]
        following = tokens[index + 1][0] if index + 1 < len(tokens) else None
        if letter == "+":
            chunks.append("")
        elif letter in _CONSONANT_LETTERS:
            chunk = _TO_DEVANAGARI_CONSONANT[letter]
            if following not in _VOWEL_LETTERS or index + 1 in gaps:
                chunk += "्"
            chunks.append(chunk)
        elif letter in _VOWEL_LETTERS:
            if index and index not in gaps and tokens[index - 1][0] in _CONSONANT_LETTERS:
                chunks.append("" if letter == "a" else _TO_DEVANAGARI_SIGN[letter])
            else:
                chunks.append(_TO_DEVANAGARI_VOWEL[letter])
        elif letter == "1":
            chunks.append("१")
        elif letter == "3":
            chunks.append("३")
        else:
            chunks.append(_TO_DEVANAGARI_OTHER[letter])

    marks = _svara_marks(tokens, level)
    output = []
    for index, chunk in enumerate(chunks):
        if index in gaps:
            output.append(gaps[index])
        output.append(chunk)
        if index in marks:
            output.append(marks[index])
    return "".join(output)
