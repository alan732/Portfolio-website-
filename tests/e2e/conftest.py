"""Shared pytest fixtures, Vite preview server lifecycle, Playwright browser
launcher, GSAP ScrollSmoother scroll helpers, and geometry utilities.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Generator, Optional

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, sync_playwright

REPO_ROOT = Path(__file__).resolve().parents[2]
DIST_DIR = REPO_ROOT / "dist"

DEFAULT_EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
DEFAULT_CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

DESKTOP_VIEWPORT = {"width": 1440, "height": 900}
MOBILE_VIEWPORT = {"width": 390, "height": 844}


@dataclass
class PageTrackers:
    """Network, console, and uncaught page error collectors attached before navigation."""

    console_errors: list[dict[str, str]] = field(default_factory=list)
    console_warnings: list[dict[str, str]] = field(default_factory=list)
    page_errors: list[str] = field(default_factory=list)
    failed_requests: list[dict[str, str]] = field(default_factory=list)
    http_errors: list[dict[str, object]] = field(default_factory=list)
    all_requests: list[str] = field(default_factory=list)


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--e2e-port",
        action="store",
        type=int,
        default=int(os.environ.get("E2E_PORT", "4185")),
        help="Port for local vite preview server (env: E2E_PORT, default: 4185).",
    )


@pytest.fixture(scope="session")
def e2e_port(request: pytest.FixtureRequest) -> int:
    return int(request.config.getoption("--e2e-port"))


def _resolve_vite_preview_cmd(port: int) -> list[str]:
    vite_js = REPO_ROOT / "node_modules" / "vite" / "bin" / "vite.js"
    node_exe = shutil.which("node")
    if node_exe and vite_js.is_file():
        return [
            node_exe,
            str(vite_js),
            "preview",
            "--port",
            str(port),
            "--strictPort",
            "--host",
            "127.0.0.1",
        ]
    if sys.platform == "win32":
        return [
            "cmd",
            "/c",
            "npx",
            "vite",
            "preview",
            "--port",
            str(port),
            "--strictPort",
            "--host",
            "127.0.0.1",
        ]
    return [
        "npx",
        "vite",
        "preview",
        "--port",
        str(port),
        "--strictPort",
        "--host",
        "127.0.0.1",
    ]


def _wait_for_http_200(url: str, proc: subprocess.Popen[bytes], timeout_s: float = 20.0) -> None:
    deadline = time.monotonic() + timeout_s
    last_err: Optional[Exception] = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            out = b""
            if proc.stdout:
                out = proc.stdout.read()
            raise RuntimeError(
                f"vite preview exited prematurely with code {proc.returncode}: "
                f"{out.decode('utf-8', errors='replace')}"
            )
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
        time.sleep(0.2)
    raise RuntimeError(f"Timed out waiting for {url} (last error: {last_err})")


def _kill_process_tree(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            capture_output=True,
            check=False,
        )
    else:
        proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


@pytest.fixture(scope="session")
def base_url(e2e_port: int) -> Generator[str, None, None]:
    """Start a session-scoped ``vite preview`` server against ``dist/``."""
    index_html = DIST_DIR / "index.html"
    if not index_html.is_file():
        pytest.fail(
            f"Missing built bundle at {index_html}. "
            "Run 'npm run build' before executing E2E tests."
        )

    cmd = _resolve_vite_preview_cmd(e2e_port)
    kwargs: dict[str, object] = {
        "cwd": str(REPO_ROOT),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.STDOUT,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP

    proc = subprocess.Popen(cmd, **kwargs)  # type: ignore[arg-type]
    url = f"http://127.0.0.1:{e2e_port}"
    try:
        _wait_for_http_200(f"{url}/", proc, timeout_s=20.0)
        yield url
    finally:
        _kill_process_tree(proc)


def _resolve_browser_executable() -> Optional[str]:
    env_exe = os.environ.get("E2E_BROWSER_EXE")
    if env_exe and Path(env_exe).is_file():
        return env_exe
    for candidate in (DEFAULT_EDGE_EXE, DEFAULT_CHROME_EXE):
        if Path(candidate).is_file():
            return candidate
    return None


@pytest.fixture(scope="session")
def browser() -> Generator[Browser, None, None]:
    """Launch headless Chromium (Edge/Chrome) with WebGL enabled.

    Uses hardware/default ANGLE GPU so ``requestAnimationFrame`` and GSAP
    ``ScrollSmoother`` run smoothly on Windows; set ``E2E_SWIFTSHADER=1`` to
    force software SwiftShader on GPU-less environments.
    """
    exe_path = _resolve_browser_executable()
    launch_args = [
        "--enable-webgl",
        "--disable-gpu-sandbox",
    ]
    if os.environ.get("E2E_SWIFTSHADER") == "1":
        launch_args.extend(["--use-gl=angle", "--use-angle=swiftshader"])
    with sync_playwright() as pw:
        launched = pw.chromium.launch(
            headless=True,
            executable_path=exe_path,
            args=launch_args,
        )
        try:
            yield launched
        finally:
            launched.close()


def wait_for_app_ready(page: Page, timeout_ms: int = 60000) -> None:
    """Wait until loading screen detaches, ``main.main-active`` mounts, and
    ``.icons-section`` / ``.header`` finish fading in (opacity >= 0.99).
    """
    page.wait_for_function(
        "() => !document.querySelector('.loading-screen') && !!document.querySelector('main.main-active')",
        timeout=timeout_ms,
    )
    page.wait_for_function(
        """() => {
            const icons = document.querySelector('.icons-section');
            const header = document.querySelector('.header');
            const iconsOp = icons ? parseFloat(getComputedStyle(icons).opacity) : 1;
            const headerOp = header ? parseFloat(getComputedStyle(header).opacity) : 1;
            return iconsOp >= 0.99 && headerOp >= 0.99;
        }""",
        timeout=20000,
    )
    page.evaluate(
        "() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
    )


def _wait_for_scroll_settle(page: Page, settle_ms: int = 1800) -> None:
    """Poll ``#smooth-content`` and sampled ``[data-parallax-layer]`` vertical
    transforms until two consecutive checks ~100ms apart stabilize (< 0.5px).
    """
    deadline = time.monotonic() + (settle_ms / 1000.0)
    prev_snapshot: Optional[list[float]] = None
    stable_count = 0

    while time.monotonic() < deadline:
        snapshot: list[float] = page.evaluate(
            """() => {
                const readM42 = (el) => {
                    if (!el) return 0;
                    const t = getComputedStyle(el).transform;
                    if (!t || t === 'none') return 0;
                    return new DOMMatrixReadOnly(t).m42;
                };
                const vals = [readM42(document.querySelector('#smooth-content')), window.scrollY];
                const layers = Array.from(document.querySelectorAll('[data-parallax-layer]')).slice(0, 12);
                for (const el of layers) {
                    vals.push(readM42(el));
                }
                return vals;
            }"""
        )
        if prev_snapshot is not None and len(prev_snapshot) == len(snapshot):
            max_delta = max(abs(a - b) for a, b in zip(snapshot, prev_snapshot))
            if max_delta < 0.5:
                stable_count += 1
                if stable_count >= 2:
                    break
            else:
                stable_count = 0
        prev_snapshot = snapshot
        page.wait_for_timeout(100)

    page.evaluate(
        "() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))"
    )


def reset_page_scroll(page: Page, settle_ms: int = 1800) -> None:
    """Reset window & ScrollSmoother scroll position back to 0."""
    page.evaluate(
        """() => {
            window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
            if (document.scrollingElement) document.scrollingElement.scrollTop = 0;
            document.documentElement.scrollTop = 0;
            document.body.scrollTop = 0;
            const wrapper = document.querySelector('#smooth-wrapper');
            if (wrapper) wrapper.scrollTop = 0;
        }"""
    )
    page.wait_for_timeout(150)
    _wait_for_scroll_settle(page, settle_ms=settle_ms)


def scroll_to_fraction(page: Page, fraction: float, settle_ms: int = 1800) -> int:
    """Scroll to ``fraction`` (0.0..1.0) of document max scroll and wait for GSAP settle."""
    clamped = max(0.0, min(1.0, float(fraction)))
    target_y: int = page.evaluate(
        """(frac) => {
            const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
            const y = Math.round(maxScroll * frac);
            window.scrollTo({ top: y, left: 0, behavior: 'instant' });
            return y;
        }""",
        clamped,
    )
    _wait_for_scroll_settle(page, settle_ms=settle_ms)
    return target_y


def scroll_to_selector(
    page: Page, selector: str, offset_px: float = 0.0, settle_ms: int = 1800
) -> int:
    """Scroll to the document-relative Y offset of ``selector`` and wait for settle."""
    target_y: int = page.evaluate(
        """([sel, offsetPx]) => {
            const el = document.querySelector(sel);
            if (!el) throw new Error('Selector not found: ' + sel);
            const rect = el.getBoundingClientRect();
            const wrapper = document.querySelector('#smooth-wrapper');
            const content = document.querySelector('#smooth-content');
            let smoothM42 = 0;
            if (content) {
                const t = getComputedStyle(content).transform;
                if (t && t !== 'none') smoothM42 = new DOMMatrixReadOnly(t).m42;
            }
            const wrapperFixed = wrapper && getComputedStyle(wrapper).position === 'fixed';
            const docTop = wrapperFixed
                ? (rect.top - smoothM42)
                : (window.scrollY + rect.top - smoothM42);
            const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
            const y = Math.max(0, Math.min(maxScroll, Math.round(docTop - offsetPx)));
            window.scrollTo({ top: y, left: 0, behavior: 'instant' });
            return y;
        }""",
        [selector, float(offset_px)],
    )
    _wait_for_scroll_settle(page, settle_ms=settle_ms)
    return target_y


def get_transform_xy(page: Page, selector: str) -> list[tuple[float, float]]:
    """Return ``(m41, m42)`` computed CSS transform offsets for every match."""
    raw_pairs: list[list[float]] = page.evaluate(
        """(sel) => {
            return Array.from(document.querySelectorAll(sel)).map((el) => {
                const t = getComputedStyle(el).transform;
                if (!t || t === 'none') return [0.0, 0.0];
                const m = new DOMMatrixReadOnly(t);
                return [m.m41, m.m42];
            });
        }""",
        selector,
    )
    return [(float(x), float(y)) for x, y in raw_pairs]


def get_bounding_rects(page: Page, selector: str) -> list[dict[str, float]]:
    """Return viewport bounding boxes for all elements matching ``selector``."""
    return page.evaluate(
        """(sel) => {
            return Array.from(document.querySelectorAll(sel)).map((el) => {
                const r = el.getBoundingClientRect();
                return {
                    left: r.left,
                    top: r.top,
                    right: r.right,
                    bottom: r.bottom,
                    width: r.width,
                    height: r.height,
                };
            });
        }""",
        selector,
    )


def assert_no_horizontal_overflow(page: Page, label: str = "") -> None:
    """Assert zero horizontal overflow on ``documentElement`` and ``body``."""
    metrics: dict[str, int] = page.evaluate(
        """() => ({
            docScrollWidth: document.documentElement.scrollWidth,
            docClientWidth: document.documentElement.clientWidth,
            bodyScrollWidth: document.body.scrollWidth,
            innerWidth: window.innerWidth,
        })"""
    )
    prefix = f"[{label}] " if label else ""
    assert metrics["docScrollWidth"] <= metrics["docClientWidth"], (
        f"{prefix}Horizontal overflow on documentElement: "
        f"scrollWidth={metrics['docScrollWidth']} > clientWidth={metrics['docClientWidth']}"
    )
    assert metrics["bodyScrollWidth"] <= metrics["docClientWidth"], (
        f"{prefix}Horizontal overflow on body: "
        f"scrollWidth={metrics['bodyScrollWidth']} > clientWidth={metrics['docClientWidth']}"
    )


def assert_rects_non_overlapping(
    rect_a: dict[str, float],
    rect_b: dict[str, float],
    tolerance_px: float = 2.0,
    label: str = "",
) -> None:
    """Assert two AABB bounding boxes do not overlap beyond ``tolerance_px``."""
    overlap_w = min(rect_a["right"], rect_b["right"]) - max(
        rect_a["left"], rect_b["left"]
    )
    overlap_h = min(rect_a["bottom"], rect_b["bottom"]) - max(
        rect_a["top"], rect_b["top"]
    )
    prefix = f"[{label}] " if label else ""
    assert overlap_w <= tolerance_px or overlap_h <= tolerance_px, (
        f"{prefix}Unexpected element overlap (w={overlap_w:.1f}px, h={overlap_h:.1f}px): "
        f"A={rect_a} vs B={rect_b}"
    )


def _attach_trackers(page: Page) -> PageTrackers:
    trackers = PageTrackers()

    def _on_console(msg) -> None:  # type: ignore[no-untyped-def]
        loc = msg.location or {}
        entry = {
            "type": str(msg.type),
            "text": str(msg.text),
            "url": str(loc.get("url", "")),
        }
        if msg.type == "error":
            trackers.console_errors.append(entry)
        elif msg.type == "warning":
            trackers.console_warnings.append(entry)

    def _on_pageerror(err) -> None:  # type: ignore[no-untyped-def]
        trackers.page_errors.append(str(err))

    def _on_request(req) -> None:  # type: ignore[no-untyped-def]
        trackers.all_requests.append(str(req.url))

    def _on_request_failed(req) -> None:  # type: ignore[no-untyped-def]
        failure = req.failure
        trackers.failed_requests.append(
            {
                "url": str(req.url),
                "resource_type": str(req.resource_type),
                "failure": str(failure or ""),
            }
        )

    def _on_response(resp) -> None:  # type: ignore[no-untyped-def]
        if resp.status >= 400:
            trackers.http_errors.append(
                {
                    "url": str(resp.url),
                    "status": int(resp.status),
                    "resource_type": str(resp.request.resource_type),
                }
            )

    page.on("console", _on_console)
    page.on("pageerror", _on_pageerror)
    page.on("request", _on_request)
    page.on("requestfailed", _on_request_failed)
    page.on("response", _on_response)
    return trackers


@pytest.fixture(scope="session")
def desktop_page(browser: Browser, base_url: str) -> Generator[Page, None, None]:
    """Session-scoped loaded desktop page (1440x900) for read-only assertions."""
    context: BrowserContext = browser.new_context(
        viewport=DESKTOP_VIEWPORT,
        accept_downloads=True,
    )
    page = context.new_page()
    try:
        page.goto(base_url, wait_until="domcontentloaded")
        wait_for_app_ready(page)
        yield page
    finally:
        context.close()


@pytest.fixture(scope="session")
def mobile_page(browser: Browser, base_url: str) -> Generator[Page, None, None]:
    """Session-scoped loaded mobile touch page (390x844) for read-only assertions."""
    context: BrowserContext = browser.new_context(
        viewport=MOBILE_VIEWPORT,
        has_touch=True,
        is_mobile=True,
        accept_downloads=True,
    )
    page = context.new_page()
    try:
        page.goto(base_url, wait_until="domcontentloaded")
        wait_for_app_ready(page)
        yield page
    finally:
        context.close()


@pytest.fixture(scope="function")
def desktop_shared(desktop_page: Page) -> Page:
    """Function wrapper around ``desktop_page`` resetting scroll to top."""
    reset_page_scroll(desktop_page)
    return desktop_page


@pytest.fixture(scope="function")
def mobile_shared(mobile_page: Page) -> Page:
    """Function wrapper around ``mobile_page`` resetting scroll to top."""
    reset_page_scroll(mobile_page)
    return mobile_page


@pytest.fixture(scope="function")
def fresh_page_factory(
    browser: Browser, base_url: str
) -> Generator[Callable[..., tuple[Page, PageTrackers]], None, None]:
    """Create isolated browser contexts with pre-navigation console/network trackers."""
    opened_contexts: list[BrowserContext] = []

    def _create(
        width: int = 1440,
        height: int = 900,
        has_touch: bool = False,
        is_mobile: bool = False,
        navigate: bool = True,
        wait_ready: bool = True,
    ) -> tuple[Page, PageTrackers]:
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            has_touch=has_touch,
            is_mobile=is_mobile,
            accept_downloads=True,
        )
        opened_contexts.append(ctx)
        page = ctx.new_page()
        trackers = _attach_trackers(page)
        if navigate:
            page.goto(base_url, wait_until="domcontentloaded")
            if wait_ready:
                wait_for_app_ready(page)
        return page, trackers

    try:
        yield _create
    finally:
        for ctx in opened_contexts:
            ctx.close()
