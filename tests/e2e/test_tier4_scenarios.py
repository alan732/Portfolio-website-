"""Tier 4: Real-World End-User Application Scenarios (5 scenarios from TEST_INFRA.md)."""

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
from .pdf_utils import count_pdf_pages, extract_pdf_text, is_valid_pdf_bytes


def _verify_downloaded_resume(raw: bytes) -> None:
    assert is_valid_pdf_bytes(raw)
    assert 1 <= count_pdf_pages(raw) <= 2
    text = extract_pdf_text(raw)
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
        "Founder & Digital Marketing Strategist",
        "Jan 2026",
        "Present",
        "Inferno Partners",
        "iGaming Marketing & Social Media Specialist",
        "Feb",
        "Aug 2026",
        "Patterns LLC",
        "E-Commerce Executive & Social Media Specialist",
        "Aug 2025",
        "Parul University, Vadodara",
        "Integrated BBA",
        "DBA",
        "Jul 2026",
        "2031",
        "Don Bosco High School",
        "2023",
        "2025",
    ):
        assert token in text, f"Missing expected resume token: {token!r}"


def test_scenario_1_desktop_recruiter_full_walkthrough_and_resume_download(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    """Scenario 1 (1440x900): Full portfolio walkthrough + parallax + resume download."""
    page, trackers = fresh_page_factory(width=1440, height=900)
    layer_samples: list[list[float]] = []

    for frac in (0.0, 0.25, 0.50, 0.75, 1.0):
        scroll_to_fraction(page, frac)
        assert_no_horizontal_overflow(page, f"scenario1 frac={frac}")
        layer_samples.append(
            [y for _, y in get_transform_xy(page, "[data-parallax-layer]")]
        )

    deltas = [b - a for a, b in zip(layer_samples[0], layer_samples[2])]
    assert max(deltas) - min(deltas) >= 8.0, f"Insufficient desktop parallax spread: {deltas}"

    for sel in ("#about", ".whatIDO", ".career-section", "#work", ".techstack", "#contact"):
        assert page.locator(sel).count() == 1

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "scenario1_resume.pdf"
    dl_info.value.save_as(saved)
    _verify_downloaded_resume(saved.read_bytes())

    assert trackers.page_errors == []
    assert trackers.console_errors == []


def test_scenario_2_mobile_recruiter_navigation_and_resume_download(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    """Scenario 2 (390x844): Mobile nav, stacked non-overlap reading, parallax, download."""
    page, trackers = fresh_page_factory(
        width=390, height=844, has_touch=True, is_mobile=True
    )
    assert page.locator(".techstack").count() == 0

    y0 = [y for _, y in get_transform_xy(page, "[data-parallax-layer]")]
    page.locator('.header a[href="#about"]').click()
    page.wait_for_timeout(1100)

    for sel in (".whatIDO", ".career-section", "#work", "#contact"):
        scroll_to_selector(page, sel, offset_px=30)
        assert_no_horizontal_overflow(page, f"scenario2 {sel}")

    y_deep = [y for _, y in get_transform_xy(page, "[data-parallax-layer]")]
    deltas = [b - a for a, b in zip(y0, y_deep)]
    assert max(deltas) - min(deltas) >= 4.0

    c_boxes = get_bounding_rects(page, ".contact-box")
    for i in range(len(c_boxes) - 1):
        assert_rects_non_overlapping(c_boxes[i], c_boxes[i + 1], label="scenario2 contact")

    resume_rect = get_bounding_rects(page, "a.resume-button")[0]
    assert resume_rect["width"] >= 44.0 and resume_rect["height"] >= 44.0

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").tap()
    saved = tmp_path / "scenario2_resume.pdf"
    dl_info.value.save_as(saved)
    _verify_downloaded_resume(saved.read_bytes())

    assert trackers.page_errors == []
    assert trackers.console_errors == []


def test_scenario_3_hiring_manager_work_gallery_and_contact_resume_flow(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    """Scenario 3 (1440x900): Work horizontal gallery scrub -> Contact -> Resume download."""
    page, trackers = fresh_page_factory(width=1440, height=900)
    page.locator('.header a[href="#work"]').click()
    page.wait_for_timeout(1200)

    work_top = scroll_to_selector(page, "#work", offset_px=-200)
    work_m42 = get_transform_xy(page, "#work.work-section")[0][1]
    assert abs(work_m42) <= 1.0

    page.evaluate(
        """(y) => {
            const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
            window.scrollTo({ top: Math.min(maxScroll, y), left: 0, behavior: 'instant' });
        }""",
        work_top + 450,
    )
    page.wait_for_timeout(450)
    assert get_transform_xy(page, ".work-flex")[0][0] < -40.0

    imgs = page.evaluate(
        """() => Array.from(document.querySelectorAll('#work .work-image img')).map(i => ({
            complete: i.complete, width: i.naturalWidth
        }))"""
    )
    assert len(imgs) == 6 and all(i["complete"] and i["width"] > 0 for i in imgs)

    page.locator('.header a[href="#contact"]').click()
    page.wait_for_timeout(1200)
    assert "adsouza978@gmail.com" in page.locator("#contact").inner_text()

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "scenario3_resume.pdf"
    dl_info.value.save_as(saved)
    _verify_downloaded_resume(saved.read_bytes())
    assert trackers.page_errors == []


def test_scenario_4_multi_viewport_resize_session(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    """Scenario 4: 1440x900 -> 390x844 -> 1440x900 resize resilience."""
    page, trackers = fresh_page_factory(width=1440, height=900)
    initial_split_count = page.locator(".about-me p.para .split-line").count()
    assert page.locator(".techstack").count() == 1
    scroll_to_fraction(page, 0.35)
    assert_no_horizontal_overflow(page, "scenario4 initial 1440")

    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(450)
    assert page.locator(".techstack").count() == 0
    scroll_to_fraction(page, 0.55)
    assert_no_horizontal_overflow(page, "scenario4 mobile 390")

    page.set_viewport_size({"width": 1440, "height": 900})
    page.wait_for_timeout(450)
    assert page.locator(".techstack").count() == 1
    assert_no_horizontal_overflow(page, "scenario4 restored 1440")
    after_split_count = page.locator(".about-me p.para .split-line").count()
    assert after_split_count <= initial_split_count + 2

    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "scenario4_resume.pdf"
    dl_info.value.save_as(saved)
    _verify_downloaded_resume(saved.read_bytes())
    assert trackers.page_errors == []
    assert trackers.console_errors == []


def test_scenario_5_accessibility_and_local_asset_delivery_hygiene(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
    base_url: str,
    tmp_path: Path,
) -> None:
    """Scenario 5: Keyboard Tab+Enter download & zero broken local/telemetry requests."""
    page, trackers = fresh_page_factory(width=1440, height=900)

    reached_resume = False
    for _ in range(35):
        page.keyboard.press("Tab")
        is_resume = page.evaluate(
            "() => document.activeElement === document.querySelector('a.resume-button')"
        )
        if is_resume:
            reached_resume = True
            break
    assert reached_resume, "Keyboard Tab did not reach a.resume-button"

    with page.expect_download(timeout=15000) as dl_info:
        page.keyboard.press("Enter")
    saved = tmp_path / "scenario5_resume.pdf"
    dl_info.value.save_as(saved)
    _verify_downloaded_resume(saved.read_bytes())

    local_http_errors = [
        err for err in trackers.http_errors if str(err["url"]).startswith(base_url)
    ]
    local_failed = [
        req for req in trackers.failed_requests if req["url"].startswith(base_url)
    ]
    blocked_analytics = [
        url
        for url in trackers.all_requests
        if any(
            tok in url.lower()
            for tok in ("vercel", "google-analytics", "googletagmanager", "mixpanel")
        )
    ]
    assert local_http_errors == [], f"Local HTTP errors: {local_http_errors}"
    assert local_failed == [], f"Local failed requests: {local_failed}"
    assert blocked_analytics == [], f"Unexpected telemetry requests: {blocked_analytics}"
    assert trackers.page_errors == []
