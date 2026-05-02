# SEO Audit Tool

A production-ready, full-stack SEO Audit Tool built with Flask. Enter any website URL and get a detailed SEO report covering technical SEO, on-page analysis, keyword insights, and performance metrics — all exportable as a PDF.

---

## Features

- **SEO Score (0–100)** — Weighted scoring based on real SEO checks
- **Technical SEO Checks** — Title tag, meta description, canonical URL, viewport, lang attribute, charset, Open Graph tags, schema markup
- **On-Page Analysis** — Heading structure (H1–H3), image alt attributes, internal/external link ratio, word count, page size
- **Keyword Extraction** — Top keywords by frequency and density from page body text
- **Meta Tag Suggestions** — AI-assisted improved title and meta description based on content
- **Performance Metrics** — Google PageSpeed Insights integration (FCP, LCP, CLS, TBT, Speed Index); falls back to server response time estimation if no API key is set
- **PDF Export** — Downloadable PDF report with full audit results
- **Audit History** — All past audits stored in SQLite and viewable in a history page
- **Background Processing** — Audits run in a background thread with a live loading indicator
- **Error Handling** — Graceful handling of timeouts, invalid URLs, and HTTP errors

---

## Tech Stack

| Layer       | Technology                        |
|-------------|-----------------------------------|
| Backend     | Python 3.11, Flask, Flask-SQLAlchemy |
| Database    | SQLite (via SQLAlchemy ORM)       |
| Scraping    | `requests`, `BeautifulSoup4`, `lxml` |
| PDF Reports | ReportLab                         |
| Frontend    | Jinja2 templates, Tailwind CSS (CDN) |
| Performance | Google PageSpeed Insights API v5  |

---

## Project Structure

```
artifacts/seo-tool/
├── app.py                  # Flask app, routes, background audit runner
├── modules/
│   ├── scraper.py          # HTML fetching and parsing (title, meta, headings, links, images)
│   ├── analyzer.py         # SEO scoring engine, keyword extraction, meta suggestions
│   ├── performance.py      # Google PageSpeed Insights API integration
│   └── utils.py            # PDF report generation, URL validation
├── templates/
│   ├── base.html           # Shared layout with nav and footer
│   ├── index.html          # Homepage with URL input form
│   ├── loading.html        # Animated loading screen (polls for completion)
│   ├── report.html         # Full SEO audit results dashboard
│   ├── history.html        # List of all past audits
│   └── error.html          # Error page for failed audits
└── README.md
```

---

## Setup & Running

### 1. Install dependencies

```bash
pip install flask flask-sqlalchemy requests beautifulsoup4 lxml reportlab python-dotenv gunicorn
```

### 2. Run the development server

```bash
cd artifacts/seo-tool
python app.py
```

The app will be available at `http://localhost:8080`.

### 3. (Optional) Enable Google PageSpeed Insights

Without an API key, the tool estimates performance from server response time. For full Lighthouse metrics (FCP, LCP, CLS, etc.):

1. Get a free API key from [Google Cloud Console](https://console.cloud.google.com/)
2. Enable the **PageSpeed Insights API**
3. Set the environment variable:

```bash
export PAGESPEED_API_KEY=your_api_key_here
```

---

## Environment Variables

| Variable           | Required | Description                                      |
|--------------------|----------|--------------------------------------------------|
| `SESSION_SECRET`   | Yes      | Flask session secret key                         |
| `PORT`             | No       | Server port (default: `8080`)                    |
| `PAGESPEED_API_KEY`| No       | Google PageSpeed Insights API key for full metrics |

---

## How It Works

1. User submits a URL on the homepage
2. A new audit record is created in SQLite with status `processing`
3. A background thread fetches and parses the page using `requests` + `BeautifulSoup`
4. The SEO analysis engine runs ~15 checks and calculates a weighted score
5. PageSpeed Insights is queried for performance data
6. Results are saved to the database and the user is redirected to the report
7. The report page shows score visualization, categorized issues, keyword density, and meta suggestions
8. The user can download a full PDF report at any time

---

## SEO Checks Performed

| Category             | Check                                              |
|----------------------|----------------------------------------------------|
| Title Tag            | Presence, length (ideal: 50–60 chars)              |
| Meta Description     | Presence, length (ideal: 150–160 chars)            |
| Heading Structure    | H1 count (exactly one), H2 presence               |
| Image Optimization   | Alt attribute coverage across all images           |
| Internal Linking     | Internal link count and ratio vs external links    |
| Content Length       | Word count (thin content warning under 300 words)  |
| Structured Data      | JSON-LD schema.org markup detection                |
| Canonical URL        | Presence of `<link rel="canonical">`               |
| Mobile Optimization  | Viewport meta tag presence                         |
| Language             | HTML `lang` attribute presence                     |
| Open Graph / Social  | og:title, og:description, og:image tags            |
| Page Size            | HTML payload size (warning over 500 KB)            |

---

