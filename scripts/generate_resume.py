"""Generate Alan Dsouza's 1-page editorial PDF resume into public/Alan_Dsouza_Resume.pdf."""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas


PAGE_WIDTH, PAGE_HEIGHT = LETTER
MARGIN_LEFT = 44
MARGIN_RIGHT = 44
MARGIN_TOP = 38
MARGIN_BOTTOM = 38
CONTENT_WIDTH = PAGE_WIDTH - MARGIN_LEFT - MARGIN_RIGHT

INK_PRIMARY = colors.HexColor("#111118")
ACCENT_VIOLET = colors.HexColor("#4C2A85")
INK_SECONDARY = colors.HexColor("#4A4A5A")
RULE_COLOR = colors.HexColor("#D4D0DE")

LINKEDIN_URL = "https://www.linkedin.com/in/alan-dsouza-554146282"
EMAIL_ADDRESS = "adsouza978@gmail.com"

PROFILE_SUMMARY = (
    "Strategic Social Media Manager and Content Growth Expert with a proven "
    "track record of elevating brand presence and driving audience engagement "
    "for domestic and international clients. Specializing in organic growth, "
    "content strategy, and community management across diverse digital "
    "platforms, leveraging data-driven insights to optimize global campaigns "
    "and deliver measurable ROI."
)

EXPERIENCES = [
    {
        "role": "Founder & Digital Marketing Strategist",
        "company": "Sociallane - Self-Employed",
        "dates": "Jan 2026 - Present",
        "bullets": [
            (
                "Founded and lead Sociallane, a digital marketing agency helping "
                "brands strengthen their online presence and scale organic reach."
            ),
            (
                "Manage end-to-end agency operations, client acquisition, content "
                "systems, and multi-platform campaigns across gaming/iGaming, "
                "e-commerce, fashion, and digital brands."
            ),
        ],
    },
    {
        "role": "iGaming Marketing & Social Media Specialist",
        "company": "Inferno Partners - Remote (UAE)",
        "dates": "Feb - Aug 2026",
        "bullets": [
            (
                "Partnered remotely with a UAE-based iGaming company to execute "
                "content and social media marketing initiatives for international "
                "gaming and betting audiences."
            ),
            (
                "Researched global gaming trends, audience behavior, and player "
                "engagement strategies to inform campaign creative and posting cadence."
            ),
        ],
    },
    {
        "role": "E-Commerce Executive & Social Media Specialist",
        "company": "Patterns LLC",
        "dates": "Aug 2025 - Jan 2026",
        "bullets": [
            (
                "Managed day-to-day e-commerce operations including product "
                "listings, online-store management, order processing, and "
                "customer support."
            ),
            (
                "Created platform-specific creative assets and conducted ongoing "
                "product, competitor, and market research to support conversion "
                "and social growth."
            ),
        ],
    },
]

EDUCATION = [
    {
        "institution": "Parul University, Vadodara",
        "dates": "Jul 2026 - 2031",
        "program": "Integrated BBA-DBA",
    },
    {
        "institution": "Don Bosco High School",
        "dates": "2023 - 2025",
        "program": None,
    },
]

SKILLS_GROUPS = [
    (
        "Strategy & Growth:",
        "Social Media Strategy, Organic Growth, Content Ideation, Copywriting, "
        "Brand Positioning, Viral Trend Analysis, Performance Tracking, "
        "E-commerce Marketing, Algorithm Optimization, Competitor Research",
    ),
    (
        "Platforms & Tools:",
        "Meta Business Suite, Hootsuite, Buffer, Canva, Figma, CapCut, "
        "Google Analytics, Shopify, Notion, Slack (Instagram, LinkedIn, Facebook, X)",
    ),
]


def draw_section_heading(c: canvas.Canvas, title: str, y: float) -> float:
    c.setFont("Helvetica-Bold", 9.5)
    c.setFillColor(ACCENT_VIOLET)
    c.drawString(MARGIN_LEFT, y, title)
    rule_y = y - 4
    c.setStrokeColor(RULE_COLOR)
    c.setLineWidth(0.75)
    c.line(MARGIN_LEFT, rule_y, PAGE_WIDTH - MARGIN_RIGHT, rule_y)
    return rule_y - 14


def draw_wrapped_paragraph(
    c: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_width: float,
    font_name: str,
    font_size: float,
    leading: float,
    color: colors.Color,
) -> float:
    c.setFont(font_name, font_size)
    c.setFillColor(color)
    lines = simpleSplit(text, font_name, font_size, max_width)
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


def build_resume(output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output_path), pagesize=LETTER)
    c.setTitle("Alan Dsouza - Resume")
    c.setAuthor("Alan Dsouza")
    c.setSubject("Social Media Manager / Content Growth Expert")

    # Top editorial accent bar
    c.setFillColor(ACCENT_VIOLET)
    c.rect(0, PAGE_HEIGHT - 4, PAGE_WIDTH, 4, stroke=0, fill=1)

    y = PAGE_HEIGHT - MARGIN_TOP - 8

    # Header: Name & Title
    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(INK_PRIMARY)
    c.drawString(MARGIN_LEFT, y, "Alan Dsouza")
    y -= 18

    c.setFont("Helvetica-Bold", 10.5)
    c.setFillColor(ACCENT_VIOLET)
    c.drawString(MARGIN_LEFT, y, "Social Media Manager / Content Growth Expert")
    y -= 15

    # Contact lines
    contact_line_1 = (
        "Vadodara, Gujarat, India (Open to Global Remote)  |  "
        f"{EMAIL_ADDRESS}  |  +91 9664767599"
    )
    c.setFont("Helvetica", 8.8)
    c.setFillColor(INK_SECONDARY)
    c.drawString(MARGIN_LEFT, y, contact_line_1)
    y -= 13

    linkedin_text = "LinkedIn: www.linkedin.com/in/alan-dsouza-554146282"
    c.setFont("Helvetica", 8.8)
    c.setFillColor(INK_SECONDARY)
    c.drawString(MARGIN_LEFT, y, linkedin_text)
    linkedin_width = c.stringWidth(linkedin_text, "Helvetica", 8.8)
    c.linkURL(
        LINKEDIN_URL,
        (MARGIN_LEFT, y - 2, MARGIN_LEFT + linkedin_width, y + 9),
        relative=0,
    )
    y -= 12

    c.setStrokeColor(RULE_COLOR)
    c.setLineWidth(0.9)
    c.line(MARGIN_LEFT, y, PAGE_WIDTH - MARGIN_RIGHT, y)
    y -= 20

    # Section 1: Profile Summary
    y = draw_section_heading(c, "PROFILE SUMMARY", y)
    y = draw_wrapped_paragraph(
        c,
        PROFILE_SUMMARY,
        x=MARGIN_LEFT,
        y=y,
        max_width=CONTENT_WIDTH,
        font_name="Helvetica",
        font_size=9.2,
        leading=13.5,
        color=INK_PRIMARY,
    )
    y -= 10

    # Section 2: Experience
    y = draw_section_heading(c, "EXPERIENCE", y)
    bullet_indent = 14
    bullet_x = MARGIN_LEFT + 5
    bullet_text_x = MARGIN_LEFT + bullet_indent

    for exp in EXPERIENCES:
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(INK_PRIMARY)
        c.drawString(MARGIN_LEFT, y, exp["role"])

        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(ACCENT_VIOLET)
        c.drawRightString(PAGE_WIDTH - MARGIN_RIGHT, y, exp["dates"])
        y -= 13

        c.setFont("Helvetica-Oblique", 9.2)
        c.setFillColor(INK_SECONDARY)
        c.drawString(MARGIN_LEFT, y, exp["company"])
        y -= 13

        for bullet in exp["bullets"]:
            c.setFillColor(ACCENT_VIOLET)
            c.circle(bullet_x, y + 3, 1.8, stroke=0, fill=1)
            y = draw_wrapped_paragraph(
                c,
                bullet,
                x=bullet_text_x,
                y=y,
                max_width=CONTENT_WIDTH - bullet_indent,
                font_name="Helvetica",
                font_size=9.0,
                leading=12.8,
                color=INK_PRIMARY,
            )
            y -= 2

        y -= 8

    # Section 3: Education
    y = draw_section_heading(c, "EDUCATION", y)
    for edu in EDUCATION:
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(INK_PRIMARY)
        c.drawString(MARGIN_LEFT, y, edu["institution"])

        c.setFont("Helvetica-Bold", 9)
        c.setFillColor(ACCENT_VIOLET)
        c.drawRightString(PAGE_WIDTH - MARGIN_RIGHT, y, edu["dates"])
        y -= 13

        if edu["program"]:
            c.setFont("Helvetica", 9.2)
            c.setFillColor(INK_SECONDARY)
            c.drawString(MARGIN_LEFT, y, edu["program"])
            y -= 14
        else:
            y -= 4

    y -= 8

    # Section 4: Core Skills & Tools
    y = draw_section_heading(c, "CORE SKILLS & TOOLS", y)
    for label, items in SKILLS_GROUPS:
        c.setFont("Helvetica-Bold", 9.2)
        c.setFillColor(INK_PRIMARY)
        c.drawString(MARGIN_LEFT, y, label)
        label_width = c.stringWidth(label + " ", "Helvetica-Bold", 9.2)

        first_line_max = CONTENT_WIDTH - label_width
        c.setFont("Helvetica", 9.0)
        c.setFillColor(INK_SECONDARY)

        words = items.split(", ")
        first_line_items = []
        remaining_items = []
        current = ""
        for idx, word in enumerate(words):
            candidate = word if not current else f"{current}, {word}"
            suffix = "," if idx < len(words) - 1 else ""
            if c.stringWidth(candidate + suffix, "Helvetica", 9.0) <= first_line_max:
                current = candidate
                first_line_items.append(word)
            else:
                remaining_items = words[idx:]
                break

        first_line_text = ", ".join(first_line_items)
        if remaining_items:
            first_line_text += ","
        c.drawString(MARGIN_LEFT + label_width, y, first_line_text)
        y -= 13

        if remaining_items:
            y = draw_wrapped_paragraph(
                c,
                ", ".join(remaining_items),
                x=MARGIN_LEFT,
                y=y,
                max_width=CONTENT_WIDTH,
                font_name="Helvetica",
                font_size=9.0,
                leading=13.0,
                color=INK_SECONDARY,
            )
        y -= 5

    assert y >= MARGIN_BOTTOM, f"Content overflowed bottom margin: y={y:.2f} < {MARGIN_BOTTOM}"
    assert c.getPageNumber() == 1, f"Expected 1 page, got {c.getPageNumber()}"

    c.showPage()
    c.save()


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    output_pdf = repo_root / "public" / "Alan_Dsouza_Resume.pdf"
    build_resume(output_pdf)
    print(f"Generated {output_pdf} ({output_pdf.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
