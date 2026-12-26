# python3 tests/fix302_test.py — ca thử bản 3.0.2 (sửa kết quả rà soát 2026-12-26), bản Soul trên máy giả lập điện thoại
# Kho GM giả nằm trong bộ nhớ trang (nạp một lần lúc mở), nên đo được thời gian thật của app.
import json, os, sys, threading, http.server, socketserver
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.abspath(__file__)); APP = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, 'out'); os.makedirs(OUT, exist_ok=True)
USERJS = open(os.environ.get('SDT_USERJS') or os.path.join(APP, 'soul', 'dist', 'so-dau-trang.dev.user.js'), encoding='utf-8').read()
APPJS = open(os.path.join(APP, 'so-dau-trang-app.js'), encoding='utf-8').read()
PORT = int(os.environ.get('PORT', '8860')); L = f'http://localhost:{PORT}'
GM = {}; PAGES = {}
VP = '<meta name="viewport" content="width=device-width,initial-scale=1">'
TRANG = '<!DOCTYPE html><html lang="vi">%s<title>Trang mẫu</title><body style="margin:16px"><h1>Trang mẫu</h1>' + '<p>Nội dung mẫu đủ dài để cuộn trang.</p>' * 60 + '</body></html>'
PAGES['/m.html'] = PAGES['/m2.html'] = TRANG % VP
PAGES['/rong.html'] = TRANG % '' + '<p style="width:900px">Trang kiểu cũ dựng cho máy tính</p>'
PAGES['/app.js'] = '// SDT_APP 9.9.9\n' + APPJS.split('\n', 1)[1]

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _s(self, b, t='application/json', c=200):
        self.send_response(c); self.send_header('Content-Type', t); self.send_header('Access-Control-Allow-Origin', '*'); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/__all': return self._s(json.dumps(GM).encode())
        if p in PAGES: return self._s(PAGES[p].encode(), 'text/html; charset=utf-8')
        self._s(b'', c=404)
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if d.get('v') is None: GM.pop(d['k'], None)
        else: GM[d['k']] = d['v']
        self._s(b'ok')
class Srv(socketserver.ThreadingMixIn, socketserver.TCPServer): allow_reuse_address = True; daemon_threads = True
threading.Thread(target=Srv(('0.0.0.0', PORT), H).serve_forever, daemon=True).start()

INIT = """window.__SDT_TEST__ = true; window.__SDT_LOADER_TEST__ = { url: '%s/app.js', autoCheck: false };
(function () {
  const x = new XMLHttpRequest(); x.open('GET', '%s/__all', false); x.send(); const M = JSON.parse(x.responseText);
  const post = (k, v) => { const r = new XMLHttpRequest(); r.open('POST', '%s/__set', false); r.send(JSON.stringify({ k, v })); };
  window.__reads = 0; window.GM_getValue = (k, d) => { window.__reads++; return k in M ? M[k] : d; };
  window.GM_setValue = (k, v) => { M[k] = v; post(k, v); };
  window.GM_deleteValue = k => { delete M[k]; post(k, null); };
  window.GM_listValues = () => Object.keys(M);
  window.GM_openInTab = () => {}; window.GM_setClipboard = () => {};
  window.__menu = {}; window.GM_registerMenuCommand = (n, f) => { window.__menu[n] = f; };
})();
window.addEventListener('DOMContentLoaded', function () {
""" % (L, L, L) + USERJS + "\n});"
SH = 'window.__SDT_SOUL__.shadow'

kq, notes, errs = {}, {}, []
def ok(name, cond, info=''):
    kq[name] = bool(cond); notes[name] = str(info)[:400]
    print(('QUA   ' if cond else 'TRƯỢT ') + name + ('' if cond else '  ← ' + str(info)[:400]), flush=True)
def T(pg, t): return pg.locator(f'[data-test="{t}"]')
def W(pg, n=250): pg.wait_for_timeout(n)
def bm(i, t, u, f=None, tags=()): return {'id': i, 'title': t, 'url': u, 'urlKey': u.split('//')[1], 'folderId': f, 'tags': list(tags), 'createdAt': 1780000000000, 'updatedAt': 1780000000000, 'order': 1}
D = {'version': 2, 'folders': [{'id': 'F1', 'name': 'Phim', 'parentId': None, 'createdAt': 1, 'order': 0}],
     'bookmarks': [bm('a', 'Conan tập 1', 'https://x.vn/1', 'F1', ['anime', 'hay']), bm('b', 'Kid 1412', 'https://x.vn/2', 'F1'), bm('c', 'Nấu ăn', 'https://y.vn/3')], 'tagColors': {}}
def big(n): return {'version': 2, 'folders': D['folders'], 'tagColors': {}, 'bookmarks': [dict(bm(f'n{i}', f'Bài viết mẫu số {i} có tên khá dài để xuống dòng', f'https://trang{i % 50}.vn/{i}', None, ['mẫu'] if i % 3 else []), createdAt=1780000000000 - i, order=i) for i in range(n)]}

def ready(pg, path):
    pg.goto(L + path); pg.wait_for_selector('[data-test="soul-ribbon"]', state='attached'); W(pg, 200)
def fresh(b, path='/m.html', w=390, data=D):
    GM.clear(); GM.update({'sdt_kho_imported': '{"at":1,"n":1}', 'sdt_kho_import_seen': '1'})
    c = b.new_context(viewport={'width': w, 'height': 844}, has_touch=True, is_mobile=True, locale='vi-VN', timezone_id='Asia/Ho_Chi_Minh'); c.add_init_script(INIT)
    pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: m.type == 'error' and '404' not in m.text and errs.append(m.text))
    ready(pg, '/m2.html'); pg.evaluate('async d => { await window.__SDT_SOUL__.store.replaceAll(d); }', data); ready(pg, path); return c, pg
def mgr(pg): pg.evaluate('() => window.__SDT_SOUL__.openManager()'); pg.wait_for_selector('.ovl.ready', state='attached'); W(pg, 300)
def sheet(pg): pg.evaluate('() => window.__SDT_SOUL__.openSheet()'); W(pg, 350)
def is_mgr(pg): return pg.evaluate(f'!{SH}.querySelector(".ovl").hidden')
def dialogs(pg): return pg.evaluate(f'[...{SH}.querySelectorAll("dialog[open]")].map(d => d.dataset.test)')
def is_drawer(pg): return pg.evaluate(f'{SH}.querySelector(".ovl").classList.contains("drawer-open")')
def back(pg): pg.evaluate('() => { history.back(); }'); W(pg, 350)
def tap(pg, sel): T(pg, sel).first.tap(); W(pg, 300)
def rect(pg, sel): return pg.evaluate(f's => {{ const r = {SH}.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }}', sel)
def chips(pg): return [e.get_attribute('data-key') for e in T(pg, 'cond-chip').all()]
def file(pg): return pg.url.split('/')[-1]

def t_back(b):
    c, pg = fresh(b); mgr(pg)
    tap(pg, 'btn-drawer'); a = is_drawer(pg); back(pg); r = (a, is_mgr(pg), is_drawer(pg))
    ok('CT-193 Back khi mở ngăn thư mục: chỉ đóng ngăn, trình quản lý còn', r == (True, True, False), r)
    tap(pg, 'btn-more'); tap(pg, 'menu-backup'); back(pg); r = (is_mgr(pg), dialogs(pg))
    ok('CT-193 Back khi mở hộp Sao lưu: chỉ đóng hộp', r == (True, []), r)
    tap(pg, 'btn-filter'); back(pg); r1 = (is_mgr(pg), dialogs(pg)); back(pg); r2 = (is_mgr(pg), dialogs(pg), file(pg)); back(pg); r3 = file(pg)
    ok('CT-193 Back ba lần liền: đóng hộp → đóng trình quản lý → rời trang, không hộp mồ côi', (r1, r2, r3) == ((True, []), (False, [], 'm.html'), 'm2.html'), (r1, r2, r3))
    ready(pg, '/m.html'); mgr(pg); tap(pg, 'btn-drawer'); tap(pg, 'btn-drawer-close'); tap(pg, 'btn-close-manager'); W(pg, 300); x = is_mgr(pg); back(pg)
    ok('CT-193 đóng bằng nút X: không để lại bước Back thừa', (x, file(pg)) == (False, 'm2.html'), (x, file(pg)))
    ready(pg, '/m.html'); mgr(pg); tap(pg, 'btn-filter'); sheet(pg); r = (is_mgr(pg), dialogs(pg))
    ok('CT-193 mở bảng lưu từ menu khi đang có hộp Lọc: hộp Lọc không sót lại', r == (False, ['soul-sheet']), r)
    c.close()

def t_dirty(b):
    c, pg = fresh(b); sheet(pg); T(pg, 'popup-title').fill('Tên vừa gõ')
    f, s = rect(pg, '.p-foot'), rect(pg, '.psheet'); pg.touchscreen.tap(195, (f[3] + s[3]) / 2 + 8); W(pg, 300)
    r = (dialogs(pg), T(pg, 'popup-title').input_value())
    ok('CT-194 chạm khoảng trắng đáy bảng lưu: bảng còn, chữ còn', r == (['soul-sheet'], 'Tên vừa gõ'), r)
    pg.touchscreen.tap(195, 20); W(pg, 300); r = dialogs(pg)
    if r == ['soul-sheet', 'dlg-discard']: tap(pg, 'dlg-cancel')
    ok('CT-194 chạm nền tối khi gõ dở: hỏi, "Gõ tiếp" giữ chữ', r == ['soul-sheet', 'dlg-discard'] and dialogs(pg) == ['soul-sheet'] and T(pg, 'popup-title').input_value() == 'Tên vừa gõ', r)
    if dialogs(pg): pg.touchscreen.tap(195, 20); W(pg, 300)
    if 'dlg-discard' in dialogs(pg): tap(pg, 'dlg-ok')
    r = dialogs(pg); sheet(pg); v = T(pg, 'popup-title').input_value(); pg.touchscreen.tap(195, 20); W(pg, 300)
    ok('CT-194 "Bỏ" thì đóng; chưa gõ gì thì chạm nền đóng ngay', (r, v, dialogs(pg)) == ([], 'Trang mẫu', []), (r, v, dialogs(pg)))
    mgr(pg); tap(pg, 'fab-add'); T(pg, 'bm-title').fill('Gõ dở'); a, s = rect(pg, '[data-test=dlg-editor] .dlg-actions'), rect(pg, '[data-test=dlg-editor]')
    pg.touchscreen.tap(195, (a[3] + s[3]) / 2 + 4); W(pg, 300); r1 = dialogs(pg); back(pg); r2 = dialogs(pg)
    if 'dlg-discard' in r2: tap(pg, 'dlg-cancel')
    r3 = T(pg, 'bm-title').input_value() if T(pg, 'bm-title').count() else None
    ok('CT-194 hộp Thêm/Sửa: chạm đáy không đóng; Back khi gõ dở thì hỏi', (r1, r2, r3) == (['dlg-editor'], ['dlg-editor', 'dlg-discard'], 'Gõ dở'), (r1, r2, r3))
    if T(pg, 'bm-cancel').count(): tap(pg, 'bm-cancel')
    ok('CT-194 nút Hủy vẫn đóng ngay', dialogs(pg) == [], dialogs(pg)); c.close()
    c, pg = fresh(b); sheet(pg); T(pg, 'popup-title').fill('Gõ dở'); pg.evaluate(f'() => {SH}.activeElement.blur()')
    other = """() => { const m = JSON.parse(GM_getValue('sdt_meta')); m.rev++; m.writer = 'tab-khac'; GM_setValue('sdt_meta', JSON.stringify(m)); window.dispatchEvent(new Event('focus')); }"""
    pg.evaluate(other); W(pg, 300); r = T(pg, 'popup-title').input_value()
    ok('CT-199 tab khác vừa lưu: bảng đang gõ dở không bị vẽ lại', r == 'Gõ dở', r); c.close()

def t_match(b):
    c, pg = fresh(b); mgr(pg); tap(pg, 'btn-filter'); T(pg, 'filter-regex').set_checked(True, force=True); T(pg, 'filter-case').set_checked(True, force=True); tap(pg, 'filter-apply')
    T(pg, 'search-input').fill('Conan|Kid'); W(pg, 400); n = T(pg, 'list-item').count(); tap(pg, 'item-path'); W(pg, 500)
    r = (n, T(pg, 'view-title').inner_text(), T(pg, 'search-input').input_value(), chips(pg), json.loads(GM['sdt_ui'])['mgr'].get('match'))
    ok('CT-195 chạm đường dẫn thư mục ở kết quả: vào thư mục, còn nhớ Regex + Hoa thường', r == (2, 'Phim', '', ['regex', 'case'], {'caseSensitive': True, 'phrase': False, 'regex': True}), r); c.close()

def t_ui(b):
    out = {}
    for w in (320, 360, 390):
        c, pg = fresh(b, w=w); mgr(pg)
        ph = pg.evaluate(f"""() => {{ const i = {SH}.querySelector('#search'), cs = getComputedStyle(i), x = document.createElement('canvas').getContext('2d'); x.font = cs.font;
          return [Math.ceil(Math.max(...['Tìm dấu trang', 'Tìm đúng cụm', 'Tìm bằng regex'].map(t => x.measureText(t).width))), i.offsetWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)]; }}""")
        tap(pg, 'btn-more'); tap(pg, 'menu-backup')
        o = pg.evaluate(f"""() => {{ const d = {SH}.querySelector('[data-test=dlg-backup] .dlg-body'); return [d.scrollWidth, d.clientWidth, Math.max(...[...d.querySelectorAll('button,p')].map(e => Math.round(e.getBoundingClientRect().right)))]; }}""")
        out[w] = (ph, o); c.close()
    ok('CT-196 màn Sao lưu không tràn ngang ở 320, 360, 390px', all(o[0] <= o[1] and o[2] <= w - 20 for w, (_, o) in out.items()), out)
    ok('CT-203 chữ gợi ý ô tìm đủ chỗ ở 360, 390px', all(out[w][0][0] <= out[w][0][1] for w in (360, 390)), {w: v[0] for w, v in out.items()})
    c, pg = fresh(b); mgr(pg); tap(pg, 'btn-drawer'); tap(pg, 'folder-all')
    hit = pg.evaluate(f"""() => {{ const S = {SH}, out = {{}};
      for (const t of ['item-path', 'item-tag']) {{ const e = S.querySelector('[data-test=' + t + ']'), r = e.getBoundingClientRect(), x = r.left + r.width / 2; let a = r.top + r.height / 2, z = a;
        while (S.elementFromPoint(x, a - 1) === e || e.contains(S.elementFromPoint(x, a - 1))) a--; while (S.elementFromPoint(x, z + 1) === e || e.contains(S.elementFromPoint(x, z + 1))) z++; out[t] = Math.round(z - a); }} return out; }}""")
    ok('CT-202 vùng chạm đường dẫn và nhãn trong danh sách cao ≥ 34px', min(hit.values()) >= 34, hit)
    tap(pg, 'row-menu'); r = pg.evaluate(f"[...{SH}.querySelectorAll('.menu-hint')].filter(e => e.getClientRects().length).length")
    ok('CT-204 menu trên điện thoại không hiện phím tắt', r == 0 and T(pg, 'm-cut').is_visible(), r); c.close()

def t_wide(b):
    c, pg = fresh(b, '/rong.html'); s = pg.evaluate('visualViewport.scale'); r = rect(pg, '.rib'); w = pg.evaluate('document.documentElement.clientWidth')
    real = [round(v * s, 1) for v in (r[2] - r[0], r[3] - r[1], w - r[2])]
    ok('CT-197 trang kiểu cũ (980px): nút ruy băng 44×58 thật, sát mép phải', abs(real[0] - 44) <= 2 and abs(real[1] - 58) <= 2 and abs(real[2]) <= 1, real)
    x, y = (r[0] + r[2]) / 2 * s, (r[1] + r[3]) / 2 * s
    pg.evaluate(f"""() => {{ const e = {SH}.querySelector('.rib'), r = e.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      const f = (t, X, Y) => e.dispatchEvent(new PointerEvent(t, {{ bubbles: true, composed: true, pointerId: 1, pointerType: 'touch', clientX: X, clientY: Y }})); f('pointerdown', x, y); for (let k = 1; k <= 10; k++) f('pointermove', x - 85 * k, y - 60 * k); f('pointerup', x - 850, y - 600); }}""")
    W(pg, 300); q = rect(pg, '.rib'); r2 = (round(q[0]), round(r[1] - q[1]))
    ok('CT-197 kéo ruy băng trên trang kiểu cũ: bám mép trái, đúng cao độ', r2[0] == 0 and abs(r2[1] - 600) <= 6, r2)
    sheet(pg); q = rect(pg, '.psheet'); a = (round(q[0]), round(q[2]), pg.evaluate(f"getComputedStyle({SH}.querySelector('.psheet')).borderBottomLeftRadius"), round((rect(pg, '[data-test=popup-save]')[3] - rect(pg, '[data-test=popup-save]')[1]) * s)); tap(pg, 'soul-sheet-close')
    mgr(pg); q = rect(pg, '.ovl'); row = rect(pg, '[data-row=b]'); btn = rect(pg, '#btn-drawer'); m = (round(q[2] - q[0]), T(pg, 'btn-drawer').is_visible(), round((btn[3] - btn[1]) * s), pg.evaluate(f"(() => {{ const o = {SH}.querySelector('.ovl'); return o.scrollWidth <= o.clientWidth; }})()"))
    pg.screenshot(path=os.path.join(OUT, 'v302-trang-cu.png'))
    ok('CT-197 trang kiểu cũ: bảng lưu và trình quản lý hiện kiểu điện thoại, đúng cỡ', a[:2] == (0, w) and a[2] == '0px' and abs(a[3] - 46) <= 2 and m[0] == w and m[1] and abs(m[2] - 44) <= 2 and m[3], (a, m))
    tap(pg, 'btn-filter'); q = rect(pg, '[data-test=dlg-filter]'); vh = pg.evaluate('document.documentElement.clientHeight'); g = (round(q[0]), round(q[2]), q[1] >= 0, round(q[3]) <= vh + 1); pg.screenshot(path=os.path.join(OUT, 'v302-trang-cu-loc.png'))
    ok('CT-197 trang kiểu cũ: hộp Lọc nằm gọn trong màn hình', g == (0, w, True, True), (g, vh)); c.close()
    c, pg = fresh(b, '/rong.html', data=big(300)); mgr(pg); pg.evaluate(f"() => {{ {SH}.querySelector('.ovl').scrollTop = 4000; }}"); W(pg, 700)
    top = f"""(() => {{ const S = {SH}, e = S.querySelector('.topbar').getBoundingClientRect().bottom; const r = [...S.querySelectorAll('[data-row]')].find(x => x.getBoundingClientRect().bottom > e + 1); return [r.dataset.id, Math.round(r.getBoundingClientRect().top)]; }})()"""
    a = pg.evaluate(top); pg.evaluate('() => window.__SDT_SOUL__.closeManager()'); W(pg, 400); mgr(pg); z = pg.evaluate(top)
    ok('CT-197 trang kiểu cũ: mở lại đúng chỗ đã cuộn', a[0] == z[0] and abs(a[1] - z[1]) <= 8, (a, z)); c.close()

def t_page(b):
    c, pg = fresh(b); pg.evaluate("() => { [...document.documentElement.children].forEach(x => { if (!['HEAD', 'BODY'].includes(x.tagName)) x.remove(); }); }"); W(pg, 1200)
    r = (pg.locator('sdt-so-dau-trang').count(), T(pg, 'soul-ribbon').is_visible()); 
    if r[0]: T(pg, 'soul-ribbon').tap(); W(pg, 400)
    ok('CT-198 trang dọn mất nút: nút tự hiện lại và bấm được', r == (1, True) and dialogs(pg) == ['soul-sheet'], (r, dialogs(pg))); c.close()
    c, pg = fresh(b); pg.evaluate("() => { window.__k = []; for (const t of ['keydown', 'keypress', 'keyup']) document.addEventListener(t, e => { window.__k.push(e.key); if (e.key === 's' || e.key === '/') e.preventDefault(); }); }")
    mgr(pg); T(pg, 'search-input').click(); pg.keyboard.type('sach'); W(pg, 300); r1 = (T(pg, 'search-input').input_value(), pg.evaluate('window.__k')); pg.keyboard.press('Control+a'); pg.keyboard.press('Delete')
    pg.evaluate('() => window.__SDT_SOUL__.closeManager()'); W(pg, 300); pg.keyboard.press('x'); r2 = pg.evaluate('window.__k')
    ok('CT-200 phím gõ trong app không lọt ra trang; đóng app thì trang nhận phím bình thường', r1 == ('sach', []) and r2 == ['x', 'x', 'x'], (r1, r2)); c.close()
    c, pg = fresh(b); m = []
    for _ in range(2): pg.evaluate("() => window.__menu['Kiểm tra bản mới']()"); W(pg, 500); m.append(T(pg, 'toast-msg').last.inner_text())
    ok('CT-201 "Kiểm tra bản mới" lần hai khi chưa tải lại: vẫn nhắc tải lại trang', all('9.9.9' in x and 'tải lại trang' in x for x in m), m)
    c.close()

def t_small(b):
    c, pg = fresh(b); pg.emulate_media(media='print'); r1 = T(pg, 'soul-ribbon').is_visible(); pg.emulate_media(media='screen'); r2 = T(pg, 'soul-ribbon').is_visible()
    ok('CT-207 in trang: nút ruy băng không có trong bản in, trên màn hình vẫn có', (r1, r2) == (False, True), (r1, r2))
    pg.evaluate("() => { window.__reads = 0; for (let i = 0; i < 30; i++) window.dispatchEvent(new Event('resize')); }"); n = pg.evaluate('window.__reads')
    ok('CT-207 đổi cỡ màn hình 30 lần: không đọc kho lại từng lần', n <= 2, n)
    pg.evaluate(f"""() => {{ const e = {SH}.querySelector('.rib'), r = e.getBoundingClientRect(), x = r.left + 22, y = r.top + 29;
      const f = (t, X, Y) => e.dispatchEvent(new PointerEvent(t, {{ bubbles: true, composed: true, pointerId: 1, pointerType: 'touch', clientX: X, clientY: Y }})); f('pointerdown', x, y); for (let k = 1; k <= 10; k++) f('pointermove', x - 34 * k, y - 30 * k); f('pointerup', x - 340, y - 300); }}"""); W(pg, 400)
    q0 = [round(v) for v in rect(pg, '.rib')]; pg.evaluate("() => window.dispatchEvent(new Event('resize'))"); W(pg, 400); q1 = [round(v) for v in rect(pg, '.rib')]
    ok('CT-207 kéo ruy băng sang trái rồi màn hình đổi cỡ: nút ở yên chỗ mới', q0[0] == 0 and q1[0] == 0 and abs(q1[1] - q0[1]) <= 1, (q0, q1)); c.close()
    c, pg = fresh(b); mgr(pg); pg.reload(); pg.wait_for_selector('[data-test="soul-ribbon"]', state='attached'); W(pg, 700); a = (file(pg), is_mgr(pg)); back(pg); z = file(pg)
    ok('CT-207 tải lại trang khi đang mở trình quản lý: Back một lần là rời trang', (a, z) == (('m.html', False), 'm2.html'), (a, z))
    ready(pg, '/m.html'); mgr(pg); pg.evaluate("() => { const S = window.__SDT_SOUL__; S.closeManager(); S.openManager(); }"); W(pg, 700); a = is_mgr(pg); back(pg); z = (is_mgr(pg), file(pg)); back(pg)
    ok('CT-207 đóng rồi mở lại liền tay: vẫn mở, Back đóng, Back nữa rời trang', (a, z, file(pg)) == (True, (False, 'm.html'), 'm2.html'), (a, z, file(pg))); c.close()
    GM.clear(); GM.update({'sdt_kho_imported': '{"at":1,"n":1}', 'sdt_kho_import_seen': '1', 'sdt_meta': '{hỏng'})
    c = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True); c.add_init_script(INIT); pg = c.new_page(); ready(pg, '/m.html'); W(pg, 400)
    r = pg.evaluate(f"(() => {{ const e = {SH}.querySelector('.rib'); return [e.dataset.state, e.getAttribute('aria-label')]; }})()")
    ok('CT-207 dữ liệu lỗi: nhãn đọc của nút không nói "chưa lưu"', r[0] == 'err' and 'chưa lưu' not in r[1], r); c.close()
    # máy tính (chuột): menu mở ở dòng sát đáy phải nằm trọn trong màn hình
    GM.clear(); GM.update({'sdt_kho_imported': '{"at":1,"n":1}', 'sdt_kho_import_seen': '1'})
    c = b.new_context(viewport={'width': 1280, 'height': 900}); c.add_init_script(INIT); pg = c.new_page(); ready(pg, '/m2.html'); pg.evaluate('async d => { await window.__SDT_SOUL__.store.replaceAll(d); }', big(40)); ready(pg, '/m.html'); mgr(pg)
    q = pg.evaluate(f"(() => {{ const x = [...{SH}.querySelectorAll('[data-test=row-menu]')].map(e => e.getBoundingClientRect()).filter(r => r.bottom < 890).pop(); return [x.left + 20, x.top + 20]; }})()")
    pg.mouse.click(*q); W(pg, 250); m = rect(pg, 'dialog.cmenu')
    ok('CT-208 máy tính: menu của dòng sát đáy nằm trọn trong màn hình', q[1] > 750 and m[1] >= 0 and m[3] <= 900, (q, m)); c.close()

def t_perf(b):
    c, pg = fresh(b, data=big(1500)); mgr(pg)
    for _ in range(60):
        if pg.evaluate(f"(() => {{ const o = {SH}.querySelector('.ovl'); o.scrollTop = o.scrollHeight; return {SH}.querySelectorAll('[data-row]').length; }})()") >= 1000: break
        W(pg, 60)
    n = T(pg, 'list-item').count(); pg.evaluate(f"() => {{ {SH}.querySelector('.ovl').scrollTop -= 3000; }}"); W(pg, 500)
    top = f"""(() => {{ const S = {SH}, e = S.querySelector('.topbar').getBoundingClientRect().bottom; const r = [...S.querySelectorAll('[data-row]')].find(x => x.getBoundingClientRect().bottom > e + 1); return Number(r.dataset.id.slice(1)); }})()"""
    cdp = c.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); i0 = pg.evaluate(top)
    J = f"""async t => {{ const e = {SH}.querySelector('[data-test=' + t + ']'), a = performance.now(); e.click(); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); return Math.round(performance.now() - a); }}"""
    d = pg.evaluate(J, 'btn-dense'); W(pg, 300); i1 = pg.evaluate(top); on = T(pg, 'btn-dense').get_attribute('aria-pressed'); W(pg, 400); mem = json.loads(GM['sdt_ui'])['mgr']['dense']
    pg.evaluate(J, 'btn-dense'); W(pg, 300); pg.locator(f'[data-row][data-id="n{i0 + 3}"] [data-test="row-menu"]').tap(); W(pg, 500); tap(pg, 'm-select'); W(pg, 1200); s = pg.evaluate(J, 'bulk-cancel'); W(pg, 500)
    ok('CT-205 đã nạp ≥ 1.000 dòng (CPU chậm 4×): Xem gọn < 350 ms, vẽ lại cả danh sách < 600 ms', n >= 1000 and d < 350 and s < 600, {'dòng': n, 'xem gọn': d, 'vẽ lại': s}); print('      ', notes[list(notes)[-1]])
    ok('CT-205 Xem gọn vẫn đúng: nút bật, được nhớ, không nhảy chỗ đang xem', on == 'true' and mem is True and abs(i1 - i0) <= 2, (on, mem, i0, i1))
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 1}); pg.evaluate('() => window.__SDT_SOUL__.closeManager()'); W(pg, 400)
    k = pg.evaluate(f"""async () => {{ let n = 0; const m = new MutationObserver(l => {{ for (const x of l) for (const a of x.addedNodes) if (a.querySelector && a.querySelector('.lh-title')) n++; }}); m.observe({SH}.querySelector('#listhead'), {{ childList: true }}); window.__SDT_SOUL__.openManager(); await new Promise(r => setTimeout(r, 1000)); return n; }}""")
    ok('CT-205 mở lại trình quản lý: chỉ vẽ danh sách một lần', k == 1, k); c.close()
    # vẽ lại khi đã cuộn sâu: dòng đang xem đứng yên (kể cả khi chính dòng đầu bị xóa)
    c, pg = fresh(b, data=big(400)); mgr(pg); y = f"id => Math.round({SH}.querySelector('[data-row][data-id=' + id + ']').getBoundingClientRect().top)"
    for _ in range(12): pg.evaluate(f"() => {{ const o = {SH}.querySelector('.ovl'); o.scrollTop = o.scrollHeight; }}"); W(pg, 60)
    pg.evaluate(f"() => {{ {SH}.querySelector('.ovl').scrollTop -= 6000; }}"); W(pg, 400); i = pg.evaluate(top); m = f'n{i + 3}'; y0 = pg.evaluate(y, m); r = []
    pg.locator(f'[data-row][data-id="n{i + 4}"] [data-test="row-menu"]').tap(); W(pg, 250); tap(pg, 'm-select'); W(pg, 200); r.append(pg.evaluate(y, m) - y0)
    pg.evaluate(f"() => {SH}.querySelector('[data-test=bulk-cancel]').click()"); W(pg, 300); r.append(pg.evaluate(y, m) - y0)
    pg.locator(f'[data-row][data-id="n{i + 5}"] [data-test="row-menu"]').tap(); W(pg, 250); tap(pg, 'm-delete'); W(pg, 300); r.append(pg.evaluate(y, m) - y0)
    gone = pg.locator(f'[data-row][data-id="n{i + 5}"]').count(); tap(pg, 'toast-action'); W(pg, 400); r.append(pg.evaluate(y, m) - y0); back1 = pg.locator(f'[data-row][data-id="n{i + 5}"]').count()
    ok('CT-206 cuộn sâu rồi bật/tắt chọn nhiều, xóa, hoàn tác: dòng đang xem không nhảy (±3px)', all(abs(x) <= 3 for x in r) and gone == 0 and back1 == 1, (r, gone, back1)); c.close()

if __name__ == '__main__':
    with sync_playwright() as p:
        b = p.chromium.launch()
        for f in [x for x in (t_back, t_dirty, t_match, t_ui, t_wide, t_page, t_small, t_perf) if not sys.argv[1:] or x.__name__ in sys.argv[1:]]:
            try: f(b)
            except Exception as e: ok(f.__name__ + ' chạy hết kịch bản', False, str(e)[:300])
        ok('CT-C1 không lỗi console (3.0.2)', not errs, errs[:5])
    q = sum(kq.values()); print(f'\nBản 3.0.2: {q}/{len(kq)} qua')
    json.dump({'kq': kq, 'notes': notes}, open(os.path.join(OUT, 'ketqua-302.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sys.exit(0 if q == len(kq) else 1)
