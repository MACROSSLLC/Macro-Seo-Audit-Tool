import os
import re
import tempfile
from urllib.parse import urlparse
from datetime import datetime
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def validate_url(url: str) -> tuple:
    """
    Validate and normalize a URL string.
    Returns (is_valid: bool, normalized_url: str).
    """
    url = url.strip()
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url

    try:
        parsed = urlparse(url)
        if not parsed.netloc or '.' not in parsed.netloc:
            return False, ''
        if len(parsed.netloc) < 3:
            return False, ''
        return True, url
    except Exception:
        return False, ''


def generate_pdf_report(audit, report_data: dict) -> str:
    """
    Generate a downloadable PDF report for an SEO audit.
    Returns the path to the generated PDF file.
    """
    tmp_dir = tempfile.gettempdir()
    pdf_path = os.path.join(tmp_dir, f'seo_report_{audit.id}.pdf')

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()

    BRAND_BLUE = colors.HexColor('#2563EB')
    BRAND_DARK = colors.HexColor('#1E293B')
    CRITICAL_RED = colors.HexColor('#EF4444')
    WARNING_AMBER = colors.HexColor('#F59E0B')
    GOOD_GREEN = colors.HexColor('#22C55E')
    LIGHT_BG = colors.HexColor('#F8FAFC')

    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontSize=24,
        textColor=BRAND_DARK,
        spaceAfter=4,
        fontName='Helvetica-Bold',
    )
    subtitle_style = ParagraphStyle(
        'Subtitle',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=16,
    )
    h2_style = ParagraphStyle(
        'H2',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=BRAND_BLUE,
        spaceBefore=16,
        spaceAfter=6,
        fontName='Helvetica-Bold',
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=9,
        textColor=BRAND_DARK,
        leading=13,
    )
    small_style = ParagraphStyle(
        'Small',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.HexColor('#64748B'),
        leading=11,
    )
    bold_style = ParagraphStyle(
        'Bold',
        parent=styles['Normal'],
        fontSize=9,
        textColor=BRAND_DARK,
        fontName='Helvetica-Bold',
    )

    story = []

    story.append(Paragraph('SEO Audit Report', title_style))
    story.append(Paragraph(f"Generated: {datetime.utcnow().strftime('%B %d, %Y %H:%M UTC')}", subtitle_style))

    seo = report_data.get('seo', {})
    perf = report_data.get('performance', {})
    scraped = report_data.get('scraped', {})
    url = audit.url
    score = seo.get('overall_score', 0)
    stats = seo.get('stats', {})

    story.append(HRFlowable(width='100%', thickness=1, color=BRAND_BLUE))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Audit Overview', h2_style))

    overview_data = [
        ['URL', Paragraph(url, body_style)],
        ['SEO Score', Paragraph(f"<b>{score}/100</b>", body_style)],
        ['Word Count', str(stats.get('word_count', 'N/A'))],
        ['Title Length', f"{stats.get('title_length', 0)} chars"],
        ['Meta Desc Length', f"{stats.get('meta_desc_length', 0)} chars"],
        ['H1 Tags', str(stats.get('h1_count', 0))],
        ['Images (total)', str(stats.get('image_count', 0))],
        ['Images Missing Alt', str(stats.get('images_missing_alt', 0))],
        ['Internal Links', str(stats.get('internal_link_count', 0))],
        ['External Links', str(stats.get('external_link_count', 0))],
    ]

    overview_table = Table(overview_data, colWidths=[2 * inch, 5.5 * inch])
    overview_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), LIGHT_BG),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TEXTCOLOR', (0, 0), (-1, -1), BRAND_DARK),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('PADDING', (0, 0), (-1, -1), 6),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    story.append(overview_table)
    story.append(Spacer(1, 8))

    def add_issues_section(title_text, items, color):
        if not items:
            return
        story.append(Paragraph(title_text, h2_style))
        for item in items:
            cat = xml_escape(item.get('category', ''))
            msg = xml_escape(item.get('message', ''))
            rec = xml_escape(item.get('recommendation', ''))
            row = [[
                Paragraph(f"<b>{cat}</b>", bold_style),
                Paragraph(f"{msg}<br/><font color='#64748B' size='8'>{rec}</font>", body_style)
            ]]
            t = Table(row, colWidths=[1.8 * inch, 5.7 * inch])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, 0), color),
                ('TEXTCOLOR', (0, 0), (0, 0), colors.white),
                ('FONTNAME', (0, 0), (0, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('PADDING', (0, 0), (-1, -1), 6),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ]))
            story.append(t)
            story.append(Spacer(1, 3))

    add_issues_section('Critical Issues', seo.get('issues', []), CRITICAL_RED)
    add_issues_section('Warnings', seo.get('warnings', []), WARNING_AMBER)
    add_issues_section('Passing Checks', seo.get('good', []), GOOD_GREEN)

    keywords = seo.get('keywords', [])
    if keywords:
        story.append(Paragraph('Top Keywords', h2_style))
        kw_data = [['Keyword', 'Count', 'Density']]
        for kw in keywords[:10]:
            kw_data.append([kw['keyword'], str(kw['count']), f"{kw['density']}%"])
        kw_table = Table(kw_data, colWidths=[3 * inch, 1.5 * inch, 3 * inch])
        kw_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), BRAND_BLUE),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ]))
        story.append(kw_table)
        story.append(Spacer(1, 8))

    suggested_title = seo.get('suggested_title', '')
    suggested_desc = seo.get('suggested_description', '')
    if suggested_title or suggested_desc:
        story.append(Paragraph('Suggested Meta Tags', h2_style))
        if suggested_title:
            story.append(Paragraph(f"<b>Suggested Title:</b> {suggested_title}", body_style))
        if suggested_desc:
            story.append(Paragraph(f"<b>Suggested Description:</b> {suggested_desc}", body_style))
        story.append(Spacer(1, 8))

    if perf.get('available'):
        story.append(Paragraph('Performance Metrics', h2_style))
        note = perf.get('note', '')
        if note:
            story.append(Paragraph(f"<i>{note}</i>", small_style))
        scores = perf.get('scores', {})
        metrics = perf.get('metrics', {})
        perf_data = [['Metric', 'Value']]
        for k, v in scores.items():
            if v is not None:
                perf_data.append([k.replace('_', ' ').title(), f"{v}/100"])
        for k, v in metrics.items():
            if v and v != 'N/A':
                perf_data.append([k.replace('_', ' ').upper(), str(v)])
        perf_table = Table(perf_data, colWidths=[3.5 * inch, 4 * inch])
        perf_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), BRAND_BLUE),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('PADDING', (0, 0), (-1, -1), 6),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
        ]))
        story.append(perf_table)

    story.append(Spacer(1, 16))
    story.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#E2E8F0')))
    story.append(Paragraph('Generated by SEO Audit Tool', small_style))

    doc.build(story)
    return pdf_path
