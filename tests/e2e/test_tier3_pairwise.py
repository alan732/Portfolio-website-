"""Tier 3: Pairwise Cross-Feature Interaction Tests (9 tests covering F1–F8)."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from playwright.sync_api import Page

from .conftest import (
    PageTrackers,
    assert_no_horizontal_overflow,
    assert_rects_non_overlapping,
    get_bounding_rects,
    get_transform_xy,
    scroll_to_fraction,
    scroll_to_selector,
)
from .pdf_utils import extract_pdf_text, is_valid_pdf_bytes


def _assert_r2_complete(text: str) -> None:
    for token in (
        "Alan Dsouza",
        "Social Media Manager",
        "Content Growth Expert",
        "Vadodara, Gujarat, India",
        "Open to Global Remote",
        "adsouza978@gmail.com",
        "+91 9664767599",
        "www.linkedin.com/in/alan-dsouza-554146282",
        "Sociallane",
        "Inferno Partners",
        "Patterns LLC",
        "Parul University, Vadodara",
        "Don Bosco High School",
    ):
        assert token in text, f"Missing R2 token in downloaded PDF: {token!r}"


def test_pairwise_f2_f3_f4_mid_scroll_backdrop_vs_resume_click_desktop(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    scroll_to_fraction(page, 0.60)
    backdrop_pe = page.evaluate(
        "() => getComputedStyle(document.querySelector('.parallax-backdrop')).pointerEvents"
    )
    assert backdrop_pe == "none"

    hit_ok = page.evaluate(
        """() => {
            const btn = document.querySelector('a.resume-button');
            const r = btn.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return !!hit && (hit === btn || btn.contains(hit));
        }"""
    )
    assert hit_ok

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "pairwise_f2_f3_f4.pdf"
    dl_info.value.save_as(saved)
    assert is_valid_pdf_bytes(saved.read_bytes())
    assert trackers.page_errors == []


def test_pairwise_f1_f2_f5_mobile_parallax_then_resume_download(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(
        width=390, height=844, has_touch=True, is_mobile=True
    )
    y0 = [y for _, y in get_transform_xy(page, "[data-parallax-layer]")]
    scroll_to_fraction(page, 0.35)
    scroll_to_fraction(page, 0.70)
    y70 = [y for _, y in get_transform_xy(page, "[data-parallax-layer]")]
    deltas = [b - a for a, b in zip(y0, y70)]
    assert max(deltas) - min(deltas) >= 4.0

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").tap()
    saved = tmp_path / "pairwise_mobile_r2.pdf"
    dl_info.value.save_as(saved)
    raw = saved.read_bytes()
    assert is_valid_pdf_bytes(raw)
    _assert_r2_complete(extract_pdf_text(raw))
    assert trackers.page_errors == []


def test_pairwise_f3_f6_f7_pinned_work_gallery_vs_fixed_resume_and_overflow(
    desktop_shared: Page,
) -> None:
    scroll_to_selector(desktop_shared, "#work", offset_px=-250)
    work_m42 = get_transform_xy(desktop_shared, "#work.work-section")[0][1]
    flex_x = get_transform_xy(desktop_shared, ".work-flex")[0][0]
    assert abs(work_m42) <= 1.0
    assert flex_x < -40.0

    resume_rect = get_bounding_rects(desktop_shared, "a.resume-button")[0]
    assert 0 <= resume_rect["left"] and resume_rect["right"] <= 1440
    assert 0 <= resume_rect["top"] and resume_rect["bottom"] <= 900
    hit_ok = desktop_shared.evaluate(
        """() => {
            const btn = document.querySelector('a.resume-button');
            const r = btn.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return !!hit && (hit === btn || btn.contains(hit));
        }"""
    )
    assert hit_ok
    assert_no_horizontal_overflow(desktop_shared, "pairwise pinned work")


def test_pairwise_f2_f7_f8_resize_roundtrip_anchor_and_download(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    for width, height in ((390, 844), (1440, 900)):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(400)

    page.locator('.header a[href="#contact"]').click()
    page.wait_for_timeout(1200)
    contact_top = get_bounding_rects(page, "#contact")[0]["top"]
    assert contact_top < 900 * 0.85

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "pairwise_resize_dl.pdf"
    dl_info.value.save_as(saved)
    assert is_valid_pdf_bytes(saved.read_bytes())
    assert trackers.page_errors == []
    assert trackers.console_errors == []


def test_pairwise_f4_f5_backdrop_vs_foreground_parallax_rates(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    for label, page, min_spread in (
        ("desktop", desktop_shared, 8.0),
        ("mobile", mobile_shared, 4.0),
    ):
        bd_0 = [
            y
            for _, y in get_transform_xy(
                page, ".parallax-grid, .parallax-orb--1, .parallax-orb--2, .parallax-orb--3"
            )
        ]
        fg_0 = [y for _, y in get_transform_xy(page, "[data-parallax-layer]")]
        scroll_to_fraction(page, 0.55)
        bd_55 = [
            y
            for _, y in get_transform_xy(
                page, ".parallax-grid, .parallax-orb--1, .parallax-orb--2, .parallax-orb--3"
            )
        ]
        fg_55 = [y for _, y in get_transform_xy(page, "[data-parallax-layer]")]

        combined = [b - a for a, b in zip(bd_0 + fg_0, bd_55 + fg_55)]
        assert max(combined) - min(combined) >= min_spread, (
            f"{label}: backdrop+foreground parallax spread too small: {combined}"
        )


def test_pairwise_f4_f7_backdrop_zero_overflow_across_resize_and_narrow_mobile(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, _ = fresh_page_factory(width=1440, height=900)
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(350)
    for frac in (0.0, 0.5, 1.0):
        scroll_to_fraction(page, frac)
        assert_no_horizontal_overflow(page, f"f4xf7 resize 390 frac={frac}")

    narrow, _ = fresh_page_factory(width=360, height=740, has_touch=True, is_mobile=True)
    for frac in (0.0, 0.5, 1.0):
        scroll_to_fraction(narrow, frac)
        assert_no_horizontal_overflow(narrow, f"f4xf7 narrow 360 frac={frac}")


def test_pairwise_f5_f6_controller_preserves_splittext_and_pinned_work(
    desktop_shared: Page,
) -> None:
    scroll_to_selector(desktop_shared, "#about", offset_px=100)
    para_op = desktop_shared.evaluate(
        "() => parseFloat(getComputedStyle(document.querySelector('.about-me p.para')).opacity)"
    )
    assert para_op > 0.9

    scroll_to_selector(desktop_shared, "#work", offset_px=-220)
    work_m42 = get_transform_xy(desktop_shared, "#work.work-section")[0][1]
    assert abs(work_m42) <= 1.0


def test_pairwise_f6_f7_anchor_jump_to_work_no_section_overlap(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    for label, page, vh in (("desktop", desktop_shared, 900), ("mobile", mobile_shared, 844)):
        page.locator('.header a[href="#work"]').click()
        page.wait_for_timeout(1200)
        work_rect = get_bounding_rects(page, "#work")[0]
        assert -250.0 <= work_rect["top"] <= vh * 0.65, f"{label} #work top={work_rect}"
        assert_no_horizontal_overflow(page, f"f6xf7 {label}")
        if label == "mobile":
            career_rect = get_bounding_rects(page, ".career-section")[0]
            contact_rect = get_bounding_rects(page, "#contact")[0]
            assert_rects_non_overlapping(career_rect, work_rect, label="mobile career vs work")
            assert_rects_non_overlapping(work_rect, contact_rect, label="mobile work vs contact")


def test_pairwise_f3_f4_f5_deep_scroll_reversal_preserves_resume_reachability(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    for label, vw, vh, touch in (
        ("desktop", 1440, 900, False),
        ("mobile", 390, 844, True),
    ):
        page, _ = fresh_page_factory(
            width=vw, height=vh, has_touch=touch, is_mobile=touch
        )
        scroll_to_fraction(page, 0.75)
        scroll_to_fraction(page, 0.25)

        rect = get_bounding_rects(page, "a.resume-button")[0]
        assert 0 <= rect["left"] and rect["right"] <= vw
        assert 0 <= rect["top"] and rect["bottom"] <= vh
        hit_ok = page.evaluate(
            """() => {
                const btn = document.querySelector('a.resume-button');
                const r = btn.getBoundingClientRect();
                const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return !!hit && (hit === btn || btn.contains(hit));
            }"""
        )
        assert hit_ok, f"{label}: resume obstructed after scroll reversal"

        with page.expect_download(timeout=15000) as dl_info:
            if touch:
                page.locator("a.resume-button").tap()
            else:
                page.locator("a.resume-button").click()
        saved = tmp_path / f"reversal_{label}.pdf"
        dl_info.value.save_as(saved)
        assert is_valid_pdf_bytes(saved.read_bytes())
