def find_placeholder_marker(text):
    for marker in PLACEHOLDER_SMAP_MARKERS:
        if marker in text:
            return marker
    return None
