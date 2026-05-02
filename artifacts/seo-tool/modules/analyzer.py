import re
from collections import Counter
from urllib.parse import urlparse


def analyze_seo(scraped: dict) -> dict:
    """
    Run SEO checks against scraped page data.
    Returns a structured report with score, issues, and recommendations.
    """
    issues = []
    warnings = []
    good = []
    score_deductions = 0
    max_score = 100

    # --- Title checks ---
    title = scraped.get('title', '')
    if not title:
        issues.append({
            'category': 'Title Tag',
            'severity': 'critical',
            'message': 'Page is missing a title tag.',
            'recommendation': 'Add a unique, descriptive <title> tag to every page.'
        })
        score_deductions += 15
    elif len(title) < 30:
        warnings.append({
            'category': 'Title Tag',
            'severity': 'warning',
            'message': f'Title tag is too short ({len(title)} chars). Ideal: 50-60 chars.',
            'recommendation': 'Expand your title to 50-60 characters for better click-through rates.'
        })
        score_deductions += 5
    elif len(title) > 60:
        warnings.append({
            'category': 'Title Tag',
            'severity': 'warning',
            'message': f'Title tag is too long ({len(title)} chars). Ideal: 50-60 chars.',
            'recommendation': 'Shorten your title to under 60 characters to avoid truncation in search results.'
        })
        score_deductions += 3
    else:
        good.append({'category': 'Title Tag', 'message': f'Title tag length is optimal ({len(title)} chars).'})

    # --- Meta description checks ---
    meta_desc = scraped.get('meta_description', '')
    if not meta_desc:
        issues.append({
            'category': 'Meta Description',
            'severity': 'critical',
            'message': 'Page is missing a meta description.',
            'recommendation': 'Add a compelling meta description (150-160 chars) to improve click-through rates.'
        })
        score_deductions += 10
    elif len(meta_desc) < 70:
        warnings.append({
            'category': 'Meta Description',
            'severity': 'warning',
            'message': f'Meta description is too short ({len(meta_desc)} chars). Ideal: 150-160 chars.',
            'recommendation': 'Expand your meta description to 150-160 characters.'
        })
        score_deductions += 5
    elif len(meta_desc) > 160:
        warnings.append({
            'category': 'Meta Description',
            'severity': 'warning',
            'message': f'Meta description is too long ({len(meta_desc)} chars). Ideal: 150-160 chars.',
            'recommendation': 'Trim your meta description to under 160 characters.'
        })
        score_deductions += 3
    else:
        good.append({'category': 'Meta Description', 'message': f'Meta description length is optimal ({len(meta_desc)} chars).'})

    # --- H1 checks ---
    h1_tags = scraped.get('h1_tags', [])
    if not h1_tags:
        issues.append({
            'category': 'Heading Structure',
            'severity': 'critical',
            'message': 'Page has no H1 heading.',
            'recommendation': 'Add exactly one H1 heading that describes the main topic of the page.'
        })
        score_deductions += 10
    elif len(h1_tags) > 1:
        warnings.append({
            'category': 'Heading Structure',
            'severity': 'warning',
            'message': f'Page has {len(h1_tags)} H1 headings. Ideal: exactly one H1.',
            'recommendation': 'Use only one H1 tag per page. Use H2-H6 for subheadings.'
        })
        score_deductions += 5
    else:
        good.append({'category': 'Heading Structure', 'message': 'Page has exactly one H1 heading.'})

    h2_tags = scraped.get('h2_tags', [])
    if not h2_tags:
        warnings.append({
            'category': 'Heading Structure',
            'severity': 'warning',
            'message': 'Page has no H2 headings.',
            'recommendation': 'Add H2 headings to structure your content and help search engines understand hierarchy.'
        })
        score_deductions += 3
    else:
        good.append({'category': 'Heading Structure', 'message': f'Page has {len(h2_tags)} H2 heading(s).'})

    # --- Image alt text ---
    images = scraped.get('images', [])
    images_without_alt = [img for img in images if not img.get('has_alt')]
    if images and len(images_without_alt) == len(images):
        issues.append({
            'category': 'Image Optimization',
            'severity': 'critical',
            'message': f'All {len(images)} images are missing alt attributes.',
            'recommendation': 'Add descriptive alt text to all images for accessibility and SEO.'
        })
        score_deductions += 8
    elif images_without_alt:
        pct = int(len(images_without_alt) / len(images) * 100)
        warnings.append({
            'category': 'Image Optimization',
            'severity': 'warning',
            'message': f'{len(images_without_alt)} of {len(images)} images ({pct}%) are missing alt attributes.',
            'recommendation': 'Add descriptive alt text to all images.'
        })
        score_deductions += 4
    elif images:
        good.append({'category': 'Image Optimization', 'message': f'All {len(images)} images have alt attributes.'})

    # --- Internal linking ---
    internal_links = scraped.get('internal_links', [])
    external_links = scraped.get('external_links', [])
    total_links = len(internal_links) + len(external_links)

    if not internal_links:
        warnings.append({
            'category': 'Internal Linking',
            'severity': 'warning',
            'message': 'No internal links found on this page.',
            'recommendation': 'Add internal links to help search engines crawl your site and keep users engaged.'
        })
        score_deductions += 5
    else:
        ratio = len(internal_links) / total_links if total_links else 1
        if ratio < 0.4:
            warnings.append({
                'category': 'Internal Linking',
                'severity': 'warning',
                'message': f'Low internal link ratio ({int(ratio*100)}%). Most links are external.',
                'recommendation': 'Increase the proportion of internal links to improve site crawlability.'
            })
            score_deductions += 3
        else:
            good.append({'category': 'Internal Linking', 'message': f'{len(internal_links)} internal links found.'})

    # --- Word count ---
    word_count = scraped.get('word_count', 0)
    if word_count < 300:
        warnings.append({
            'category': 'Content Length',
            'severity': 'warning',
            'message': f'Page has only {word_count} words. Thin content may rank poorly.',
            'recommendation': 'Add more high-quality content. Aim for at least 600-1000 words for informational pages.'
        })
        score_deductions += 5
    elif word_count < 600:
        warnings.append({
            'category': 'Content Length',
            'severity': 'warning',
            'message': f'Page has {word_count} words. More content could help rankings.',
            'recommendation': 'Consider expanding the content to at least 600-1000 words.'
        })
        score_deductions += 2
    else:
        good.append({'category': 'Content Length', 'message': f'Good content length: {word_count} words.'})

    # --- Schema markup ---
    if not scraped.get('has_schema'):
        warnings.append({
            'category': 'Structured Data',
            'severity': 'warning',
            'message': 'No schema.org structured data found.',
            'recommendation': 'Add JSON-LD structured data to help search engines understand your content.'
        })
        score_deductions += 3
    else:
        good.append({'category': 'Structured Data', 'message': 'Schema.org structured data detected.'})

    # --- Canonical ---
    if not scraped.get('canonical'):
        warnings.append({
            'category': 'Canonical URL',
            'severity': 'warning',
            'message': 'No canonical URL tag found.',
            'recommendation': 'Add a <link rel="canonical"> tag to prevent duplicate content issues.'
        })
        score_deductions += 3
    else:
        good.append({'category': 'Canonical URL', 'message': 'Canonical URL tag is present.'})

    # --- Viewport (mobile) ---
    if not scraped.get('has_viewport'):
        issues.append({
            'category': 'Mobile Optimization',
            'severity': 'critical',
            'message': 'No viewport meta tag found. Page may not be mobile-friendly.',
            'recommendation': 'Add <meta name="viewport" content="width=device-width, initial-scale=1">.'
        })
        score_deductions += 8
    else:
        good.append({'category': 'Mobile Optimization', 'message': 'Viewport meta tag is present.'})

    # --- Language ---
    if not scraped.get('lang'):
        warnings.append({
            'category': 'Accessibility & SEO',
            'severity': 'warning',
            'message': 'HTML lang attribute is missing.',
            'recommendation': 'Add a lang attribute to the <html> element (e.g., lang="en").'
        })
        score_deductions += 2
    else:
        good.append({'category': 'Accessibility & SEO', 'message': f'HTML lang attribute set to "{scraped["lang"]}".'})

    # --- Open Graph ---
    if not scraped.get('og_title') and not scraped.get('og_description'):
        warnings.append({
            'category': 'Social Media',
            'severity': 'warning',
            'message': 'No Open Graph tags found.',
            'recommendation': 'Add og:title, og:description, and og:image meta tags for better social sharing.'
        })
        score_deductions += 3
    else:
        good.append({'category': 'Social Media', 'message': 'Open Graph tags are present.'})

    # --- Page size ---
    page_size = scraped.get('page_size_bytes', 0)
    page_size_kb = page_size / 1024
    if page_size_kb > 500:
        warnings.append({
            'category': 'Page Size',
            'severity': 'warning',
            'message': f'Page size is {page_size_kb:.0f} KB. Large pages slow down load time.',
            'recommendation': 'Reduce HTML page size. Minify HTML, remove unused code, and compress images.'
        })
        score_deductions += 3
    else:
        good.append({'category': 'Page Size', 'message': f'Page HTML size is acceptable ({page_size_kb:.0f} KB).'})

    # --- Keyword analysis ---
    body_text = scraped.get('body_text', '')
    keywords = extract_top_keywords(body_text)

    # --- Score calculation ---
    overall_score = max(0, max_score - score_deductions)

    # --- Meta suggestions ---
    suggested_title, suggested_description = generate_meta_suggestions(scraped, keywords)

    return {
        'overall_score': overall_score,
        'issues': issues,
        'warnings': warnings,
        'good': good,
        'keywords': keywords,
        'suggested_title': suggested_title,
        'suggested_description': suggested_description,
        'stats': {
            'title_length': len(title),
            'meta_desc_length': len(meta_desc),
            'h1_count': len(h1_tags),
            'h2_count': len(h2_tags),
            'h3_count': len(scraped.get('h3_tags', [])),
            'image_count': len(images),
            'images_missing_alt': len(images_without_alt),
            'internal_link_count': len(internal_links),
            'external_link_count': len(external_links),
            'word_count': word_count,
            'page_size_kb': round(page_size_kb, 1),
        }
    }


def extract_top_keywords(text: str, top_n: int = 15) -> list:
    """Extract top keywords from body text using frequency analysis."""
    STOPWORDS = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
        'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'shall', 'can', 'it', 'its', 'this',
        'that', 'these', 'those', 'i', 'we', 'you', 'he', 'she', 'they', 'my',
        'our', 'your', 'their', 'as', 'if', 'so', 'not', 'no', 'than', 'then',
        'when', 'what', 'which', 'who', 'how', 'all', 'more', 'also', 'just',
        'up', 'out', 'about', 'into', 'over', 'after', 'under', 'again',
    }
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    filtered = [w for w in words if w not in STOPWORDS]
    counter = Counter(filtered)
    total = len(filtered) if filtered else 1
    results = []
    for word, count in counter.most_common(top_n):
        density = round((count / total) * 100, 2)
        results.append({'keyword': word, 'count': count, 'density': density})
    return results


def generate_meta_suggestions(scraped: dict, keywords: list) -> tuple:
    """Generate improved title and meta description suggestions."""
    title = scraped.get('title', '')
    meta_desc = scraped.get('meta_description', '')
    h1_tags = scraped.get('h1_tags', [])
    url = scraped.get('url', '')
    domain = urlparse(url).netloc.replace('www.', '').split('.')[0].capitalize()

    top_kw = [k['keyword'] for k in keywords[:3]] if keywords else []

    if not title and h1_tags:
        suggested_title = f"{h1_tags[0]} | {domain}"
    elif title and len(title) > 60:
        suggested_title = title[:57] + '...'
    elif title and len(title) < 30 and top_kw:
        suggested_title = f"{title} - {top_kw[0].capitalize()} | {domain}"
    else:
        suggested_title = title or (f"{h1_tags[0]} | {domain}" if h1_tags else f"Welcome to {domain}")

    if not meta_desc and top_kw:
        kw_phrase = ', '.join(top_kw[:2])
        suggested_description = (
            f"Discover everything about {kw_phrase} on {domain}. "
            f"Get expert insights, tips, and resources. Visit us today."
        )
    elif meta_desc and len(meta_desc) > 160:
        suggested_description = meta_desc[:157] + '...'
    elif meta_desc and len(meta_desc) < 70 and top_kw:
        kw_phrase = top_kw[0]
        suggested_description = (
            f"{meta_desc.rstrip('.')}. Learn more about {kw_phrase} and related topics on {domain}."
        )
    else:
        suggested_description = meta_desc or f"Explore {domain} for expert content and resources."

    return suggested_title[:60], suggested_description[:160]
