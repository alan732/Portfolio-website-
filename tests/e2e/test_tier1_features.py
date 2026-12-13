"""Tier 1: Feature Coverage Tests (46 tests across Features F1–F8)."""

from __future__ import annotations

import re
import urllib.request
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
from .pdf_utils import extract_pdf_lines, extract_pdf_text, is_valid_pdf_bytes


def _fetch_resume_pdf(base_url: str) -> tuple[int, str, bytes]:
    with urllib.request.urlopen(f"{base_url}/Alan_Dsouza_Resume.pdf", timeout=10) as resp:
        return int(resp.status), str(resp.headers.get("Content-Type", "")), resp.read()


def _assert_all_r2_fields(text: str) -> None:
    required_fragments = [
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
    ]
    missing = [frag for frag in required_fragments if frag not in text]
    assert not missing, f"Extracted PDF text is missing required R2 fields: {missing}"


# =============================================================================
# F1: Generated PDF Resume (6 tests)
# =============================================================================


def test_f1_pdf_asset_served_http_200_and_valid_header(base_url: str) -> None:
    status, content_type, raw = _fetch_resume_pdf(base_url)
    assert status == 200
    assert "pdf" in content_type.lower() or raw.startswith(b"%PDF-")
    assert 1024 <= len(raw) <= 5_000_000, f"Unexpected PDF byte size: {len(raw)}"
    assert is_valid_pdf_bytes(raw), "Downloaded bytes failed PDF header/EOF/endobj check"


def test_f1_pdf_contains_name_and_headline_roles(base_url: str) -> None:
    _, _, raw = _fetch_resume_pdf(base_url)
    text = extract_pdf_text(raw)
    assert "Alan Dsouza" in text
    assert "Social Media Manager" in text
    assert "Content Growth Expert" in text


def test_f1_pdf_contains_location_and_contact_details(base_url: str) -> None:
    _, _, raw = _fetch_resume_pdf(base_url)
    text = extract_pdf_text(raw)
    for token in (
        "Vadodara, Gujarat, India",
        "Open to Global Remote",
        "adsouza978@gmail.com",
        "+91 9664767599",
        "www.linkedin.com/in/alan-dsouza-554146282",
    ):
        assert token in text, f"Missing contact/location token: {token!r}"


def test_f1_pdf_contains_all_three_experience_entries(base_url: str) -> None:
    _, _, raw = _fetch_resume_pdf(base_url)
    text = extract_pdf_text(raw)
    for token in (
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
    ):
        assert token in text, f"Missing experience token: {token!r}"


def test_f1_pdf_contains_both_education_entries(base_url: str) -> None:
    _, _, raw = _fetch_resume_pdf(base_url)
    text = extract_pdf_text(raw)
    for token in (
        "Parul University, Vadodara",
        "Integrated BBA",
        "DBA",
        "Jul 2026",
        "2031",
        "Don Bosco High School",
        "2023",
        "2025",
    ):
        assert token in text, f"Missing education token: {token!r}"


def test_f1_pdf_contains_core_skills_and_readable_structure(base_url: str) -> None:
    _, _, raw = _fetch_resume_pdf(base_url)
    lines = extract_pdf_lines(raw)
    text = extract_pdf_text(raw)
    words = text.split()
    assert len(lines) >= 10, f"Expected >= 10 extracted PDF lines, got {len(lines)}"
    assert len(words) >= 80, f"Expected >= 80 words in PDF resume, got {len(words)}"
    lower_text = text.lower()
    assert any(
        kw in lower_text
        for kw in ("social media", "content", "marketing", "e-commerce", "strategy")
    )


# =============================================================================
# F2: Wire RESUME Download Control (6 tests)
# =============================================================================


def test_f2_resume_button_dom_attributes(desktop_shared: Page) -> None:
    attrs = desktop_shared.evaluate(
        """() => {
            const btn = document.querySelector('a.resume-button');
            if (!btn) return null;
            return {
                tag: btn.tagName.toLowerCase(),
                href: btn.getAttribute('href'),
                download: btn.getAttribute('download'),
                text: (btn.textContent || '').trim(),
            };
        }"""
    )
    assert attrs is not None, "Expected a.resume-button element in DOM"
    assert attrs["tag"] == "a"
    assert attrs["href"] is not None and attrs["href"].endswith("/Alan_Dsouza_Resume.pdf")
    assert attrs["download"] == "Alan_Dsouza_Resume.pdf"
    assert "RESUME" in attrs["text"].upper()


def test_f2_resume_click_triggers_download_desktop(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    download = dl_info.value
    assert download.suggested_filename == "Alan_Dsouza_Resume.pdf"
    assert download.failure() is None
    saved = tmp_path / download.suggested_filename
    download.save_as(saved)
    assert saved.stat().st_size > 1024
    assert trackers.page_errors == []


def test_f2_downloaded_file_is_valid_resume_pdf(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, _ = fresh_page_factory(width=1440, height=900)
    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    saved = tmp_path / "downloaded_resume.pdf"
    dl_info.value.save_as(saved)
    raw = saved.read_bytes()
    assert is_valid_pdf_bytes(raw)
    _assert_all_r2_fields(extract_pdf_text(raw))


def test_f2_resume_click_preserves_spa_url_and_state(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
    base_url: str,
    tmp_path: Path,
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    before_url = page.url
    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").click()
    dl_info.value.save_as(tmp_path / "spa_check.pdf")
    assert page.url.rstrip("/") == before_url.rstrip("/") == base_url.rstrip("/")
    assert page.locator("main.main-active").count() == 1
    assert trackers.page_errors == []


def test_f2_resume_click_triggers_download_mobile(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], tmp_path: Path
) -> None:
    page, trackers = fresh_page_factory(
        width=390, height=844, has_touch=True, is_mobile=True
    )
    with page.expect_download(timeout=15000) as dl_info:
        page.locator("a.resume-button").tap()
    download = dl_info.value
    assert download.suggested_filename == "Alan_Dsouza_Resume.pdf"
    assert download.failure() is None
    saved = tmp_path / "mobile_resume.pdf"
    download.save_as(saved)
    assert is_valid_pdf_bytes(saved.read_bytes())
    assert trackers.page_errors == []


def test_f2_resume_icon_and_hover_links_rendered(desktop_shared: Page) -> None:
    info = desktop_shared.evaluate(
        """() => {
            const btn = document.querySelector('a.resume-button');
            const svg = document.querySelector('a.resume-button span svg');
            if (!btn || !svg) return null;
            const bRect = btn.getBoundingClientRect();
            const sRect = svg.getBoundingClientRect();
            const socialCount = document.querySelectorAll('.social-icons a').length;
            return {
                text: (btn.textContent || '').trim(),
                bWidth: bRect.width,
                bHeight: bRect.height,
                sWidth: sRect.width,
                sHeight: sRect.height,
                socialCount,
            };
        }"""
    )
    assert info is not None, "Expected a.resume-button and child span svg"
    assert "RESUME" in info["text"].upper()
    assert info["bWidth"] > 0 and info["bHeight"] > 0
    assert info["sWidth"] > 0 and info["sHeight"] > 0
    assert info["socialCount"] >= 2


# =============================================================================
# F3: RESUME Button Desktop/Mobile Reachability (6 tests)
# =============================================================================


def _check_hit_test_resume(page: Page) -> tuple[bool, str]:
    result: list[object] = page.evaluate(
        """() => {
            const btn = document.querySelector('a.resume-button');
            if (!btn) return [false, 'missing a.resume-button'];
            const r = btn.getBoundingClientRect();
            const cx = r.left + r.width / 2;
            const cy = r.top + r.height / 2;
            const hit = document.elementFromPoint(cx, cy);
            const ok = !!hit && (hit === btn || btn.contains(hit));
            const desc = hit ? `${hit.tagName}.${hit.className}` : 'null';
            return [ok, desc];
        }"""
    )
    return bool(result[0]), str(result[1])


def test_f3_desktop_visible_and_inside_viewport(desktop_shared: Page) -> None:
    rects = get_bounding_rects(desktop_shared, "a.resume-button")
    assert len(rects) == 1
    rect = rects[0]
    assert rect["width"] > 0 and rect["height"] > 0
    assert rect["left"] >= 0 and rect["top"] >= 0
    assert rect["right"] <= 1440 and rect["bottom"] <= 900
    opacity = desktop_shared.evaluate(
        "() => parseFloat(getComputedStyle(document.querySelector('a.resume-button')).opacity)"
    )
    assert opacity >= 0.99


def test_f3_mobile_visible_and_inside_viewport(mobile_shared: Page) -> None:
    rects = get_bounding_rects(mobile_shared, "a.resume-button")
    assert len(rects) == 1
    rect = rects[0]
    assert rect["width"] > 0 and rect["height"] > 0
    assert rect["left"] >= 0 and rect["top"] >= 0
    assert rect["right"] <= 390 and rect["bottom"] <= 844
    assert_no_horizontal_overflow(mobile_shared, "f3 mobile")


def test_f3_desktop_unobstructed_element_from_point(desktop_shared: Page) -> None:
    ok, hit_desc = _check_hit_test_resume(desktop_shared)
    assert ok, f"Desktop .resume-button obstructed at center by {hit_desc}"


def test_f3_mobile_unobstructed_element_from_point(mobile_shared: Page) -> None:
    ok, hit_desc = _check_hit_test_resume(mobile_shared)
    assert ok, f"Mobile .resume-button obstructed at center by {hit_desc}"


def test_f3_mobile_tap_target_at_least_44px(mobile_shared: Page) -> None:
    rect = get_bounding_rects(mobile_shared, "a.resume-button")[0]
    assert rect["width"] >= 44.0, f"Mobile tap width too small: {rect['width']}"
    assert rect["height"] >= 44.0, f"Mobile tap height too small: {rect['height']}"


def test_f3_z_index_above_backdrop_and_sections(desktop_shared: Page) -> None:
    z_info: dict[str, int] = desktop_shared.evaluate(
        """() => {
            const parseZ = (sel) => {
                const el = document.querySelector(sel);
                if (!el) return -1;
                const z = parseInt(getComputedStyle(el).zIndex, 10);
                return Number.isNaN(z) ? 0 : z;
            };
            return {
                icons: parseZ('.icons-section'),
                button: parseZ('a.resume-button'),
                backdrop: parseZ('.parallax-backdrop'),
                about: parseZ('.about-section'),
            };
        }"""
    )
    effective_z = max(z_info["icons"], z_info["button"])
    assert effective_z >= 120, (
        f"Expected max(zIndex(.icons-section), zIndex(.resume-button)) >= 120, got {z_info}"
    )
    assert effective_z > z_info["backdrop"], f"Resume z-index must exceed backdrop: {z_info}"
    assert effective_z > z_info["about"], f"Resume z-index must exceed sections: {z_info}"


# =============================================================================
# F4: Global Parallax Backdrop (5 tests)
# =============================================================================


def test_f4_backdrop_container_and_children_present_desktop(
    desktop_shared: Page,
) -> None:
    counts = desktop_shared.evaluate(
        """() => {
            const container = document.querySelector('#smooth-content > .container-main');
            if (!container) return null;
            return {
                backdrop: container.querySelectorAll('.parallax-backdrop').length,
                grid: container.querySelectorAll('.parallax-backdrop .parallax-grid').length,
                orb1: container.querySelectorAll('.parallax-backdrop .parallax-orb--1').length,
                orb2: container.querySelectorAll('.parallax-backdrop .parallax-orb--2').length,
                orb3: container.querySelectorAll('.parallax-backdrop .parallax-orb--3').length,
            };
        }"""
    )
    assert counts is not None, "#smooth-content > .container-main missing"
    for key, val in counts.items():
        assert val >= 1, f"Missing F4 backdrop element '{key}': {counts}"


def test_f4_backdrop_pointer_events_and_stacking(desktop_shared: Page) -> None:
    styles = desktop_shared.evaluate(
        """() => {
            const bd = document.querySelector('.parallax-backdrop');
            if (!bd) return null;
            const cs = getComputedStyle(bd);
            const zBackdrop = parseInt(cs.zIndex, 10) || 0;
            const zIcons = parseInt(getComputedStyle(document.querySelector('.icons-section')).zIndex, 10) || 0;
            const zHeader = parseInt(getComputedStyle(document.querySelector('.header')).zIndex, 10) || 0;
            return {
                pointerEvents: cs.pointerEvents,
                overflow: cs.overflow,
                overflowX: cs.overflowX,
                zBackdrop,
                zIcons,
                zHeader,
            };
        }"""
    )
    assert styles is not None
    assert styles["pointerEvents"] == "none"
    assert styles["overflowX"] in ("hidden", "clip") or styles["overflow"] in (
        "hidden",
        "clip",
    )
    assert styles["zBackdrop"] < styles["zIcons"]
    assert styles["zBackdrop"] < styles["zHeader"]


def test_f4_backdrop_grid_and_orbs_animate_on_scroll_desktop(
    desktop_shared: Page,
) -> None:
    selectors = [
        ".parallax-grid",
        ".parallax-orb--1",
        ".parallax-orb--2",
        ".parallax-orb--3",
    ]
    base = {s: get_transform_xy(desktop_shared, s)[0][1] for s in selectors}

    scroll_to_fraction(desktop_shared, 0.45)
    mid = {s: get_transform_xy(desktop_shared, s)[0][1] for s in selectors}

    scroll_to_fraction(desktop_shared, 0.80)
    deep = {s: get_transform_xy(desktop_shared, s)[0][1] for s in selectors}

    for s in selectors:
        max_delta = max(abs(mid[s] - base[s]), abs(deep[s] - base[s]))
        assert max_delta >= 5.0, (
            f"Backdrop layer {s} did not move >= 5px on scroll: "
            f"base={base[s]}, mid={mid[s]}, deep={deep[s]}"
        )


def test_f4_backdrop_orbs_move_at_distinct_rates(desktop_shared: Page) -> None:
    selectors = [
        ".parallax-grid",
        ".parallax-orb--1",
        ".parallax-orb--2",
        ".parallax-orb--3",
    ]
    base = {s: get_transform_xy(desktop_shared, s)[0][1] for s in selectors}
    scroll_to_fraction(desktop_shared, 0.50)
    mid = {s: get_transform_xy(desktop_shared, s)[0][1] for s in selectors}

    deltas = [mid[s] - base[s] for s in selectors]
    distinct_buckets = {round(d, 1) for d in deltas}
    assert len(distinct_buckets) >= 2, f"Expected >= 2 distinct backdrop rates, got {deltas}"
    assert max(deltas) - min(deltas) >= 5.0, f"Expected spread >= 5px, got {deltas}"


def test_f4_backdrop_present_and_non_overflowing_mobile(mobile_shared: Page) -> None:
    info = mobile_shared.evaluate(
        """() => {
            const bd = document.querySelector('.parallax-backdrop');
            if (!bd) return null;
            const cs = getComputedStyle(bd);
            const r = bd.getBoundingClientRect();
            return { pointerEvents: cs.pointerEvents, width: r.width };
        }"""
    )
    assert info is not None
    assert info["pointerEvents"] == "none"
    assert info["width"] <= 391.0
    for frac in (0.0, 0.50, 1.0):
        scroll_to_fraction(mobile_shared, frac)
        assert_no_horizontal_overflow(mobile_shared, f"f4 mobile frac={frac}")


# =============================================================================
# F5: Multi-Layer Parallax Controller (5 tests)
# =============================================================================


def test_f5_parallax_layers_discovered_desktop(desktop_shared: Page) -> None:
    attrs: list[str] = desktop_shared.evaluate(
        """() => Array.from(document.querySelectorAll('[data-parallax-layer]'))
            .map(el => el.getAttribute('data-parallax-layer') || '')"""
    )
    assert len(attrs) >= 6, f"Expected >= 6 [data-parallax-layer] elements, found {len(attrs)}"
    distinct = {a for a in attrs if a}
    assert len(distinct) >= 2, f"Expected >= 2 distinct layer attributes, found {distinct}"


def test_f5_distinct_layer_vertical_rates_desktop(desktop_shared: Page) -> None:
    def _sample() -> list[float]:
        return [y for _, y in get_transform_xy(desktop_shared, "[data-parallax-layer]")]

    y0 = _sample()
    scroll_to_fraction(desktop_shared, 0.30)
    y30 = _sample()
    scroll_to_fraction(desktop_shared, 0.60)
    y60 = _sample()

    deltas_60 = [b - a for a, b in zip(y0, y60)]
    deltas_30 = [b - a for a, b in zip(y0, y30)]
    buckets = {round(d, 1) for d in deltas_60}
    spread = max(deltas_60) - min(deltas_60)
    assert len(buckets) >= 2, f"Desktop layers lack distinct rates: 30%={deltas_30}, 60%={deltas_60}"
    assert spread >= 8.0, f"Expected desktop layer spread >= 8px, got {spread:.2f}"


def test_f5_distinct_layer_vertical_rates_mobile(mobile_shared: Page) -> None:
    def _sample() -> list[float]:
        return [y for _, y in get_transform_xy(mobile_shared, "[data-parallax-layer]")]

    y0 = _sample()
    scroll_to_fraction(mobile_shared, 0.35)
    y35 = _sample()
    scroll_to_fraction(mobile_shared, 0.70)
    y70 = _sample()

    deltas = [b - a for a, b in zip(y0, y70)]
    non_zero = [abs(d) for d in deltas if abs(d) >= 2.0]
    spread = max(deltas) - min(deltas)
    assert non_zero, f"No mobile parallax layer moved >= 2px: 35%={y35}, deltas={deltas}"
    assert spread >= 4.0, f"Expected mobile layer spread >= 4px, got {spread:.2f}"


def test_f5_parallax_does_not_mutate_fixed_chrome_ancestors(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    for label, page in (("desktop", desktop_shared), ("mobile", mobile_shared)):
        for frac in (0.0, 0.50):
            scroll_to_fraction(page, frac)
            styles = page.evaluate(
                """() => {
                    const read = (sel) => {
                        const el = document.querySelector(sel);
                        if (!el) return null;
                        const cs = getComputedStyle(el);
                        return {
                            transform: cs.transform,
                            filter: cs.filter,
                            perspective: cs.perspective,
                            willChange: cs.willChange,
                        };
                    };
                    return { mainBody: read('main.main-body'), containerMain: read('.container-main') };
                }"""
            )
            for name, cs in styles.items():
                assert cs is not None, f"{label} missing {name}"
                assert cs["transform"] == "none", f"{label} {name} mutated transform: {cs}"
                assert cs["filter"] == "none", f"{label} {name} mutated filter: {cs}"
                assert cs["perspective"] == "none", f"{label} {name} mutated perspective: {cs}"


def test_f5_techstack_desktop_only_guard(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    assert desktop_shared.locator(".techstack").count() == 1
    assert desktop_shared.locator(".techstack canvas.tech-canvas").count() == 1
    assert mobile_shared.locator(".techstack").count() == 0
    assert mobile_shared.locator("canvas.tech-canvas").count() == 0


# =============================================================================
# F6: Section Parallax Layer Hooks (6 tests)
# =============================================================================


def test_f6_landing_section_layers_move_on_scroll(desktop_shared: Page) -> None:
    landing_layers = ".landing-section [data-parallax-layer]"
    count = desktop_shared.locator(landing_layers).count()
    assert count >= 1, "Expected at least 1 [data-parallax-layer] in .landing-section"

    intro_opacity = desktop_shared.evaluate(
        "() => parseFloat(getComputedStyle(document.querySelector('.landing-intro')).opacity)"
    )
    assert intro_opacity >= 0.9

    y0 = [y for _, y in get_transform_xy(desktop_shared, landing_layers)]
    scroll_to_fraction(desktop_shared, 0.15)
    y15 = [y for _, y in get_transform_xy(desktop_shared, landing_layers)]
    deltas = [abs(b - a) for a, b in zip(y0, y15)]
    assert max(deltas) >= 2.0, f"Landing parallax layers did not move on 0->15% scroll: {deltas}"


def test_f6_about_section_splittext_ancestry_preserved(desktop_shared: Page) -> None:
    ancestry = desktop_shared.evaluate(
        """() => {
            const para = document.querySelector('.about-me p.para');
            const title = document.querySelector('.about-me h3.title');
            if (!para || !title) return null;
            return {
                paraParent: para.parentElement?.className || '',
                paraGrandParent: para.parentElement?.parentElement?.className || '',
                titleParent: title.parentElement?.className || '',
                titleGrandParent: title.parentElement?.parentElement?.className || '',
            };
        }"""
    )
    assert ancestry is not None
    assert "about-me" in ancestry["paraParent"]
    assert "about-section" in ancestry["paraGrandParent"]
    assert "about-me" in ancestry["titleParent"]
    assert "about-section" in ancestry["titleGrandParent"]

    scroll_to_selector(desktop_shared, "#about", offset_px=120)
    vis = desktop_shared.evaluate(
        """() => ({
            titleOp: parseFloat(getComputedStyle(document.querySelector('.about-me h3.title')).opacity),
            paraOp: parseFloat(getComputedStyle(document.querySelector('.about-me p.para')).opacity),
        })"""
    )
    assert vis["titleOp"] > 0.9 and vis["paraOp"] > 0.9


def test_f6_whatido_and_career_parallax_hooks_animate(desktop_shared: Page) -> None:
    scroll_to_selector(desktop_shared, ".whatIDO", offset_px=120)
    what_display = desktop_shared.evaluate(
        "() => getComputedStyle(document.querySelector('.what-box-in')).display"
    )
    assert what_display == "flex", f"Expected .what-box-in display=flex, got {what_display}"
    assert desktop_shared.locator(".whatIDO [data-parallax-layer]").count() >= 1

    scroll_to_selector(desktop_shared, ".career-section", offset_px=120)
    assert desktop_shared.locator(".career-section [data-parallax-layer]").count() >= 1
    card_ops: list[float] = desktop_shared.evaluate(
        """() => Array.from(document.querySelectorAll('.career-info-box'))
            .map(el => parseFloat(getComputedStyle(el).opacity))"""
    )
    assert len(card_ops) == 3
    assert all(op > 0.9 for op in card_ops), f"Career cards not visible: {card_ops}"


def test_f6_work_pinned_no_vertical_drift_and_internal_parallax(
    desktop_shared: Page,
) -> None:
    work_top = scroll_to_selector(desktop_shared, "#work", offset_px=-200)
    rect_a = get_bounding_rects(desktop_shared, "#work.work-section")[0]
    work_m42_a = get_transform_xy(desktop_shared, "#work.work-section")[0][1]
    flex_x_a = get_transform_xy(desktop_shared, ".work-flex")[0][0]
    internal_a = get_transform_xy(
        desktop_shared, ".work-parallax-bg, .work-section h2, .work-image img"
    )

    # Advance further within pinned gallery range
    desktop_shared.evaluate(
        """(y) => {
            const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
            window.scrollTo({ top: Math.min(maxScroll, y), left: 0, behavior: 'instant' });
        }""",
        work_top + 450,
    )
    desktop_shared.wait_for_timeout(450)
    rect_b = get_bounding_rects(desktop_shared, "#work.work-section")[0]
    work_m42_b = get_transform_xy(desktop_shared, "#work.work-section")[0][1]
    flex_x_b = get_transform_xy(desktop_shared, ".work-flex")[0][0]
    internal_b = get_transform_xy(
        desktop_shared, ".work-parallax-bg, .work-section h2, .work-image img"
    )

    assert abs(work_m42_a) <= 1.0 and abs(work_m42_b) <= 1.0
    assert abs(rect_a["top"]) <= 2.5 and abs(rect_b["top"]) <= 2.5
    assert flex_x_b < -50.0 and flex_x_b < flex_x_a, (
        f"Expected .work-flex horizontal translation during pin: a={flex_x_a}, b={flex_x_b}"
    )
    assert len(internal_a) >= 2
    diffs = [
        max(abs(bx - ax), abs(by - ay))
        for (ax, ay), (bx, by) in zip(internal_a, internal_b)
    ]
    assert max(diffs) >= 1.5, f"Expected internal Work parallax motion, diffs={diffs}"


def test_f6_techstack_and_contact_parallax_hooks(desktop_shared: Page) -> None:
    scroll_to_selector(desktop_shared, ".techstack", offset_px=100)
    assert desktop_shared.locator(".techstack [data-parallax-layer]").count() >= 1

    scroll_to_selector(desktop_shared, "#contact", offset_px=0)
    assert desktop_shared.locator("#contact [data-parallax-layer]").count() >= 1
    contact_text = desktop_shared.locator("#contact").inner_text()
    for token in (
        "adsouza978@gmail.com",
        "+91 9664767599",
        "Vadodara, Gujarat, India",
    ):
        assert token in contact_text


def test_f6_section_hooks_active_on_mobile_without_clipping(
    mobile_shared: Page,
) -> None:
    for sel in ("#about", ".whatIDO", ".career-section", "#work", "#contact"):
        scroll_to_selector(mobile_shared, sel, offset_px=40)
        rect = get_bounding_rects(mobile_shared, sel)[0]
        assert rect["right"] <= 391.0, f"Section {sel} clipped right on mobile: {rect}"
        assert_no_horizontal_overflow(mobile_shared, f"f6 mobile {sel}")


# =============================================================================
# F7: Responsive & GSAP Stability Fixes (6 tests)
# =============================================================================


def test_f7_html_overflow_x_clip_and_zero_scroll_overflow(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    overflow_x = desktop_shared.evaluate(
        "() => getComputedStyle(document.documentElement).overflowX"
    )
    assert overflow_x in ("clip", "hidden"), f"Unexpected html overflow-x: {overflow_x}"

    for label, page in (("desktop", desktop_shared), ("mobile", mobile_shared)):
        for frac in (0.0, 0.25, 0.50, 0.75, 1.0):
            scroll_to_fraction(page, frac)
            assert_no_horizontal_overflow(page, f"f7 {label} frac={frac}")


def test_f7_anchor_navigation_desktop(desktop_shared: Page) -> None:
    for anchor_href in ("#about", "#work", "#contact"):
        desktop_shared.locator(f'.header a[href="{anchor_href}"]').click()
        desktop_shared.wait_for_timeout(1200)
        top = get_bounding_rects(desktop_shared, anchor_href)[0]["top"]
        assert -250.0 <= top <= 900 * 0.65, (
            f"Desktop anchor {anchor_href} did not scroll target into viewport: top={top}"
        )


def test_f7_anchor_navigation_mobile(mobile_shared: Page) -> None:
    for anchor_href in ("#about", "#work", "#contact"):
        mobile_shared.locator(f'.header a[href="{anchor_href}"]').click()
        mobile_shared.wait_for_timeout(1200)
        top = get_bounding_rects(mobile_shared, anchor_href)[0]["top"]
        assert -250.0 <= top <= 844 * 0.65, (
            f"Mobile anchor {anchor_href} did not scroll target into viewport: top={top}"
        )


def test_f7_mobile_stacked_blocks_no_overlap(mobile_shared: Page) -> None:
    # Landing
    intro_rect = get_bounding_rects(mobile_shared, ".landing-intro")[0]
    info_rect = get_bounding_rects(mobile_shared, ".landing-info")[0]
    assert_rects_non_overlapping(intro_rect, info_rect, label="landing intro vs info")

    # WhatIDo
    scroll_to_selector(mobile_shared, ".whatIDO", offset_px=40)
    what_boxes = get_bounding_rects(mobile_shared, ".what-box")
    assert len(what_boxes) == 2
    assert_rects_non_overlapping(what_boxes[0], what_boxes[1], label="what-box 0 vs 1")
    what_cards = get_bounding_rects(mobile_shared, ".what-content")
    assert len(what_cards) == 2
    assert_rects_non_overlapping(what_cards[0], what_cards[1], label="what-content 0 vs 1")

    # Career
    scroll_to_selector(mobile_shared, ".career-section", offset_px=40)
    career_boxes = get_bounding_rects(mobile_shared, ".career-info-box")
    assert len(career_boxes) == 3
    for i in range(len(career_boxes) - 1):
        assert_rects_non_overlapping(
            career_boxes[i], career_boxes[i + 1], label=f"career-box {i} vs {i+1}"
        )
    career_in = get_bounding_rects(mobile_shared, ".career-info-box .career-info-in")
    career_p = get_bounding_rects(mobile_shared, ".career-info-box > p")
    for idx, (r_in, r_p) in enumerate(zip(career_in, career_p)):
        assert_rects_non_overlapping(r_in, r_p, label=f"career[{idx}] in vs p")

    # Contact
    scroll_to_selector(mobile_shared, "#contact", offset_px=20)
    contact_boxes = get_bounding_rects(mobile_shared, ".contact-box")
    assert len(contact_boxes) == 3
    for i in range(len(contact_boxes) - 1):
        assert_rects_non_overlapping(
            contact_boxes[i], contact_boxes[i + 1], label=f"contact-box {i} vs {i+1}"
        )


def test_f7_mobile_work_boxes_contained_within_viewport(mobile_shared: Page) -> None:
    scroll_to_selector(mobile_shared, "#work", offset_px=20)
    boxes = get_bounding_rects(mobile_shared, ".work-box")
    assert len(boxes) == 6
    first_box = boxes[0]
    assert first_box["width"] <= 390.0, f"Mobile .work-box wider than viewport: {first_box}"
    assert first_box["left"] >= -1.0 and first_box["right"] <= 391.0
    assert_no_horizontal_overflow(mobile_shared, "f7 mobile work")


def test_f7_splittext_no_duplicate_refresh_listeners(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    initial_lines: int = page.locator(".about-me p.para .split-line").count()
    assert initial_lines >= 1

    for width in (1380, 1440, 1360, 1440):
        page.set_viewport_size({"width": width, "height": 900})
        page.wait_for_timeout(250)

    after_lines: int = page.locator(".about-me p.para .split-line").count()
    assert after_lines <= initial_lines + 2, (
        f"SplitText line wrappers multiplied across resize/refresh: "
        f"before={initial_lines}, after={after_lines}"
    )
    assert trackers.page_errors == []


# =============================================================================
# F8: Full E2E Verification & Delivery Hygiene (6 tests)
# =============================================================================


def test_f8_desktop_zero_pageerror_and_app_console_errors(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    for frac in (0.25, 0.50, 0.75, 1.0):
        scroll_to_fraction(page, frac)
    assert trackers.page_errors == [], f"Uncaught page errors: {trackers.page_errors}"
    assert trackers.console_errors == [], (
        f"Unexpected console.error entries: {trackers.console_errors}"
    )


def test_f8_mobile_zero_pageerror_and_app_console_errors(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(
        width=390, height=844, has_touch=True, is_mobile=True
    )
    for frac in (0.25, 0.50, 0.75, 1.0):
        scroll_to_fraction(page, frac)
    assert trackers.page_errors == [], f"Uncaught page errors: {trackers.page_errors}"
    assert trackers.console_errors == [], (
        f"Unexpected console.error entries: {trackers.console_errors}"
    )


def test_f8_local_assets_http_200(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]], base_url: str
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    scroll_to_fraction(page, 0.75)
    local_http_errors = [
        err for err in trackers.http_errors if str(err["url"]).startswith(base_url)
    ]
    local_failed = [
        req for req in trackers.failed_requests if req["url"].startswith(base_url)
    ]
    assert local_http_errors == [], f"Local HTTP >= 400 errors: {local_http_errors}"
    assert local_failed == [], f"Local failed requests: {local_failed}"


def test_f8_all_images_decoded_and_nonzero(
    desktop_shared: Page, mobile_shared: Page
) -> None:
    for label, page in (("desktop", desktop_shared), ("mobile", mobile_shared)):
        scroll_to_selector(page, "#work", offset_px=40)
        imgs: list[dict[str, object]] = page.evaluate(
            """() => Array.from(document.querySelectorAll('img')).map(img => ({
                src: img.getAttribute('src') || '',
                complete: img.complete,
                naturalWidth: img.naturalWidth,
            }))"""
        )
        assert len(imgs) >= 6, f"{label}: expected >= 6 <img> elements, found {len(imgs)}"
        broken = [i for i in imgs if not i["complete"] or int(i["naturalWidth"]) <= 0]
        assert not broken, f"{label}: broken images found: {broken}"


def test_f8_no_analytics_or_telemetry_requests(
    fresh_page_factory: Callable[..., tuple[Page, PageTrackers]],
) -> None:
    page, trackers = fresh_page_factory(width=1440, height=900)
    scroll_to_fraction(page, 0.5)
    blocked = (
        "vercel",
        "vitals",
        "google-analytics",
        "googletagmanager",
        "mixpanel",
        "segment",
        "plausible",
        "hotjar",
    )
    matches = [
        url
        for url in trackers.all_requests
        if any(token in url.lower() for token in blocked)
    ]
    assert matches == [], f"Unexpected external analytics/telemetry requests: {matches}"


def test_f8_core_sections_and_contact_copy_visible(desktop_shared: Page) -> None:
    for sel in (
        "#landingDiv",
        "#about",
        ".whatIDO",
        ".career-section",
        "#work",
        "#contact",
    ):
        assert desktop_shared.locator(sel).count() == 1, f"Missing section {sel}"
    contact_txt = desktop_shared.locator("#contact").inner_text()
    assert re.search(r"adsouza978@gmail\.com", contact_txt)
    assert "+91 9664767599" in contact_txt
    assert "Vadodara, Gujarat, India" in contact_txt
