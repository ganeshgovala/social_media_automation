"""
REST API endpoints for Privacy Policy, Terms of Service, and Data Deletion.
Run with: python api.py
"""

from flask import Flask, jsonify, request, render_template_string
from datetime import datetime
import os

app = Flask(__name__)

# HTML templates for rendering policies
PRIVACY_POLICY_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Privacy Policy - Social Media Automation</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', sans-serif;
            line-height: 1.6;
            color: #18120f;
            background-color: #f2f1ee;
            padding: 2rem;
            max-width: 900px;
            margin: 0 auto;
        }
        h1, h2 { font-family: 'Bricolage Grotesque', sans-serif; color: #18120f; }
        h1 { color: #ee5a3c; }
        .meta { color: #908a83; font-size: 0.9rem; }
        a { color: #ee5a3c; text-decoration: none; }
        a:hover { text-decoration: underline; }
        section { margin: 2rem 0; }
    </style>
</head>
<body>
    <h1>Privacy Policy</h1>
    <p class="meta">Last Updated: June 2026</p>
    
    <p>Social Media Automation ("we", "our", or "us") provides tools that allow users to create, schedule, and publish content to social media platforms.</p>
    
    <section>
        <h2>Information We Collect</h2>
        <p>When you use our platform, we may collect:</p>
        <ul>
            <li>Account information such as name and email address.</li>
            <li>Social media account information that you authorize us to access.</li>
            <li>Content, images, videos, captions, and scheduling information you create using our platform.</li>
            <li>Usage and analytics information related to platform activity.</li>
        </ul>
    </section>
    
    <section>
        <h2>How We Use Information</h2>
        <p>We use collected information to:</p>
        <ul>
            <li>Provide social media publishing and scheduling services.</li>
            <li>Authenticate users and connected social media accounts.</li>
            <li>Improve platform functionality and user experience.</li>
            <li>Comply with legal obligations.</li>
        </ul>
    </section>
    
    <section>
        <h2>Third-Party Services</h2>
        <p>Our platform integrates with third-party services including Meta (Facebook and Instagram), LinkedIn, and other social media platforms.</p>
        <p>Your use of these connected services is also governed by their respective privacy policies.</p>
    </section>
    
    <section>
        <h2>Data Storage and Security</h2>
        <p>We take reasonable measures to protect user data from unauthorized access, disclosure, alteration, or destruction.</p>
    </section>
    
    <section>
        <h2>Data Retention</h2>
        <p>We retain user data only as long as necessary to provide our services or comply with legal requirements.</p>
    </section>
    
    <section>
        <h2>User Rights</h2>
        <p>Users may request access, correction, or deletion of their personal information at any time.</p>
    </section>
    
    <section>
        <h2>Contact</h2>
        <p>For privacy-related inquiries, contact:</p>
        <p>Email: <a href="mailto:support@yourdomain.com">support@yourdomain.com</a></p>
    </section>
    
    <section>
        <h2>Changes to This Policy</h2>
        <p>We may update this Privacy Policy periodically. Continued use of the platform constitutes acceptance of any changes.</p>
    </section>
</body>
</html>
"""

TERMS_OF_SERVICE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Terms of Service - Social Media Automation</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', sans-serif;
            line-height: 1.6;
            color: #18120f;
            background-color: #f2f1ee;
            padding: 2rem;
            max-width: 900px;
            margin: 0 auto;
        }
        h1, h2 { font-family: 'Bricolage Grotesque', sans-serif; color: #18120f; }
        h1 { color: #ee5a3c; }
        .meta { color: #908a83; font-size: 0.9rem; }
        a { color: #ee5a3c; text-decoration: none; }
        a:hover { text-decoration: underline; }
        section { margin: 2rem 0; }
    </style>
</head>
<body>
    <h1>Terms of Service</h1>
    <p class="meta">Last Updated: June 2026</p>
    
    <p>Welcome to Social Media Automation.</p>
    <p>By accessing or using our platform, you agree to these Terms of Service.</p>
    
    <section>
        <h2>Service Description</h2>
        <p>Social Media Automation enables users to create, schedule, manage, and publish content on supported social media platforms.</p>
    </section>
    
    <section>
        <h2>User Responsibilities</h2>
        <p>You agree to:</p>
        <ul>
            <li>Provide accurate information.</li>
            <li>Comply with all applicable laws.</li>
            <li>Follow the terms and policies of connected social media platforms.</li>
            <li>Not use the platform for unlawful, harmful, misleading, or abusive activities.</li>
        </ul>
    </section>
    
    <section>
        <h2>Third-Party Platforms</h2>
        <p>Our services depend on third-party platforms such as Meta, Instagram, Facebook, LinkedIn, and others.</p>
        <p>We are not responsible for:</p>
        <ul>
            <li>Changes to third-party APIs.</li>
            <li>Account restrictions imposed by third parties.</li>
            <li>Downtime or interruptions caused by third-party services.</li>
        </ul>
    </section>
    
    <section>
        <h2>Content Ownership</h2>
        <p>Users retain ownership of content uploaded or created through the platform.</p>
        <p>You grant us limited permission to process and publish content solely for providing the requested services.</p>
    </section>
    
    <section>
        <h2>Limitation of Liability</h2>
        <p>The platform is provided "as is" without warranties of any kind.</p>
        <p>We shall not be liable for indirect, incidental, or consequential damages arising from the use of the platform.</p>
    </section>
    
    <section>
        <h2>Account Suspension</h2>
        <p>We reserve the right to suspend or terminate accounts that violate these terms.</p>
    </section>
    
    <section>
        <h2>Modifications</h2>
        <p>We may modify these terms from time to time. Continued use of the platform constitutes acceptance of updated terms.</p>
    </section>
    
    <section>
        <h2>Contact</h2>
        <p>For questions regarding these Terms:</p>
        <p>Email: <a href="mailto:support@yourdomain.com">support@yourdomain.com</a></p>
    </section>
</body>
</html>
"""

DATA_DELETION_INSTRUCTIONS_HTML = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Data Deletion Instructions - Social Media Automation</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen', 'Ubuntu', sans-serif;
            line-height: 1.6;
            color: #18120f;
            background-color: #f2f1ee;
            padding: 2rem;
            max-width: 900px;
            margin: 0 auto;
        }
        h1, h2 { font-family: 'Bricolage Grotesque', sans-serif; color: #18120f; }
        h1 { color: #ee5a3c; }
        .meta { color: #908a83; font-size: 0.9rem; }
        a { color: #ee5a3c; text-decoration: none; }
        a:hover { text-decoration: underline; }
        section { margin: 2rem 0; }
        .steps {
            background: white;
            padding: 1.5rem;
            border-radius: 12px;
            margin: 1.5rem 0;
            border-left: 4px solid #ee5a3c;
        }
        .steps ol {
            margin: 1rem 0;
            padding-left: 1.5rem;
        }
        .steps li {
            margin: 0.75rem 0;
        }
        .warning { background-color: #fbefd6; padding: 1rem; border-radius: 8px; border-left: 4px solid #e2940f; margin: 1.5rem 0; }
        code {
            background-color: #f5f5f5;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-family: 'Monaco', 'Courier New', monospace;
        }
    </style>
</head>
<body>
    <h1>Data Deletion Instructions</h1>
    <p class="meta">Last Updated: June 2026</p>
    
    <p>Users may request deletion of their account and associated data at any time.</p>
    
    <section>
        <h2>How to Request Deletion</h2>
        <p>To request deletion of your data:</p>
        <div class="steps">
            <ol>
                <li>Send an email to <a href="mailto:support@yourdomain.com">support@yourdomain.com</a></li>
                <li>Use the subject line <code>Data Deletion Request</code></li>
                <li>Include the email address associated with your account</li>
            </ol>
        </div>
    </section>
    
    <section>
        <h2>What Will Be Deleted</h2>
        <p>Upon verification, we will delete:</p>
        <ul>
            <li>User account information.</li>
            <li>Connected social media account information.</li>
            <li>Scheduled posts.</li>
            <li>Generated content stored on our platform.</li>
            <li>Associated user data that is no longer required for legal or operational purposes.</li>
        </ul>
    </section>
    
    <section>
        <h2>Processing Time</h2>
        <p>Data deletion requests are typically processed within 30 days.</p>
    </section>
    
    <section>
        <h2>Retained Information</h2>
        <p>Certain information may be retained where required by law, security obligations, fraud prevention requirements, or legitimate business purposes.</p>
    </section>
    
    <section class="warning">
        <strong>⚠️ Important:</strong> Data deletion is permanent and cannot be reversed. We recommend backing up any important information before submitting your deletion request.
    </section>
    
    <section>
        <h2>Contact</h2>
        <p>For questions regarding data deletion:</p>
        <p>Email: <a href="mailto:support@yourdomain.com">support@yourdomain.com</a></p>
    </section>
</body>
</html>
"""


@app.route('/privacy-policy', methods=['GET'])
def privacy_policy():
    """
    GET /privacy-policy
    Returns the privacy policy as HTML.
    """
    return app.response_class(
        response=PRIVACY_POLICY_HTML,
        status=200,
        mimetype='text/html'
    )


@app.route('/api/privacy-policy', methods=['GET'])
def privacy_policy_json():
    """
    GET /api/privacy-policy
    Returns the privacy policy as JSON.
    """
    return jsonify({
        'title': 'Privacy Policy',
        'last_updated': 'June 2026',
        'url': '/privacy-policy',
        'content': 'Social Media Automation ("we", "our", or "us") provides tools that allow users to create, schedule, and publish content to social media platforms.'
    }), 200


@app.route('/terms-of-service', methods=['GET'])
def terms_of_service():
    """
    GET /terms-of-service
    Returns the terms of service as HTML.
    """
    return app.response_class(
        response=TERMS_OF_SERVICE_HTML,
        status=200,
        mimetype='text/html'
    )


@app.route('/api/terms-of-service', methods=['GET'])
def terms_of_service_json():
    """
    GET /api/terms-of-service
    Returns the terms of service as JSON.
    """
    return jsonify({
        'title': 'Terms of Service',
        'last_updated': 'June 2026',
        'url': '/terms-of-service',
        'content': 'By accessing or using our platform, you agree to these Terms of Service.'
    }), 200


@app.route('/data-deletion', methods=['GET'])
def data_deletion_page():
    """
    GET /data-deletion
    Returns the data deletion request form as HTML.
    """
    return app.response_class(
        response=DATA_DELETION_INSTRUCTIONS_HTML,
        status=200,
        mimetype='text/html'
    )


@app.route('/api/request-data-deletion', methods=['GET', 'POST'])
def request_data_deletion():
    """
    GET/POST /api/request-data-deletion
    
    Returns information about how to request data deletion.
    Data deletion requests must be submitted via email to support@yourdomain.com
    with the subject line "Data Deletion Request" and the email address associated 
    with the account to be deleted.
    """
    return jsonify({
        'title': 'Data Deletion Request',
        'message': 'To request data deletion, please send an email to support@yourdomain.com',
        'instructions': {
            'step_1': 'Send an email to support@yourdomain.com',
            'step_2': 'Use the subject line "Data Deletion Request"',
            'step_3': 'Include the email address associated with your account'
        },
        'processing_time': '30 days',
        'contact': 'support@yourdomain.com'
    }), 200


@app.route('/api/legal', methods=['GET'])
def legal_endpoints():
    """
    GET /api/legal
    Returns a summary of all legal endpoints.
    """
    return jsonify({
        'endpoints': {
            'privacy_policy_html': {
                'method': 'GET',
                'url': '/privacy-policy',
                'description': 'Returns the privacy policy as HTML'
            },
            'privacy_policy_json': {
                'method': 'GET',
                'url': '/api/privacy-policy',
                'description': 'Returns the privacy policy as JSON'
            },
            'terms_of_service_html': {
                'method': 'GET',
                'url': '/terms-of-service',
                'description': 'Returns the terms of service as HTML'
            },
            'terms_of_service_json': {
                'method': 'GET',
                'url': '/api/terms-of-service',
                'description': 'Returns the terms of service as JSON'
            },
            'data_deletion_page': {
                'method': 'GET',
                'url': '/data-deletion',
                'description': 'Returns the data deletion request form as HTML'
            },
            'data_deletion_request': {
                'method': 'GET/POST',
                'url': '/api/request-data-deletion',
                'description': 'Get information on how to request data deletion via email'
            }
        }
    }), 200


@app.route('/health', methods=['GET'])
def health_check():
    """
    GET /health
    Health check endpoint.
    """
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat()
    }), 200


if __name__ == '__main__':
    # Check if Flask is installed
    try:
        from flask import Flask
    except ImportError:
        print("Flask is not installed. Please install it with: pip install flask")
        exit(1)
    
    print("Starting Social Media Automation API Server...")
    print("=" * 60)
    print("Available Endpoints:")
    print("  • GET  /privacy-policy             (HTML)")
    print("  • GET  /api/privacy-policy         (JSON)")
    print("  • GET  /terms-of-service           (HTML)")
    print("  • GET  /api/terms-of-service       (JSON)")
    print("  • GET  /data-deletion              (HTML Instructions)")
    print("  • GET/POST /api/request-data-deletion  (Email-based deletion)")
    print("  • GET  /api/legal                  (Endpoints summary)")
    print("  • GET  /health                     (Health check)")
    print("=" * 60)
    print("Server running on http://localhost:5000")
    print("Visit http://localhost:5000/api/legal for full documentation")
    print("=" * 60)
    
    # Debug mode only when explicitly requested; never in production.
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1", port=int(os.getenv("FLASK_PORT", "5000")))
