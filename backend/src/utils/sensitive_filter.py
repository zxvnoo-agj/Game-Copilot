import re

# Common sensitive patterns
SENSITIVE_PATTERNS = [
    # Passwords
    re.compile(r'密码[：:]\s*\S+', re.IGNORECASE),
    re.compile(r'password[：:]\s*\S+', re.IGNORECASE),
    # Phone numbers (China)
    re.compile(r'1[3-9]\d{9}'),
    # ID numbers (China)
    re.compile(r'\d{17}[\dXx]'),
    # Email addresses
    re.compile(r'\S+@\S+\.\S+'),
    # IP addresses
    re.compile(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}'),
    # Credit card numbers
    re.compile(r'\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}'),
]


def contains_sensitive_info(text: str) -> bool:
    """Check if text contains sensitive information.

    Args:
        text: Input text to check

    Returns:
        True if sensitive patterns found
    """
    for pattern in SENSITIVE_PATTERNS:
        if pattern.search(text):
            return True
    return False


def filter_sensitive_text(text: str) -> str:
    """Filter sensitive information from text.

    Args:
        text: Input text to filter

    Returns:
        Filtered text with sensitive info replaced
    """
    filtered = text
    for pattern in SENSITIVE_PATTERNS:
        filtered = pattern.sub('[FILTERED]', filtered)
    return filtered


def get_sensitive_matches(text: str) -> list[str]:
    """Get list of sensitive matches found in text.

    Args:
        text: Input text to check

    Returns:
        List of matched sensitive strings
    """
    matches = []
    for pattern in SENSITIVE_PATTERNS:
        matches.extend(pattern.findall(text))
    return matches
