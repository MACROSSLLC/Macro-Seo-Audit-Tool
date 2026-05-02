import os
import threading
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

app = Flask(__name__)

app.config['SECRET_KEY'] = os.environ.get('SESSION_SECRET', 'dev-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///seo_audits.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

from modules.scraper import scrape_url
from modules.analyzer import analyze_seo
from modules.performance import get_pagespeed_metrics
from modules.utils import generate_pdf_report, validate_url

class AuditReport(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    url = db.Column(db.String(2048), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')
    seo_score = db.Column(db.Integer, nullable=True)
    report_data = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'url': self.url,
            'created_at': self.created_at.isoformat(),
            'status': self.status,
            'seo_score': self.seo_score,
            'report_data': json.loads(self.report_data) if self.report_data else None
        }

import json as _json

@app.template_filter('from_json')
def from_json_filter(value):
    try:
        return _json.loads(value)
    except Exception:
        return {}

with app.app_context():
    db.create_all()


@app.route('/')
def index():
    recent_audits = AuditReport.query.order_by(AuditReport.created_at.desc()).limit(5).all()
    return render_template('index.html', recent_audits=recent_audits)


@app.route('/audit', methods=['POST'])
def start_audit():
    url = request.form.get('url', '').strip()
    if not url:
        return render_template('index.html', error='Please enter a URL.', recent_audits=AuditReport.query.order_by(AuditReport.created_at.desc()).limit(5).all())

    is_valid, normalized_url = validate_url(url)
    if not is_valid:
        return render_template('index.html', error='Please enter a valid URL (e.g. https://example.com).', recent_audits=AuditReport.query.order_by(AuditReport.created_at.desc()).limit(5).all())

    audit = AuditReport(url=normalized_url, status='processing')
    db.session.add(audit)
    db.session.commit()

    thread = threading.Thread(target=run_audit_background, args=(app, audit.id, normalized_url))
    thread.daemon = True
    thread.start()

    return redirect(url_for('audit_loading', audit_id=audit.id))


@app.route('/audit/<int:audit_id>/loading')
def audit_loading(audit_id):
    audit = AuditReport.query.get_or_404(audit_id)
    return render_template('loading.html', audit=audit)


@app.route('/audit/<int:audit_id>/status')
def audit_status(audit_id):
    audit = AuditReport.query.get_or_404(audit_id)
    return jsonify({'status': audit.status, 'audit_id': audit.id})


@app.route('/audit/<int:audit_id>')
def audit_report(audit_id):
    audit = AuditReport.query.get_or_404(audit_id)
    if audit.status == 'processing':
        return redirect(url_for('audit_loading', audit_id=audit_id))
    if audit.status == 'failed':
        return render_template('error.html', audit=audit)
    report_data = json.loads(audit.report_data) if audit.report_data else {}
    return render_template('report.html', audit=audit, report=report_data)


@app.route('/audit/<int:audit_id>/download')
def download_report(audit_id):
    audit = AuditReport.query.get_or_404(audit_id)
    if audit.status != 'completed':
        return redirect(url_for('audit_report', audit_id=audit_id))
    report_data = json.loads(audit.report_data) if audit.report_data else {}
    pdf_path = generate_pdf_report(audit, report_data)
    return send_file(pdf_path, as_attachment=True, download_name=f'seo-report-{audit_id}.pdf')


@app.route('/history')
def history():
    audits = AuditReport.query.order_by(AuditReport.created_at.desc()).all()
    return render_template('history.html', audits=audits)


def run_audit_background(app, audit_id, url):
    with app.app_context():
        audit = AuditReport.query.get(audit_id)
        try:
            scraped = scrape_url(url)
            if not scraped['success']:
                audit.status = 'failed'
                audit.report_data = json.dumps({'error': scraped.get('error', 'Failed to fetch URL')})
                db.session.commit()
                return

            seo_results = analyze_seo(scraped)
            perf_results = get_pagespeed_metrics(url)

            report = {
                'url': url,
                'scraped': scraped,
                'seo': seo_results,
                'performance': perf_results,
                'generated_at': datetime.utcnow().isoformat()
            }

            audit.status = 'completed'
            audit.seo_score = seo_results.get('overall_score', 0)
            audit.report_data = json.dumps(report)
            db.session.commit()

        except Exception as e:
            audit.status = 'failed'
            audit.report_data = json.dumps({'error': str(e)})
            db.session.commit()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=False)
