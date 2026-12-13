"""Pure Python standard-library PDF validator and text extractor.

Supports uncompressed streams, FlateDecode, ASCII85Decode, and combined
ASCII85Decode + FlateDecode (including ReportLab's ``~>endstream`` layout
with no newline preceding ``endstream``), plus ``Tj``/``TJ`` Type1 operators,
kerning-based word spacing, octal escapes, and Windows-1252 decoding.
"""

from __future__ import annotations

import base64
import re
import zlib
from pathlib import Path
from typing import Union

STREAM_RE = re.compile(
    rb"<<((?:[^<>]|<<[^<>]*>>)*)>>\s*stream\r?\n(.*?)endstream",
    re.DOTALL,
)
PAGE_OBJ_RE = re.compile(rb"/Type\s*/Page(?![sA-Za-z0-9])")
PAGES_COUNT_RE = re.compile(rb"/Type\s*/Pages\b[^<>]*?/Count\s+(\d+)", re.DOTALL)
LIT_STRING_FALLBACK_RE = re.compile(rb"\(((?:\\.|[^\\()])*)\)")

_SIMPLE_ESCAPES = {
    ord("n"): b"\n",
    ord("r"): b"\r",
    ord("t"): b"\t",
    ord("b"): b"\b",
    ord("f"): b"\f",
    ord("("): b"(",
    ord(")"): b")",
    ord("\\"): b"\\",
}


def _read_pdf_bytes(pdf_or_bytes: Union[Path, str, bytes, bytearray]) -> bytes:
    if isinstance(pdf_or_bytes, (bytes, bytearray)):
        return bytes(pdf_or_bytes)
    return Path(pdf_or_bytes).read_bytes()


def is_valid_pdf_bytes(raw: bytes) -> bool:
    """Return True if bytes look like a structurally valid PDF file."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) < 100:
        return False
    data = bytes(raw)
    return (
        data.startswith(b"%PDF-")
        and b"%%EOF" in data[-1024:]
        and b"endobj" in data
    )


def count_pdf_pages(pdf_or_bytes: Union[Path, str, bytes, bytearray]) -> int:
    """Count PDF pages via ``/Type /Page`` objects or ``/Pages /Count``."""
    raw = _read_pdf_bytes(pdf_or_bytes)
    page_objs = len(PAGE_OBJ_RE.findall(raw))
    if page_objs > 0:
        return page_objs
    m = PAGES_COUNT_RE.search(raw)
    if m:
        return int(m.group(1))
    return 0


def _decode_ascii85(payload: bytes) -> bytes:
    compact = re.sub(rb"\s+", b"", payload)
    if not compact:
        return b""
    if b"~>" in compact:
        compact = compact[: compact.index(b"~>") + 2]
        return base64.a85decode(compact, adobe=True)
    try:
        return base64.a85decode(compact, adobe=False)
    except ValueError:
        return base64.a85decode(compact + b"~>", adobe=True)


def _decompress_flate(payload: bytes) -> bytes:
    for candidate in (payload, payload.rstrip(b"\r\n")):
        if not candidate:
            continue
        try:
            return zlib.decompress(candidate)
        except zlib.error:
            pass
    return b""


def decode_pdf_streams(raw: bytes) -> list[bytes]:
    """Extract and decompress all content/object streams from raw PDF bytes."""
    streams: list[bytes] = []
    for header, body in STREAM_RE.findall(raw):
        has_a85 = b"/ASCII85Decode" in header or b"/A85" in header
        has_flate = b"/FlateDecode" in header or b"/Fl" in header

        # Skip non-text binary XObjects such as images if explicitly marked
        if b"/Subtype /Image" in header or b"/Subtype/Image" in header:
            continue

        decoded = body
        try:
            if has_a85 and has_flate:
                decoded = _decompress_flate(_decode_ascii85(body))
            elif has_flate:
                decoded = _decompress_flate(body)
            elif has_a85:
                decoded = _decode_ascii85(body)
        except Exception:
            decoded = b""

        if decoded:
            streams.append(decoded)
    return streams


def unescape_pdf_string(s: bytes) -> str:
    """Decode PDF literal string escapes (octal + standard) as cp1252."""
    out = bytearray()
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch != 92:  # '\\'
            out.append(ch)
            i += 1
            continue

        i += 1
        if i >= n:
            break
        nxt = s[i]

        # Line continuation: \r\n, \n, or \r
        if nxt == 13:  # '\r'
            i += 1
            if i < n and s[i] == 10:
                i += 1
            continue
        if nxt == 10:  # '\n'
            i += 1
            continue

        if nxt in _SIMPLE_ESCAPES:
            out.extend(_SIMPLE_ESCAPES[nxt])
            i += 1
            continue

        # 1 to 3 octal digits
        if 48 <= nxt <= 55:  # '0'..'7'
            oct_digits = bytes([nxt])
            i += 1
            for _ in range(2):
                if i < n and 48 <= s[i] <= 55:
                    oct_digits += bytes([s[i]])
                    i += 1
                else:
                    break
            out.append(int(oct_digits, 8) & 0xFF)
            continue

        out.append(nxt)
        i += 1

    return bytes(out).decode("cp1252", errors="replace")


def _read_literal_string(st: bytes, idx: int) -> tuple[bytes, int]:
    """Read a balanced PDF literal string starting at ``st[idx] == b'('``."""
    assert st[idx] == 40
    idx += 1
    depth = 1
    buf = bytearray()
    n = len(st)
    while idx < n and depth > 0:
        ch = st[idx]
        if ch == 92:  # '\\'
            buf.append(ch)
            idx += 1
            if idx < n:
                buf.append(st[idx])
                idx += 1
            continue
        if ch == 40:  # '('
            depth += 1
            buf.append(ch)
            idx += 1
            continue
        if ch == 41:  # ')'
            depth -= 1
            if depth == 0:
                idx += 1
                break
            buf.append(ch)
            idx += 1
            continue
        buf.append(ch)
        idx += 1
    return bytes(buf), idx


def extract_text_from_stream(st: bytes) -> str:
    """Parse PDF text operators (Tj, TJ, ', \", Td, TD, Tm, T*, ET) into text."""
    chunks: list[str] = []
    operands: list[object] = []
    i = 0
    n = len(st)

    while i < n:
        ch = st[i]

        # Whitespace
        if ch in (9, 10, 12, 13, 32):
            i += 1
            continue

        # Comment
        if ch == 37:  # '%'
            while i < n and st[i] not in (10, 13):
                i += 1
            continue

        # Literal string
        if ch == 40:  # '('
            raw_lit, i = _read_literal_string(st, i)
            operands.append(("str", unescape_pdf_string(raw_lit)))
            continue

        # Hex string or dict delimiter
        if ch == 60:  # '<'
            if i + 1 < n and st[i + 1] == 60:
                i += 2
                continue
            end_hex = st.find(b">", i + 1)
            if end_hex == -1:
                break
            hex_bytes = re.sub(rb"\s+", b"", st[i + 1 : end_hex])
            if len(hex_bytes) % 2 == 1:
                hex_bytes += b"0"
            try:
                decoded = bytes.fromhex(hex_bytes.decode("ascii")).decode(
                    "cp1252", errors="replace"
                )
            except ValueError:
                decoded = ""
            operands.append(("str", decoded))
            i = end_hex + 1
            continue

        # Array '[' ... ']'
        if ch == 91:  # '['
            arr_items: list[object] = []
            i += 1
            while i < n:
                ach = st[i]
                if ach in (9, 10, 12, 13, 32):
                    i += 1
                    continue
                if ach == 93:  # ']'
                    i += 1
                    break
                if ach == 40:  # '('
                    raw_lit, i = _read_literal_string(st, i)
                    arr_items.append(("str", unescape_pdf_string(raw_lit)))
                    continue
                if ach == 60:  # '<'
                    end_hex = st.find(b">", i + 1)
                    if end_hex == -1:
                        i = n
                        break
                    hex_bytes = re.sub(rb"\s+", b"", st[i + 1 : end_hex])
                    if len(hex_bytes) % 2 == 1:
                        hex_bytes += b"0"
                    try:
                        decoded = bytes.fromhex(hex_bytes.decode("ascii")).decode(
                            "cp1252", errors="replace"
                        )
                    except ValueError:
                        decoded = ""
                    arr_items.append(("str", decoded))
                    i = end_hex + 1
                    continue
                # Number inside TJ array
                m_num = re.match(rb"[+-]?(?:\d+\.?\d*|\.\d+)", st[i:])
                if m_num:
                    arr_items.append(("num", float(m_num.group(0))))
                    i += len(m_num.group(0))
                    continue
                i += 1
            operands.append(("arr", arr_items))
            continue

        # Name '/...'
        if ch == 47:  # '/'
            i += 1
            while i < n and st[i] not in b" \t\r\n\f()<>[]{}/%":
                i += 1
            continue

        # Number or operator token
        j = i
        while j < n and st[j] not in b" \t\r\n\f()<>[]{}/%":
            j += 1
        token = st[i:j].decode("latin-1", errors="replace")
        i = j

        if token == "Tj":
            if operands and isinstance(operands[-1], tuple) and operands[-1][0] == "str":
                chunks.append(str(operands[-1][1]))
            operands.clear()
        elif token == "TJ":
            if operands and isinstance(operands[-1], tuple) and operands[-1][0] == "arr":
                parts: list[str] = []
                for item in operands[-1][1]:  # type: ignore[index]
                    if item[0] == "str":
                        parts.append(str(item[1]))
                    elif item[0] == "num" and float(item[1]) <= -180.0:
                        parts.append(" ")
                chunks.append("".join(parts))
            operands.clear()
        elif token in ("'", '"'):
            if operands and isinstance(operands[-1], tuple) and operands[-1][0] == "str":
                chunks.append("\n" + str(operands[-1][1]))
            operands.clear()
        elif token in ("T*", "Td", "TD", "Tm", "ET"):
            if chunks and not chunks[-1].endswith("\n"):
                chunks.append("\n")
            operands.clear()
        else:
            try:
                operands.append(("num", float(token)))
            except ValueError:
                operands.clear()

    return "".join(chunks)


def extract_pdf_lines(pdf_or_bytes: Union[Path, str, bytes, bytearray]) -> list[str]:
    """Extract non-empty normalized text lines from a PDF file or bytes."""
    raw = _read_pdf_bytes(pdf_or_bytes)
    streams = decode_pdf_streams(raw)

    raw_text_parts = [extract_text_from_stream(st) for st in streams]
    combined = "\n".join(part for part in raw_text_parts if part.strip())

    # Fallback: scan raw literal strings if stream text operators yielded nothing
    if not combined.strip():
        fallback_items = [
            unescape_pdf_string(m) for m in LIT_STRING_FALLBACK_RE.findall(raw)
        ]
        combined = "\n".join(item for item in fallback_items if item.strip())

    lines: list[str] = []
    for line in combined.splitlines():
        normalized = re.sub(r"[ \t]+", " ", line).strip()
        if normalized:
            lines.append(normalized)
    return lines


def extract_pdf_text(pdf_or_bytes: Union[Path, str, bytes, bytearray]) -> str:
    """Extract normalized whitespace-collapsed text from a PDF file or bytes."""
    lines = extract_pdf_lines(pdf_or_bytes)
    return re.sub(r"\s+", " ", " ".join(lines)).strip()
