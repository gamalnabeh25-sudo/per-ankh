"""Share display-digit equivalence without losing numeric content."""

import re

DISPLAY_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
NUMBER = re.compile(r'[0-9]+')


def normalize_numbers(text: str) -> tuple[str, tuple[str, ...]]:
    """Return folded text and the ordered numeric tokens, repeats and zeroes intact."""
    folded = text.translate(DISPLAY_DIGITS)
    return folded, tuple(NUMBER.findall(folded))
