from conftest import register, login, add_transaction


def test_logout_revokes_copied_cookie(app, client):
    register(client)
    cookie = client.get_cookie('session').value
    client.post('/auth/logout')
    other = app.test_client()
    other.set_cookie('session', cookie)
    assert other.get('/dashboard').status_code == 302


def test_export_and_delete(client):
    register(client)
    add_transaction(client)
    data = client.get('/settings/export').get_json()
    assert len(data['transactions']) == 1
    assert 'password_hash' not in data['account']
    assert client.post('/settings/', data={'action':'delete','password':'wrong','confirm':'DELETE'}).status_code == 400
    assert client.post('/settings/', data={'action':'delete','password':'correct-horse','confirm':'DELETE'}).status_code == 302
    assert client.get('/settings/export').status_code == 302
    assert b'Incorrect email or password' in login(client).data


def test_password_change(client):
    register(client)
    assert client.post('/settings/', data={'action':'password','password':'correct-horse','new_password':'new-long-password'}).status_code == 302
    client.post('/auth/logout')
    assert b'Incorrect email or password' in login(client).data
    assert login(client,password='new-long-password').status_code == 302
