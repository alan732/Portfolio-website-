"""Tier 2: Boundary & Corner-Case Tests (44 tests across Features F1–F8)."""

from __future__ import annotations

import hashlib
import re
import urllib.request
from pathlib import Path
from typing import Callable

from playwright.sync_api import Page

from .conftest import (
    DIST_DIR,
    PageTrackers,
    assert_no_horizontal_overflow,
    assert_rects_non_overlapping,
    get_bounding_rects,
    get_transform_xy,
    scroll_to_fraction,
    scroll_to_selector,
    wait_for_app_ready,
)
from .pdf_utils import (
    count_pdf_pages,
    extract_pdf_text,
    is_valid_pdf_bytes,
)


def _fetch_resume_pdf(base_url: str) -> bytes:
    with urllib.request.urlopen(f"{base_url}/Alan_Dsouza_Resume.pdf", timeout=10) as resp:
        assert resp.status == 200
        return resp.read()


def _relative_luminance(rgb_str: str) -> float:
    nums = [int(x) for x in re.findall(r"\d+", rgb_str)[:3]]
    if len(nums) < 3:
        return 0.0

    def _chan(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (_chan(nums[0]), _chan(nums[1]), _chan(nums[2]))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_ratio(fg_rgb: str, bg_rgb: str = "rgb(11, 8, 12)") -> float:
    l1 = _relative_luminance(fg_rgb)
    l2 = _relative_luminance(bg_rgb)
    lighter, darker = max(l1, l2), min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


# =============================================================================
# F1 Boundaries (6 tests)
# =============================================================================


def test_f1_boundary_dist_pdf_exists_and_no_placeholders() -> None:
    pdf_path = DIST_DIR / "Alan_Dsouza_Resume.pdf"
    assert pdf_path.is_file(), f"Built PDF artifact missing at {pdf_path}"
    raw = pdf_path.read_bytes()
    assert 1000 < len(raw) < 2_000_000, f"Unexpected PDF artifact size: {len(raw)}"
    assert b"/Type /Page" in raw or b"/Type/Page" in raw
    assert b"endobj" in raw

    text = extract_pdf_text(raw)
    lower = text.lower()
    for placeholder in ("tbd", "lorem ipsum", "todo", "example.com"):
        assert placeholder not in lower, f"Placeholder '{placeholder}' found in PDF"


def test_f1_boundary_pdf_no_mojibake_or_replacement_chars(base_url: str) -> None:
    raw = _fetch_resume_pdf(base_url)
    text = extract_pdf_text(raw)
    assert "\ufffd" not in text, "Unicode replacement character found in extracted PDF text"
    assert "\\050" not in text and "\\051" not in text
    assert "???" not in text


def test_f1_boundary_pdf_email_phone_linkedin_contiguous(base_url: str) -> None:
    raw = _fetch_resume_pdf(base_url)
    text = extract_pdf_text(raw)
    assert re.search(r"adsouza978@gmail\.com", text)
    assert re.search(r"\+91\s*9664767599", text)
    assert re.search(r"www\.linkedin\.com/in/alan-dsouza-554146282", text)


def test_f1_boundary_pdf_exact_case_proper_nouns_and_years(base_url: str) -> None:
    raw = _fetch_resume_pdf(base_url)
    text = extract_pdf_text(raw)
    for token in (
        "Alan Dsouza",
        "Vadodara",
        "Gujarat",
        "India",
        "Sociallane",
        "Inferno Partners",
        "Patterns LLC",
        "Parul University",
        "Don Bosco High School",
        "2023",
        "2025",
        "2026",
        "2031",
    ):
        assert token in text, f"Exact-case token missing in PDF: {token!r}"


def test_f1_boundary_pdf_page_count_one_to_two(base_url: str) -> None:
    raw = _fetch_resume_pdf(base_url)
    pages = count_pdf_pages(raw)
    assert 1 <= pages <= 2, f"Expected 1–2 resume pages, got {pages}"


def test_f1_boundary_pdf_repeated_fetch_deterministic(base_url: str) -> None:
    digest_1 = hashlib.sha256(_fetch_resume_pdf(base_url)).hexdigest()
    digest_2 = hashlib.sha256(_fetch_resume_pdf(base_url)).hexdigest()
    assert digest_1 == digest_2


# =============================================================================
# F2 Boundaries (6 tests)
# =============================================================================


def test_f2_boundary_repeated_clicks_consistent_downloads(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    hashes: list[str] = []
    for idx in range(2):
        with page.expect_download(timeout=15000) as dl_info:
            page.locator("a.resume-button").click()
        target = tmp_path / f"repeat_{idx}.pdf"
        dl_info.value.save_as(target)
        raw = target.read_bytes()
        assert is_valid_pdf_bytes(raw)
        hashes.append(hashlib.sha256(raw).hexdigest())
    assert hashes[0] == hashes[1]
    assert trackers.page_errors == []


def test_f2_boundary_download_at_75_percent_scroll(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    scroll_to_fraction(page, 0.75)
    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    download = dl_info.value
    assert download.suggested_filename == "Alan_Dsouza_Resume.pdf"
    saved = tmp_path / "scrolled_75.pdf"
    download.save_as(saved)
    assert is_valid_pdf_bytes(saved.read_bytes())
    assert trackers.page_errors == []


def test_f2_boundary_keyboard_focus_and_enter_download(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    btn = page.locator("a.resume-button")
    btn.focus()
    is_focused = page.evaluate(
        "() => document.activeElement === document.querySelector('a.resume-button')"
    )
    assert is_focused, "a.resume-button could not receive keyboard focus"
    with page.expect_download(timeout=15000) as dl_info:
        page.keyboard.press("Enter")
    saved = tmp_path / "keyboard_enter.pdf"
    dl_info.value.save_as(saved)
    assert dl_info.value.suggested_filename == "Alan_Dsouza_Resume.pdf"
    assert is_valid_pdf_bytes(saved.read_bytes())
    assert trackers.page_errors == []


def test_f2_boundary_no_duplicate_listeners_after_resize(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    for width, height in ((390, 844), (1440, 900)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(350)

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "post_resize.pdf"
    dl_info.value.save_as(saved)
    assert is_valid_pdf_bytes(saved.read_bytes())
    assert trackers.page_errors == []


def test_f2_boundary_icon_span_click_bubbles_download(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, _ = fresh_page_factory(width=1440, height=900)
    has_cursor_disable = page.evaluate(
        "() => document.querySelector('a.resume-button')?.getAttribute('data-cursor') === 'disable'"
    )
    assert has_cursor_disable
    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button span").click()
    saved = tmp_path / "span_bubble.pdf"
    dl_info.value.save_as(saved)
    assert dl_info.value.suggested_filename == "Alan_Dsouza_Resume.pdf"
    assert is_valid_pdf_bytes(saved.read_bytes())


def test_f2_boundary_download_after_anchor_navigation(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    page.locator('.header a[href="#contact"]').click()
    page.wait_for_timeout(1200)
    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "after_anchor.pdf"
    dl_info.value.save_as(saved)
    assert is_valid_pdf_bytes(saved.read_bytes())
    assert trackers.page_errors == []


# =============================================================================
# F3 Boundaries (6 tests)
# =============================================================================


def _assert_resume_reachable(page: Page, vw: int, vh: int, min_tap: float = 0.0) -> None:
    rect = get_bounding_rects(page, "a.resume-button")[0]
    assert rect["left"] >= 0 and rect["top"] >= 0, f"Out of left/top: {rect}"
    assert rect["right"] <= vw and rect["bottom"] <= vh, f"Out of {vw}x{vh}: {rect}"
    if min_tap > 0:
        assert rect["width"] >= min_tap and rect["height"] >= min_tap, f"Small tap: {rect}"
    hit_ok = page.evaluate(
        """() => {
            const btn = document.querySelector('a.resume-button');
            const r = btn.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return !!hit && (hit === btn || btn.contains(hit));
        }"""
    )
    assert hit_ok, f"a.resume-button obstructed at {vw}x{vh}"


def test_f3_boundary_narrow_mobile_360x640(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=360, height=640, has_touch=True, is_mobile=True)
    _assert_resume_reachable(page, 360, 640, min_tap=44.0)
    assert_no_horizontal_overflow(page, "f3 360x640")


def test_f3_boundary_css_breakpoint_767_and_768(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=767, height=800, has_touch=True, is_mobile=True)
    _assert_resume_reachable(page, 767, 800, min_tap=44.0)
    page.set_viewport_size({"width": 768, "height": 800})
    page.wait_for_timeout(300)
    _assert_resume_reachable(page, 768, 800)


def test_f3_boundary_matchmedia_1024_and_1025(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=1024, height=768)
    _assert_resume_reachable(page, 1024, 768)
    page.set_viewport_size({"width": 1025, "height": 768})
    page.wait_for_timeout(400)
    _assert_resume_reachable(page, 1025, 768)


def test_f3_boundary_fixed_across_0_50_100_scroll(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    for label, page, vw, vh in (
        ("desktop", desktop_shared, 1440, 900),
        ("mobile", mobile_shared, 390, 844),
    ):
        for frac in (0.0, 0.50, 1.0):
            scroll_to_fraction(page, frac)
            _assert_resume_reachable(page, vw, vh, min_tap=44.0 if label == "mobile" else 0.0)


def test_f3_boundary_contrast_and_span_selector_applied(desktop_shared: Page) -> None:
    colors: dict[str, str] = desktop_shared.evaluate(
        """() => {
            const btn = document.querySelector('a.resume-button');
            const span = document.querySelector('a.resume-button span');
            return {
                btnColor: getComputedStyle(btn).color,
                spanColor: getComputedStyle(span).color,
            };
        }"""
    )
    assert _contrast_ratio(colors["btnColor"]) >= 4.5, f"Low .resume-button contrast: {colors}"
    assert _contrast_ratio(colors["spanColor"]) >= 4.5, f"Low .resume-button span contrast: {colors}"


def test_f3_boundary_no_overlap_with_social_or_contact_links(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    for label, page in (("desktop", desktop_shared), ("mobile", mobile_shared)):
        scroll_to_fraction(page, 1.0)
        resume_rect = get_bounding_rects(page, "a.resume-button")[0]
        social_rects = get_bounding_rects(page, ".social-icons a")
        for idx, s_rect in enumerate(social_rects):
            assert_rects_non_overlapping(
                resume_rect, s_rect, label=f"{label} resume vs social[{idx}]"
            )


# =============================================================================
# F4 Boundaries (5 tests)
# =============================================================================


def test_f4_boundary_scroll_zero_baseline(desktop_shared: Page) -> None:
    bd_rect = get_bounding_rects(desktop_shared, ".parallax-backdrop")[0]
    assert bd_rect["left"] >= -1.0 and bd_rect["right"] <= 1441.0
    assert_no_horizontal_overflow(desktop_shared, "f4 scroll=0")


def test_f4_boundary_scroll_max_bottom(desktop_shared: Page) -> None:
    scroll_to_fraction(desktop_shared, 1.0)
    assert_no_horizontal_overflow(desktop_shared, "f4 scroll=100%")
    contact_rect = get_bounding_rects(desktop_shared, "#contact")[0]
    assert contact_rect["bottom"] > 0 and contact_rect["top"] < 900


def test_f4_boundary_rapid_scroll_reversal(desktop_shared: Page) -> None:
    selectors = [
        ".parallax-grid",
        ".parallax-orb--1",
        ".parallax-orb--2",
        ".parallax-orb--3",
    ]
    start_ys = {s: get_transform_xy(desktop_shared, s)[0][1] for s in selectors}
    scroll_to_fraction(desktop_shared, 1.0)
    scroll_to_fraction(desktop_shared, 0.0)
    end_ys = {s: get_transform_xy(desktop_shared, s)[0][1] for s in selectors}

    for s in selectors:
        assert abs(end_ys[s] - start_ys[s]) <= 3.0, (
            f"Backdrop {s} failed to return to baseline after 0->100->0%: "
            f"start={start_ys[s]}, end={end_ys[s]}"
        )


def test_f4_boundary_ultra_wide_1920x1080(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=1920, height=1080)
    bd_rect = get_bounding_rects(page, ".parallax-backdrop")[0]
    assert bd_rect["width"] >= 1900.0
    scroll_to_fraction(page, 0.5)
    assert_no_horizontal_overflow(page, "f4 1920x1080")


def test_f4_boundary_narrow_mobile_360x740(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=360, height=740, has_touch=True, is_mobile=True)
    for frac in (0.0, 0.5, 1.0):
        scroll_to_fraction(page, frac)
        assert_no_horizontal_overflow(page, f"f4 360x740 frac={frac}")


# =============================================================================
# F5 Boundaries (5 tests)
# =============================================================================


def test_f5_boundary_breakpoint_1024_vs_1025(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page_1024, t_1024 = fresh_page_factory(width=1024, height=768)
    assert page_1024.locator(".techstack").count() == 0
    scroll_to_fraction(page_1024, 0.4)
    assert t_1024.page_errors == []

    page_1025, t_1025 = fresh_page_factory(width=1025, height=768)
    assert page_1025.locator(".techstack").count() == 1
    scroll_to_fraction(page_1025, 0.4)
    assert t_1025.page_errors == []


def test_f5_boundary_splittext_breakpoint_899_vs_900(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    for width in (899, 900):
        page, trackers = fresh_page_factory(width=width, height=800)
        scroll_to_selector(page, "#about", offset_px=100)
        para_op = page.evaluate(
            "() => parseFloat(getComputedStyle(document.querySelector('.about-me p.para')).opacity)"
        )
        assert para_op > 0.9, f"About paragraph hidden at width={width}: opacity={para_op}"
        assert trackers.page_errors == []


def test_f5_boundary_scroll_top_and_bottom_clamping(desktop_shared: Page) -> None:
    desktop_shared.evaluate(
        "() => window.scrollTo({ top: -200, left: 0, behavior: 'instant' })"
    )
    desktop_shared.wait_for_timeout(300)
    top_vals = get_transform_xy(desktop_shared, "[data-parallax-layer]")
    assert all(y == y for _, y in top_vals)  # non-NaN

    desktop_shared.evaluate(
        "() => window.scrollTo({ top: document.documentElement.scrollHeight + 2000, left: 0, behavior: 'instant' })"
    )
    desktop_shared.wait_for_timeout(450)
    bot_vals = get_transform_xy(desktop_shared, "[data-parallax-layer]")
    assert all(y == y and abs(y) < 50_000 for _, y in bot_vals)


def test_f5_boundary_micro_scroll_increments(desktop_shared: Page) -> None:
    samples: list[list[float]] = []
    for frac in (0.10, 0.20, 0.30):
        scroll_to_fraction(desktop_shared, frac)
        samples.append([y for _, y in get_transform_xy(desktop_shared, "[data-parallax-layer]")])

    assert len(samples[0]) >= 6
    for row in samples:
        assert all(y == y and abs(y) < 50_000 for y in row)


def test_f5_boundary_short_viewport_1280x620(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(width=1280, height=620)
    scroll_to_fraction(page, 0.5)
    assert_no_horizontal_overflow(page, "f5 1280x620")
    assert trackers.page_errors == []


# =============================================================================
# F6 Boundaries (5 tests)
# =============================================================================


def test_f6_boundary_work_pin_entry_and_exit(desktop_shared: Page) -> None:
    scroll_to_selector(desktop_shared, "#work", offset_px=150)
    scroll_to_selector(desktop_shared, "#work", offset_px=-200)
    pinned_m42 = get_transform_xy(desktop_shared, "#work.work-section")[0][1]
    assert abs(pinned_m42) <= 1.0

    scroll_to_selector(desktop_shared, "#contact", offset_px=0)
    contact_rect = get_bounding_rects(desktop_shared, "#contact")[0]
    assert contact_rect["top"] < 900.0 and contact_rect["bottom"] > 0.0


def test_f6_boundary_work_all_six_images_loaded(desktop_shared: Page) -> None:
    scroll_to_selector(desktop_shared, "#work", offset_px=20)
    imgs: list[dict[str, object]] = desktop_shared.evaluate(
        """() => Array.from(document.querySelectorAll('#work .work-image img')).map(img => ({
            src: img.getAttribute('src') || '',
            complete: img.complete,
            naturalWidth: img.naturalWidth,
        }))"""
    )
    assert len(imgs) == 6, f"Expected 6 work images, found {len(imgs)}"
    broken = [i for i in imgs if not i["complete"] or int(i["naturalWidth"]) <= 0]
    assert not broken, f"Broken work images: {broken}"


def test_f6_boundary_whatido_card_interaction_under_parallax(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    scroll_to_selector(desktop_shared, ".whatIDO", offset_px=100)
    desktop_shared.locator(".what-content").first.hover()
    desktop_shared.wait_for_timeout(200)
    h2_rect = get_bounding_rects(desktop_shared, ".what-box h2")[0]
    card_rects = get_bounding_rects(desktop_shared, ".what-content")
    assert len(card_rects) == 2
    assert_rects_non_overlapping(h2_rect, card_rects[0], label="desktop what h2 vs card0")

    scroll_to_selector(mobile_shared, ".whatIDO", offset_px=40)
    mobile_shared.locator(".what-content").first.tap()
    mobile_shared.wait_for_timeout(200)
    m_cards = get_bounding_rects(mobile_shared, ".what-content")
    assert len(m_cards) == 2
    assert_rects_non_overlapping(m_cards[0], m_cards[1], label="mobile what card0 vs card1")


def test_f6_boundary_career_all_three_entries_visible(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    for label, page in (("desktop", desktop_shared), ("mobile", mobile_shared)):
        scroll_to_selector(page, ".career-section", offset_px=80)
        ops: list[float] = page.evaluate(
            """() => Array.from(document.querySelectorAll('.career-info-box'))
                .map(el => parseFloat(getComputedStyle(el).opacity))"""
        )
        assert len(ops) == 3 and all(op >= 0.9 for op in ops), (
            f"{label}: expected all 3 career cards visible, got {ops}"
        )


def test_f6_boundary_fixed_resume_unobstructed_at_all_sections(
    desktop_shared: Page,
) -> None:
    for sel in ("#landingDiv", "#about", ".whatIDO", ".career-section", "#work", "#contact"):
        scroll_to_selector(desktop_shared, sel, offset_px=40)
        _assert_resume_reachable(desktop_shared, 1440, 900)


# =============================================================================
# F7 Boundaries (5 tests)
# =============================================================================


def test_f7_boundary_viewport_matrix_zero_overflow(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    # Desktop / tablet widths
    desktop_page, d_trackers = fresh_page_factory(width=1920, height=1080)
    for vw, vh in ((1920, 1080), (1440, 900), (1280, 720), (1024, 768), (768, 1024)):
        desktop_page.set_viewport_size({"width": vw, "height": vh})
        desktop_page.wait_for_timeout(300)
        for frac in (0.0, 0.5, 1.0):
            scroll_to_fraction(desktop_page, frac)
            assert_no_horizontal_overflow(desktop_page, f"{vw}x{vh} frac={frac}")
    assert d_trackers.page_errors == []

    # Touch mobile widths
    mobile_page, m_trackers = fresh_page_factory(
        width=390, height=844, has_touch=True, is_mobile=True
    )
    for vw, vh in ((390, 844), (360, 740)):
        mobile_page.set_viewport_size({"width": vw, "height": vh})
        mobile_page.wait_for_timeout(300)
        for frac in (0.0, 0.5, 1.0):
            scroll_to_fraction(mobile_page, frac)
            assert_no_horizontal_overflow(mobile_page, f"{vw}x{vh} frac={frac}")
    assert m_trackers.page_errors == []


def test_f7_boundary_narrow_mobile_360x740_no_overlap(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=360, height=740, has_touch=True, is_mobile=True)
    assert_rects_non_overlapping(
        get_bounding_rects(page, ".landing-intro")[0],
        get_bounding_rects(page, ".landing-info")[0],
        label="360x740 landing",
    )
    scroll_to_selector(page, ".career-section", offset_px=40)
    c_in = get_bounding_rects(page, ".career-info-box .career-info-in")
    c_p = get_bounding_rects(page, ".career-info-box > p")
    for idx, (r_in, r_p) in enumerate(zip(c_in, c_p)):
        assert_rects_non_overlapping(r_in, r_p, label=f"360x740 career[{idx}]")
    scroll_to_selector(page, "#contact", offset_px=20)
    c_boxes = get_bounding_rects(page, ".contact-box")
    for i in range(len(c_boxes) - 1):
        assert_rects_non_overlapping(
            c_boxes[i], c_boxes[i + 1], label=f"360x740 contact {i} vs {i+1}"
        )


def test_f7_boundary_tablet_768x1024_layout(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(
        width=768, height=1024, has_touch=True, is_mobile=True
    )
    for sel in (".whatIDO", ".career-section", "#work", "#contact"):
        scroll_to_selector(page, sel, offset_px=40)
        assert_no_horizontal_overflow(page, f"768x1024 {sel}")
    c_boxes = get_bounding_rects(page, ".contact-box")
    for i in range(len(c_boxes) - 1):
        assert_rects_non_overlapping(
            c_boxes[i], c_boxes[i + 1], label=f"768x1024 contact {i} vs {i+1}"
        )
    assert trackers.page_errors == []


def test_f7_boundary_resize_desktop_to_mobile_and_back(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    assert page.locator(".techstack").count() == 1
    scroll_to_fraction(page, 0.40)
    assert_no_horizontal_overflow(page, "resize step1 1440")

    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(450)
    assert page.locator(".techstack").count() == 0
    scroll_to_fraction(page, 0.60)
    assert_no_horizontal_overflow(page, "resize step2 390")

    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(450)
    assert page.locator(".techstack").count() == 1
    assert_no_horizontal_overflow(page, "resize step3 1440")
    assert trackers.page_errors == []
    assert trackers.console_errors == []


def test_f7_boundary_repeated_anchor_clicks_idempotent(desktop_shared: Page) -> None:
    sequence = [
        ("#about", 0.65),
        ("#contact", 0.85),
        ("#work", 0.65),
        ("#about", 0.65),
    ]
    for href, max_frac in sequence:
        desktop_shared.locator(f'.header a[href="{href}"]').click()
        desktop_shared.wait_for_timeout(1200)
        rect = get_bounding_rects(desktop_shared, href)[0]
        assert -250.0 <= rect["top"] <= 900 * max_frac, (
            f"Anchor sequence failed at {href}: rect={rect}"
        )


# =============================================================================
# F8 Boundaries (6 tests)
# =============================================================================


def test_f8_boundary_scroll_hover_nav_zero_errors(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    page.locator("a.resume-button").hover()
    page.locator('.header a[href="#work"]').click()
    page.wait_for_timeout(1200)
    page.locator(".work-image-in").first.hover()
    scroll_to_fraction(page, 1.0)
    assert trackers.page_errors == [], f"Page errors: {trackers.page_errors}"
    assert trackers.console_errors == [], f"Console errors: {trackers.console_errors}"


def test_f8_boundary_mobile_touch_whatido_cards_zero_errors(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(
        width=390, height=844, has_touch=True, is_mobile=True
    )
    scroll_to_selector(page, ".whatIDO", offset_px=40)
    cards = page.locator(".what-content")
    for idx in range(cards.count()):
        cards.nth(idx).tap()
        page.wait_for_timeout(150)
    scroll_to_fraction(page, 1.0)
    assert trackers.page_errors == [], f"Page errors: {trackers.page_errors}"
    assert trackers.console_errors == [], f"Console errors: {trackers.console_errors}"


def test_f8_boundary_keyboard_tab_reaches_nav_and_resume(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=1440, height=900)
    seen_targets: set[str] = set()
    for _ in range(30):
        page.keyboard.press("Tab")
        active = page.evaluate(
            """() => {
                const el = document.activeElement;
                if (!el) return '';
                return el.getAttribute('href') || el.className || el.tagName;
            }"""
        )
        seen_targets.add(str(active))
        if (
            "#about" in seen_targets
            and "#work" in seen_targets
            and "#contact" in seen_targets
            and any("Alan_Dsouza_Resume.pdf" in s or "resume-button" in s for s in seen_targets)
        ):
            break

    assert "#about" in seen_targets, f"Tab missed #about: {seen_targets}"
    assert "#work" in seen_targets, f"Tab missed #work: {seen_targets}"
    assert "#contact" in seen_targets, f"Tab missed #contact: {seen_targets}"
    assert any(
        "Alan_Dsouza_Resume.pdf" in s or "resume-button" in s for s in seen_targets
    ), f"Tab missed .resume-button: {seen_targets}"


def test_f8_boundary_webgl_canvas_healthy(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    scroll_to_selector(page, ".techstack", offset_px=100)
    canvases: list[dict[str, float]] = page.evaluate(
        """() => Array.from(document.querySelectorAll('canvas')).map(c => {
            const r = c.getBoundingClientRect();
            return { width: r.width, height: r.height };
        })"""
    )
    assert len(canvases) >= 1, "Expected at least 1 WebGL canvas on desktop"
    assert all(c["width"] > 0 and c["height"] > 0 for c in canvases), f"Zero-size canvas: {canvases}"
    assert trackers.page_errors == []


def test_f8_boundary_document_metadata(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=1440, height=900, wait_ready=False)
    wait_for_app_ready(page)
    meta = page.evaluate(
        """() => ({
            lang: document.documentElement.getAttribute('lang'),
            title: document.title,
            viewport: document.querySelector('meta[name="viewport"]')?.getAttribute('content') || '',
        })"""
    )
    assert meta["lang"] == "en"
    assert "Alan Dsouza" in str(meta["title"])
    assert "width=device-width" in str(meta["viewport"])


def test_f8_boundary_favicon_404_hygiene(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    _, trackers = fresh_page_factory(width=1440, height=900)
    favicon_http_errors = [
        err for err in trackers.http_errors if "favicon" in str(err["url"]).lower()
    ]
    favicon_console_errors = [
        err
        for err in trackers.console_errors
        if "favicon" in err["url"].lower() or "favicon" in err["text"].lower()
    ]
    assert favicon_http_errors == [], f"Favicon returned HTTP >= 400: {favicon_http_errors}"
    assert favicon_console_errors == [], (
        f"Favicon produced console errors: {favicon_console_errors}"
    )
