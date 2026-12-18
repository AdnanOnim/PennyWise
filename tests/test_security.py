from config import Config
from pennywise import create_app


def test_security_headers(client):
    response = client.get('/auth/login')
    assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']
    assert response.headers['Cache-Control'] == 'no-store'


def test_csrf_required(tmp_path):
    app = create_app(Config, database_path=str(tmp_path / 'csrf.sqlite'))
    assert app.test_client().post('/auth/login', data={}).status_code == 400


def test_account_rate_limit(app, client):
    app.config['TEST_RATE_LIMITS'] = True
    from pennywise.auth import allow_attempt
    for i in range(21):
        with app.test_request_context(environ_base={'REMOTE_ADDR': f'192.0.2.{i+1}'}):
            assert allow_attempt('login', 'same@example.com') == (i < 20)
