import requests
import os


PAGESPEED_API_KEY = os.environ.get('PAGESPEED_API_KEY', '')
PAGESPEED_URL = 'https://www.googleapis.com/pagespeedonline/v5/runPagespeed'


def get_pagespeed_metrics(url: str) -> dict:
    """
    Fetch Google PageSpeed Insights metrics for a URL.
    Falls back to estimated metrics if API key is not set.
    """
    if not PAGESPEED_API_KEY:
        return _estimate_performance_metrics(url)

    try:
        params = {
            'url': url,
            'key': PAGESPEED_API_KEY,
            'strategy': 'mobile',
            'category': ['performance', 'seo', 'accessibility', 'best-practices']
        }
        response = requests.get(PAGESPEED_URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        return _parse_pagespeed_response(data)
    except Exception as e:
        return {
            'available': False,
            'error': f'PageSpeed API error: {str(e)}',
            'note': 'Add your PAGESPEED_API_KEY secret to enable real performance data.'
        }


def _parse_pagespeed_response(data: dict) -> dict:
    """Parse the PageSpeed Insights API response into a clean structure."""
    categories = data.get('lighthouseResult', {}).get('categories', {})
    audits = data.get('lighthouseResult', {}).get('audits', {})

    def score(cat):
        return int((categories.get(cat, {}).get('score', 0) or 0) * 100)

    def audit_display(key):
        a = audits.get(key, {})
        return a.get('displayValue', 'N/A')

    def audit_score(key):
        a = audits.get(key, {})
        s = a.get('score')
        return int(s * 100) if s is not None else None

    return {
        'available': True,
        'strategy': 'mobile',
        'scores': {
            'performance': score('performance'),
            'seo': score('seo'),
            'accessibility': score('accessibility'),
            'best_practices': score('best-practices'),
        },
        'metrics': {
            'fcp': audit_display('first-contentful-paint'),
            'lcp': audit_display('largest-contentful-paint'),
            'tbt': audit_display('total-blocking-time'),
            'cls': audit_display('cumulative-layout-shift'),
            'speed_index': audit_display('speed-index'),
            'tti': audit_display('interactive'),
        },
        'opportunities': _extract_opportunities(audits),
    }


def _extract_opportunities(audits: dict) -> list:
    """Extract improvement opportunities from audit results."""
    opportunity_keys = [
        'render-blocking-resources',
        'unused-css-rules',
        'unused-javascript',
        'uses-optimized-images',
        'uses-webp-images',
        'uses-text-compression',
        'uses-responsive-images',
        'efficient-animated-content',
        'offscreen-images',
    ]
    opportunities = []
    for key in opportunity_keys:
        audit = audits.get(key, {})
        if audit and audit.get('score') is not None and audit['score'] < 0.9:
            savings = audit.get('details', {}).get('overallSavingsMs', 0)
            opportunities.append({
                'title': audit.get('title', key),
                'description': audit.get('description', ''),
                'savings_ms': int(savings) if savings else None,
                'score': int((audit.get('score') or 0) * 100),
            })
    return opportunities


def _estimate_performance_metrics(url: str) -> dict:
    """
    Provide basic performance estimation using direct HTTP request timing.
    Used as a fallback when no PageSpeed API key is configured.
    """
    import time
    try:
        headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            )
        }
        start = time.time()
        resp = requests.get(url, headers=headers, timeout=10)
        elapsed_ms = int((time.time() - start) * 1000)
        page_size_kb = len(resp.content) / 1024

        if elapsed_ms < 500:
            perf_score = 95
        elif elapsed_ms < 1000:
            perf_score = 80
        elif elapsed_ms < 2000:
            perf_score = 65
        elif elapsed_ms < 3000:
            perf_score = 45
        else:
            perf_score = 25

        return {
            'available': True,
            'strategy': 'estimated',
            'note': 'These are estimated metrics based on server response time. Add a PAGESPEED_API_KEY secret for full Lighthouse data.',
            'scores': {
                'performance': perf_score,
                'seo': None,
                'accessibility': None,
                'best_practices': None,
            },
            'metrics': {
                'server_response_time_ms': elapsed_ms,
                'page_size_kb': round(page_size_kb, 1),
                'fcp': f'~{elapsed_ms + 200}ms (estimated)',
                'lcp': f'~{elapsed_ms + 500}ms (estimated)',
                'tbt': 'N/A',
                'cls': 'N/A',
                'speed_index': 'N/A',
                'tti': 'N/A',
            },
            'opportunities': [],
        }
    except Exception as e:
        return {
            'available': False,
            'error': str(e),
            'note': 'Could not fetch performance data.'
        }
