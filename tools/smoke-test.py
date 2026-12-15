#!/usr/bin/env python3
"""
Smoke test webu na Clown CMS: veřejné stránky, přihlášení do administrace a načtení admin stránek.

Použití: python3 tools/smoke-test.py <email> <heslo> [base-url]

Výchozí adresa je http://<název adresáře webu>.localhost (tak web vystaví clown-dev).
Stránky /o-nas/ a /o-projektu/ vytvoří `bin/console clown:seed`.

Nette při chybě v šabloně často vrací HTTP 200 se zkrácenou odpovědí a Tracy obrazovkou,
proto se kromě stavového kódu kontroluje i obsah odpovědi.
"""
import http.cookiejar
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

email, password = sys.argv[1], sys.argv[2]
base = sys.argv[3] if len(sys.argv) > 3 else 'http://%s.localhost' % os.path.basename(os.getcwd())

opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
failures = []


def request(path, data=None):
    try:
        response = opener.open(urllib.request.Request(base + path, data=data))
        return response.status, response.geturl(), response.read().decode('utf-8', 'ignore')
    except urllib.error.HTTPError as error:
        return error.code, path, error.read().decode('utf-8', 'ignore')


def visible_text(html):
    html = re.sub(r'<(script|style).*?</\1>', '', html, flags=re.S)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def check(path, expected_status=200, expected_text=None, expect_layout=False):
    status, url, html = request(path)
    problems = []
    if status != expected_status:
        problems.append('stav %d (čekáno %d)' % (status, expected_status))
    if expected_status == 200 and 'id="tracy-bs"' in html:
        problems.append('v odpovědi je Tracy chyba')
    if expected_text and expected_text not in visible_text(html):
        problems.append('chybí text "%s"' % expected_text)
    if expect_layout and expected_status == 200 and '<html' not in html:
        # Nette umí vrátit HTTP 200 jen s obsahovým fragmentem bez <html>/layoutu
        # (bez výjimky, beze stopy) — viz AdminPresenter::formatLayoutTemplateFiles
        # fallback v clown-core. Kontrola textu samotná tohle neodhalí.
        problems.append('chybí <html> (stránka se vyrenderovala bez layoutu)')
    print('%-4s %s -> %d %s' % ('FAIL' if problems else 'ok', path, status, '; '.join(problems)))
    if problems:
        failures.append(path)
    return url, html


check('/', 200, 'Clown Web', expect_layout=True)
check('/o-nas/', 200, 'O nás')
check('/o-projektu/', 200, 'O projektu')
check('/neexistuje/', 404)
check('/admin/', 200, 'Vítejte v administraci', expect_layout=True)

url, html = request('/admin/login/')[1:]
form = re.search(r'<form[^>]*>.*?</form>', html, re.S).group(0)
fields = {}
for tag in re.findall(r'<input[^>]*>', form):
    name = re.search(r'name="([^"]*)"', tag)
    value = re.search(r'value="([^"]*)"', tag)
    if name:
        fields[name.group(1)] = value.group(1) if value else ''
fields['email'], fields['password'] = email, password
parsed = urllib.parse.urlparse(url)
request(parsed.path + ('?' + parsed.query if parsed.query else ''), urllib.parse.urlencode(fields).encode())

check('/admin/', 200, 'Počet stránek', expect_layout=True)
check('/admin/page/', 200, 'Seznam stránek', expect_layout=True)
check('/admin/page/create', 200, 'Přidat stránku', expect_layout=True)
check('/admin/page/update/1', 200, 'Upravit stránku', expect_layout=True)
check('/admin/profile/', 200, email, expect_layout=True)
check('/admin/profile/edit', 200, 'Změna hesla', expect_layout=True)
check('/preview/stranka/o-nas/', 200, 'Náhled stránky')
check('/admin/user/', 200, 'Seznam uživatelů', expect_layout=True)
check('/admin/user/create', 200, 'Vytvořit uživatele', expect_layout=True)
check('/admin/menu/', 200, 'Seznam menu', expect_layout=True)
check('/admin/menu/create', 200, 'Vytvořit nové menu', expect_layout=True)
check('/admin/menu-item/', 200, 'Seznam položek', expect_layout=True)
check('/admin/menu-item/create', 200, 'Vytvořit položku v menu', expect_layout=True)
check('/admin/packages/', 200, 'clown/core', expect_layout=True)
check('/admin/log/', 200, 'Log aktivit', expect_layout=True)

sys.exit(1 if failures else 0)
