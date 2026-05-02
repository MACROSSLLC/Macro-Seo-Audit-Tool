import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re


HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept-Language': 'en-US,en;q=0.9',
}


def scrape_url(url: str, timeout: int = 15) -> dict:
    """
    Fetch and parse a URL, extracting all SEO-relevant elements.
    Returns a structured dict with success flag and parsed data.
    """
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        response.raise_for_status()
    except requests.exceptions.Timeout:
        return {'success': False, 'error': 'Request timed out. The site took too long to respond.'}
    except requests.exceptions.ConnectionError:
        return {'success': False, 'error': 'Could not connect to the URL. Check the address and try again.'}
    except requests.exceptions.HTTPError as e:
        return {'success': False, 'error': f'HTTP error: {e.response.status_code} {e.response.reason}'}
    except Exception as e:
        return {'success': False, 'error': str(e)}

    soup = BeautifulSoup(response.text, 'lxml')
    base_domain = urlparse(url).netloc

    title_tag = soup.find('title')
    title = title_tag.get_text(strip=True) if title_tag else ''

    meta_desc_tag = soup.find('meta', attrs={'name': re.compile(r'^description$', re.I)})
    meta_description = meta_desc_tag.get('content', '').strip() if meta_desc_tag else ''

    meta_robots_tag = soup.find('meta', attrs={'name': re.compile(r'^robots$', re.I)})
    meta_robots = meta_robots_tag.get('content', '').lower() if meta_robots_tag else ''

    canonical_tag = soup.find('link', rel='canonical')
    canonical = canonical_tag.get('href', '') if canonical_tag else ''

    og_title = _get_meta_property(soup, 'og:title')
    og_description = _get_meta_property(soup, 'og:description')
    og_image = _get_meta_property(soup, 'og:image')
    twitter_card = _get_meta_property(soup, 'twitter:card')

    h1_tags = [h.get_text(strip=True) for h in soup.find_all('h1')]
    h2_tags = [h.get_text(strip=True) for h in soup.find_all('h2')]
    h3_tags = [h.get_text(strip=True) for h in soup.find_all('h3')]

    images = []
    for img in soup.find_all('img'):
        images.append({
            'src': img.get('src', ''),
            'alt': img.get('alt', ''),
            'has_alt': bool(img.get('alt', '').strip())
        })

    internal_links = []
    external_links = []
    for a in soup.find_all('a', href=True):
        href = a['href'].strip()
        if not href or href.startswith('#') or href.startswith('javascript:'):
            continue
        absolute = urljoin(url, href)
        parsed = urlparse(absolute)
        text = a.get_text(strip=True)
        link_info = {'href': absolute, 'text': text, 'rel': a.get('rel', [])}
        if parsed.netloc == base_domain or not parsed.netloc:
            internal_links.append(link_info)
        else:
            external_links.append(link_info)

    body_text = _extract_body_text(soup)
    word_count = len(body_text.split()) if body_text else 0

    schema_tags = soup.find_all('script', attrs={'type': 'application/ld+json'})
    has_schema = len(schema_tags) > 0

    viewport_tag = soup.find('meta', attrs={'name': 'viewport'})
    has_viewport = viewport_tag is not None

    charset_tag = soup.find('meta', attrs={'charset': True})
    has_charset = charset_tag is not None

    lang_attr = soup.find('html').get('lang', '') if soup.find('html') else ''

    return {
        'success': True,
        'url': url,
        'final_url': response.url,
        'status_code': response.status_code,
        'html': response.text,
        'title': title,
        'meta_description': meta_description,
        'meta_robots': meta_robots,
        'canonical': canonical,
        'og_title': og_title,
        'og_description': og_description,
        'og_image': og_image,
        'twitter_card': twitter_card,
        'h1_tags': h1_tags,
        'h2_tags': h2_tags,
        'h3_tags': h3_tags,
        'images': images,
        'internal_links': internal_links,
        'external_links': external_links,
        'body_text': body_text,
        'word_count': word_count,
        'has_schema': has_schema,
        'has_viewport': has_viewport,
        'has_charset': has_charset,
        'lang': lang_attr,
        'page_size_bytes': len(response.content),
        'response_time_ms': int(response.elapsed.total_seconds() * 1000),
    }


def _get_meta_property(soup, property_name: str) -> str:
    tag = soup.find('meta', property=property_name)
    if not tag:
        tag = soup.find('meta', attrs={'name': property_name})
    return tag.get('content', '').strip() if tag else ''


def _extract_body_text(soup: BeautifulSoup) -> str:
    for tag in soup(['script', 'style', 'noscript', 'nav', 'footer', 'header']):
        tag.decompose()
    return ' '.join(soup.get_text(separator=' ').split())
