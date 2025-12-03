# app_cleaned.py
"""
TrigonLearn (Derajat) - Single-file Flask app
Rapi, terdokumentasi, dan siap dijalankan.

Fitur utama:
- Kalkulator trigonometri (derajat)
- Visualisasi daftar sudut (Chart.js)
- Grafik custom untuk beberapa fungsi
- Mode kuis & latihan
- Halaman About dengan QR code

Template disimpan di DictLoader sehingga tetap single-file untuk kemudahan testing.

Catatan: untuk produksi, pindahkan template ke folder `templates/` dan static ke `static/`.
"""

from flask import (
    Flask,
    request,
    redirect,
    url_for,
    render_template,
    session,
    abort,
)
import math
import json
import base64
import io
import random
import qrcode
from jinja2 import DictLoader

# ========================
# CONFIG
# ========================
app = Flask(__name__)
# Ganti secret_key ini dengan env var untuk produksi
app.secret_key = "trigonometry_deg_mode_v1"
MAX_ENTRIES = 12

# ========================
# TEMPLATES (DictLoader) - tetap single-file agar mudah dijalankan
# Jika ingin, pindahkan ke folder templates/ dan hapus DictLoader bagian ini.
# ========================
BASE_HTML = '''<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>TrigonLearn - Trigonometri (Derajat)</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
      :root{ --bg:#F8FAFF; --card:#FFFFFF; --accent:#4E9BD6; --muted:#6b7280; --btn:#3AA0E0; --text:#0f172a; }
      body{ font-family: Inter, Arial, sans-serif; background:var(--bg); color:var(--text); margin:0; padding:20px;}
      .container{ max-width:1100px; margin:auto;}
      header{ display:flex; justify-content:space-between; align-items:center; background:var(--card); padding:12px 16px; border-radius:12px; box-shadow:0 2px 6px rgba(2,6,23,0.06); margin-bottom:18px;}
      .logo{ display:flex; align-items:center; gap:12px;}
      .logo-mark{ background:var(--accent); color:white; width:44px; height:44px; display:flex; align-items:center; justify-content:center; border-radius:8px; font-weight:700;}
      nav a{ margin-left:12px; text-decoration:none; color:var(--text); font-weight:600;}
      .card{ background:var(--card); padding:18px; border-radius:10px; margin-top:12px; box-shadow: 0 1px 3px rgba(2,6,23,0.04);}
      input, select, button { padding:8px 10px; border-radius:6px; border:1px solid #d1d5db; }
      button{ background:var(--btn); color:white; border:none; cursor:pointer; }
      .muted{ color:var(--muted); font-size:0.9em; }
      footer{ margin-top:18px; text-align:center; color:var(--muted); }
      .grid{ display:grid; gap:12px; grid-template-columns: 1fr 1fr; }
      .full{ grid-column: 1 / -1; }
      .checkbox-grid{ display:flex; gap:10px; flex-wrap:wrap; }
      .small{ font-size:0.9em; color:var(--muted); }
      .func-card{ margin-bottom:18px; }
      pre{ background:#f3f4f6; padding:10px; border-radius:6px; overflow:auto; }
    </style>
  </head>
  <body>
    <div class="container">
      <header>
        <div class="logo">
          <div class="logo-mark">TL</div>
          <div>
            <div style="font-weight:800">TrigonLearn</div>
            <div class="muted">Derajat — Visualisasi, Kuis, Latihan</div>
          </div>
        </div>
        <nav>
          <a href="{{ url_for('index') }}">Home</a>
          <a href="{{ url_for('visualization') }}">Visualisasi</a>
          <a href="{{ url_for('custom_graph') }}">Grafik Custom</a>
          <a href="{{ url_for('quiz_mode') }}">Kuis</a>
          <a href="{{ url_for('exercise', level='easy') }}">Latihan</a>
          <a href="{{ url_for('about') }}">About</a>
        </nav>
      </header>

      {% block content %}{% endblock %}

      <footer><small>Dibuat oleh Kelompok Trigonometri — Universitas Jember</small></footer>
    </div>
  </body>
</html>
'''

INDEX_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>🔢 Kalkulator Trigonometri (Derajat)</h2>
  <form method="POST" action="{{ url_for('add_angle') }}">
    <input type="number" name="angle" placeholder="Masukkan sudut (0-360°)" min="0" max="360" step="any" required>
    <button type="submit">Tambah</button>
    <button formaction="{{ url_for('clear_angles') }}" formmethod="post">Hapus Semua</button>
  </form>

  <h3 style="margin-top:16px">Hasil</h3>
  {% if trig_results %}
    {% for angle, r in trig_results.items() %}
      <div class="card" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
        <div>
          <strong>{{ angle }}°</strong><br>
          sin={{ r.sin }}, cos={{ r.cos }}, tan={{ r.tan }},
          csc={{ r.csc }}, sec={{ r.sec }}, cot={{ r.cot }}<br>
          <span class="small muted">Klik Penjelasan untuk langkah langkah</span>
        </div>
        <div>
          <a href="{{ url_for('explain', angle=angle) }}"><button>Penjelasan</button></a>
        </div>
      </div>
    {% endfor %}
  {% else %}
    <p class="muted">Belum ada sudut. Tambahkan sudut di atas untuk melihat perhitungan.</p>
  {% endif %}
</div>
{% endblock %}
'''

# (other templates are identical to the original design but cleaned up)
VISUALIZATION_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>📈 Visualisasi dari Daftar Sudut (sumbu X = derajat)</h2>
  {% if angles %}
    <canvas id="vizChart" height="160"></canvas>
    <script>
      const ctx = document.getElementById('vizChart').getContext('2d');
      new Chart(ctx, {
        type: 'line',
        data: {
          labels: {{ angles | tojson }},
          datasets: [
            { label: 'sin', data: {{ sin_values | tojson }}, borderColor: 'red', fill:false, tension:0.3 },
            { label: 'cos', data: {{ cos_values | tojson }}, borderColor: 'blue', fill:false, tension:0.3 }
          ]
        },
        options: { responsive:true, scales:{ y:{ min:-1.5, max:1.5 } } }
      });
    </script>
  {% else %}
    <p class="muted">Tidak ada data. Tambahkan beberapa sudut di Home terlebih dahulu.</p>
  {% endif %}
</div>
{% endblock %}
'''

CUSTOM_GRAPH_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>📊 Grafik Custom (Mode 2 — Banyak Grafik)</h2>

  <form id="graphForm" method="POST" action="{{ url_for('custom_graph') }}">
    <div class="grid">
      <div>
        <label>a (amplitudo)</label><br>
        <input type="number" step="any" name="a" value="{{ a }}" required>
      </div>
      <div>
        <label>b (frekuensi)</label><br>
        <input type="number" step="any" name="b" value="{{ b }}" required>
      </div>
      <div>
        <label>c (fase dalam derajat)</label><br>
        <input type="number" step="any" name="c" value="{{ c }}" required>
      </div>
      <div>
        <label>Rentang x (derajat)</label><br>
        <input type="number" name="x_min" value="{{ x_min }}" step="1" required style="width:90px"> sampai
        <input type="number" name="x_max" value="{{ x_max }}" step="1" required style="width:90px">
      </div>

      <div class="full">
        <label>Pilih fungsi (boleh banyak):</label>
        <div class="checkbox-grid">
          {% for fn in ['sin','cos','tan','sec','csc','cot'] %}
            <label><input type="checkbox" name="funcs" value="{{fn}}"
              {% if fn in selected %}checked{% endif %}> {{fn}}</label>
          {% endfor %}
        </div>
      </div>

      <div class="full">
        <button type="submit">Tampilkan Grafik</button>
        <button type="button" onclick="document.getElementById('graphForm').reset();">Reset</button>
      </div>
    </div>
  </form>

  {% if plotted %}
    <h3 style="margin-top:14px">Grafik (sumbu X dalam derajat)</h3>

    {% for fn in selected %}
      <div class="func-card card">
        <h4>{{ fn }}(bx + c) — fungsi: {{ fn }}</h4>
        <canvas id="chart-{{ fn }}" height="200"></canvas>
      </div>
    {% endfor %}

    <script>
      const palette = {'sin':'red','cos':'blue','tan':'green','sec':'orange','csc':'purple','cot':'brown'};
      const xs = {{ xs | tojson }};
      {% for fn in selected %}
        (function(){
          const ctx = document.getElementById('chart-{{ fn }}').getContext('2d');
          const data = {{ series[fn] | tojson }};
          new Chart(ctx, {
            type:'line',
            data:{
              labels: xs,
              datasets:[{ label: '{{ fn }}', data: data, borderColor: palette['{{ fn }}'], pointRadius:0, spanGaps:false, tension:0.12 }]
            },
            options:{
              responsive:true,
              scales:{ y:{ suggestedMin:-10, suggestedMax:10 } }
            }
          });
        })();
      {% endfor %}
    </script>
  {% endif %}
</div>
{% endblock %}
'''

QUIZ_MODE_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>🎯 Pilih Level Kuis / Latihan</h2>
  <p>Pilih level soal yang ingin kamu latihan atau kuis:</p>
  <form method="GET" action="{{ url_for('exercise_select') }}">
    <select name="level">
      <option value="easy">Mudah</option>
      <option value="medium">Sedang</option>
      <option value="hard">Sulit</option>
    </select>
    <button type="submit">Mulai</button>
  </form>
</div>
{% endblock %}
'''

EXERCISE_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>✏️ Latihan — Level: {{ level | capitalize }}</h2>

  {% if question %}
    <div>
      <p><strong>Soal {{ idx }}:</strong> {{ question.text }}</p>

      {% if question.type == 'mcq' %}
        <form method="POST" action="{{ url_for('exercise_check') }}?level={{ level }}">
          {% for opt in question.options %}
            <div><label><input type="radio" name="answer" value="{{ opt }}" required> {{ opt }}</label></div>
          {% endfor %}
          <input type="hidden" name="qid" value="{{ question.qid }}">
          <button type="submit">Kirim</button>
        </form>
      {% else %}
        <form method="POST" action="{{ url_for('exercise_check') }}?level={{ level }}">
          <input type="text" name="answer" placeholder="Masukkan jawaban (4 desimal atau 'Tidak terdefinisi')" required>
          <input type="hidden" name="qid" value="{{ question.qid }}">
          <button type="submit">Kirim</button>
        </form>
      {% endif %}
      <p class="small muted">Tipe soal: {{ question.type }}</p>
    </div>
  {% else %}
    <p>Tidak ada soal saat ini. Tekan mulai untuk memulai latihan.</p>
    <form method="POST" action="{{ url_for('exercise_generate', level=level) }}">
      <button type="submit">Mulai Latihan</button>
    </form>
  {% endif %}

  {% if result %}
    <div style="margin-top:12px; padding:12px; border-radius:8px; background: {% if result.is_correct %}#e6ffed{% else %}#fff0f0{% endif %};">
      <strong>{{ 'Benar!' if result.is_correct else 'Belum tepat' }}</strong>
      <p>{{ result.message }}</p>
      <h4>Pembahasan</h4>
      <pre>{{ result.explanation }}</pre>
      <form method="POST" action="{{ url_for('exercise_generate', level=level) }}" style="display:inline">
        <button type="submit">Soal Berikutnya</button>
      </form>
      <a href="{{ url_for('exercise', level=level) }}"><button>Ulangi</button></a>
    </div>
  {% endif %}
</div>
{% endblock %}
'''

EXPLAIN_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>📖 Penjelasan untuk {{ angle }}°</h2>

  <h3>Simbolik / Referensi</h3>
  <pre>{{ symbolic }}</pre>

  <h3>Nilai (4 desimal)</h3>
  <pre>
sin = {{ values.sin }}
cos = {{ values.cos }}
tan = {{ values.tan }}
csc = {{ values.csc }}
sec = {{ values.sec }}
cot = {{ values.cot }}
  </pre>

  <h3>Langkah-Langkah</h3>
  <ol>
    {% for s in steps %}
      <li>{{ s }}</li>
    {% endfor %}
  </ol>

  <a href="{{ url_for('index') }}"><button>Kembali</button></a>
</div>
{% endblock %}
'''

GAMES_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>🎮 Kuis Sederhana</h2>
  <form method="POST" action="{{ url_for('generate_quiz') }}">
    <button type="submit">Mulai Kuis Acak</button>
  </form>

  {% if quiz %}
    <hr>
    <p><strong>Soal:</strong> Hitung {{ quiz.func }}({{ quiz.angle }}°)</p>
    <form method="POST" action="{{ url_for('check_answer') }}">
      <input type="hidden" name="correct_answer" value="{{ quiz.correct }}">
      <input type="hidden" name="angle" value="{{ quiz.angle }}">
      <input type="hidden" name="function" value="{{ quiz.func }}">
      <input type="text" name="answer" placeholder="Jawaban (4 desimal atau 'Tidak terdefinisi')" required>
      <button type="submit">Cek Jawaban</button>
    </form>
  {% endif %}

  {% if result %}
    <div style="margin-top:12px; padding:12px; border-radius:8px; background: {% if result.is_correct %}#e6ffed{% else %}#fff0f0{% endif %};">
      <strong>{{ 'Benar!' if result.is_correct else 'Salah' }}</strong>
      <p>Jawaban benar: {{ result.correct }}</p>
    </div>
  {% endif %}
</div>
{% endblock %}
'''

ABOUT_HTML = '''{% extends "base.html" %}
{% block content %}
<div class="card">
  <h2>About</h2>
  <p>Kelompok Trigonometri — Universitas Jember</p>
  <h3>Anggota</h3>
  <ul>
    <li>Ifka Aulia Maghfiroh</li>
    <li>Aida Agustina</li>
    <li>Ahmad Faisol Hilmi</li>
  </ul>

  <h3>QR Project</h3>
  <img src="data:image/png;base64,{{ qr_img }}" width="200">
</div>
{% endblock %}
'''

# register templates
app.jinja_loader = DictLoader({
    'base.html': BASE_HTML,
    'index.html': INDEX_HTML,
    'visualization.html': VISUALIZATION_HTML,
    'custom_graph.html': CUSTOM_GRAPH_HTML,
    'quiz_mode.html': QUIZ_MODE_HTML,
    'exercise.html': EXERCISE_HTML,
    'explain.html': EXPLAIN_HTML,
    'games.html': GAMES_HTML,
    'about.html': ABOUT_HTML,
})

# ========================
# TRIG FUNCTIONS IN DEGREES
# ========================
EPS = 1e-10


def sin_deg(x: float) -> float:
    return math.sin(math.radians(x))


def cos_deg(x: float) -> float:
    return math.cos(math.radians(x))


def tan_deg(x: float):
    c = cos_deg(x)
    if abs(c) < EPS:
        return None
    return math.tan(math.radians(x))


def csc_deg(x: float):
    s = sin_deg(x)
    if abs(s) < EPS:
        return None
    return 1.0 / s


def sec_deg(x: float):
    c = cos_deg(x)
    if abs(c) < EPS:
        return None
    return 1.0 / c


def cot_deg(x: float):
    s = sin_deg(x)
    if abs(s) < EPS:
        return None
    return cos_deg(x) / s


def fmt_num(x):
    """Format angka: round 4 desimal atau teks jika None."""
    if x is None:
        return "Tidak terdefinisi"
    try:
        return round(float(x), 4)
    except Exception:
        return "Tidak terdefinisi"


# ========================
# HELPERS: calculations, steps, symbolic
# ========================


def calculate_trig_values(angle_deg: float) -> dict:
    s = sin_deg(angle_deg)
    c = cos_deg(angle_deg)
    t = tan_deg(angle_deg)
    cs = csc_deg(angle_deg)
    se = sec_deg(angle_deg)
    co = cot_deg(angle_deg)
    return {
        'sin': fmt_num(s),
        'cos': fmt_num(c),
        'tan': fmt_num(t) if t is not None else "Tidak terdefinisi",
        'csc': fmt_num(cs) if cs is not None else "Tidak terdefinisi",
        'sec': fmt_num(se) if se is not None else "Tidak terdefinisi",
        'cot': fmt_num(co) if co is not None else "Tidak terdefinisi",
    }


def symbolic_representation(angle_deg: float) -> str:
    specials = {
        0: ("0", "sin0=0, cos0=1"),
        30: ("π/6", "sin30=1/2, cos30=√3/2"),
        45: ("π/4", "sin45=√2/2"),
        60: ("π/3", "sin60=√3/2"),
        90: ("π/2", "sin90=1, cos90=0"),
        180: ("π", "sin180=0, cos180=-1"),
        270: ("3π/2", "sin270=-1, cos270=0"),
        360: ("2π", "sin360=0, cos360=1"),
    }
    key = int(round(angle_deg))
    if key in specials:
        r = specials[key]
        return f"{angle_deg}° => {r[0]} rad (referensi): {r[1]}"
    return f"{angle_deg}° (tidak ada simbolik khusus)"


def steps_for_angle(angle: float) -> list:
    s = sin_deg(angle)
    c = cos_deg(angle)
    out = []
    out.append(f"1) Sudut: {angle}°")
    out.append(f"2) sin({angle}°) = {s:.6f}")
    out.append(f"3) cos({angle}°) = {c:.6f}")
    if abs(c) < EPS:
        out.append("4) tan tidak terdefinisi karena cos ≈ 0")
    else:
        out.append(f"4) tan({angle}°) = sin/cos ≈ {(s / c):.6f}")
    if abs(s) < EPS:
        out.append("5) csc tidak terdefinisi karena sin ≈ 0")
    else:
        out.append(f"5) csc({angle}°) = 1/sin ≈ {(1.0 / s):.6f}")
    if abs(c) < EPS:
        out.append("6) sec tidak terdefinisi karena cos ≈ 0")
    else:
        out.append(f"6) sec({angle}°) = 1/cos ≈ {(1.0 / c):.6f}")
    if abs(s) < EPS:
        out.append("7) cot tidak terdefinisi karena sin ≈ 0")
    else:
        out.append(f"7) cot({angle}°) = cos/sin ≈ {(c / s):.6f}")
    return out


# ========================
# ANGLE STORAGE ROUTES (session helpers)
# ========================


def get_angles() -> list:
    return session.get('angles', [])


def save_angles(angles: list):
    session['angles'] = angles
    session.modified = True


# ========================
# ROUTES: index, add, clear
# ========================


@app.route('/')
def index():
    angles = get_angles()
    trig_results = {a: calculate_trig_values(a) for a in angles}
    return render_template('index.html', trig_results=trig_results)


@app.route('/add_angle', methods=['POST'])
def add_angle():
    try:
        angle_raw = request.form.get('angle', '0')
        angle = float(angle_raw)
    except Exception:
        return redirect(url_for('index'))

    # normalisasi sudut ke [0,360)
    angle = angle % 360
    # jika nilai bulat, simpan sebagai int untuk tampilan lebih rapi
    if abs(angle - round(angle)) < 1e-9:
        angle = int(round(angle))

    angles = get_angles()
    if len(angles) >= MAX_ENTRIES:
        angles.pop(0)
    angles.append(angle)
    save_angles(angles)
    return redirect(url_for('index'))


@app.route('/clear_angles', methods=['POST'])
def clear_angles():
    save_angles([])
    return redirect(url_for('index'))


# ========================
# VISUALIZATION
# ========================


@app.route('/visualization')
def visualization():
    angles = get_angles()
    sinv = []
    cosv = []
    for a in angles:
        vals = calculate_trig_values(a)
        sinv.append(None if vals['sin'] == "Tidak terdefinisi" else vals['sin'])
        cosv.append(None if vals['cos'] == "Tidak terdefinisi" else vals['cos'])
    return render_template('visualization.html', angles=angles, sin_values=sinv, cos_values=cosv)


# ========================
# CUSTOM GRAPH (multiple series)
# ========================


def compute_series(a: float, b: float, c_deg: float, x_min: int, x_max: int, func_name: str):
    xs = list(range(int(x_min), int(x_max) + 1))
    ys = []
    for x in xs:
        arg = b * x + c_deg
        raw = None
        try:
            if func_name == 'sin':
                raw = a * sin_deg(arg)
            elif func_name == 'cos':
                raw = a * cos_deg(arg)
            elif func_name == 'tan':
                raw = a * tan_deg(arg)
            elif func_name == 'sec':
                val = sec_deg(arg)
                raw = a * val if val is not None else None
            elif func_name == 'csc':
                val = csc_deg(arg)
                raw = a * val if val is not None else None
            elif func_name == 'cot':
                val = cot_deg(arg)
                raw = a * val if val is not None else None
        except Exception:
            raw = None

        if raw is None or not isinstance(raw, (int, float)) or math.isinf(raw) or math.isnan(raw) or abs(raw) > 1e6:
            ys.append(None)
        else:
            ys.append(round(raw, 4))
    return xs, ys


@app.route('/custom_graph', methods=['GET', 'POST'])
def custom_graph():
    plotted = False
    series = {}
    xs = []
    selected = []

    # parse default values safely
    def _get_float(name, default):
        try:
            return float(request.form.get(name, request.args.get(name, default)))
        except Exception:
            return float(default)

    def _get_int(name, default):
        try:
            return int(request.form.get(name, request.args.get(name, default)))
        except Exception:
            return int(default)

    a = _get_float('a', 1)
    b = _get_float('b', 1)
    c = _get_float('c', 0)
    x_min = _get_int('x_min', 0)
    x_max = _get_int('x_max', 360)

    if request.method == 'POST':
        selected = request.form.getlist('funcs') or ['sin']
        for fn in selected:
            xs_local, ys = compute_series(a, b, c, x_min, x_max, fn)
            xs = xs_local
            series[fn] = ys
        plotted = True
    else:
        selected = ['sin', 'cos']

    return render_template(
        'custom_graph.html',
        a=a, b=b, c=c,
        x_min=x_min, x_max=x_max,
        selected=selected, plotted=plotted,
        series=series, xs=xs,
    )


# ========================
# EXPLAIN ROUTE
# ========================


@app.route('/explain/<angle>')
def explain(angle):
    try:
        ang = float(angle)
    except Exception:
        abort(400)
    vals = calculate_trig_values(ang)
    sym = symbolic_representation(ang)
    steps = steps_for_angle(ang)
    return render_template('explain.html', angle=ang, symbolic=sym, values=vals, steps=steps)


# ========================
# QUIZ & EXERCISE
# ========================


def gen_question_for_level(level: str) -> dict:
    if level == 'easy':
        angle = random.choice([0, 30, 45, 60, 90, 180, 360])
        func = random.choice(['sin', 'cos', 'tan'])
        qtype = random.choice(['mcq', 'mcq', 'input'])
    elif level == 'medium':
        angle = random.choice([120, 135, 150, 210, 225, 240, 300, 315])
        func = random.choice(['sin', 'cos', 'tan', 'cot'])
        qtype = random.choice(['mcq', 'input'])
    else:
        angle = random.randint(1, 359)
        func = random.choice(['sin', 'cos', 'tan', 'csc', 'sec', 'cot'])
        qtype = random.choice(['input', 'mcq', 'input'])

    trig = calculate_trig_values(angle)
    correct = trig.get(func)
    qid = random.randint(100000, 999999)

    text = f"Hitung {func}({angle}°)"
    if qtype == 'mcq':
        options = []
        if correct == "Tidak terdefinisi":
            options = ["Tidak terdefinisi"] + [str(round(random.uniform(-2, 2), 4)) for _ in range(3)]
        else:
            base = float(correct)
            opts = [round(base, 4)]
            distract = [round(base + random.uniform(-0.6, 0.6), 4), round(-base, 4), round(base + random.uniform(0.7, 1.5), 4)]
            for d in distract:
                if d not in opts:
                    opts.append(d)
            while len(opts) < 4:
                v = round(random.uniform(-3, 3), 4)
                if v not in opts:
                    opts.append(v)
            random.shuffle(opts)
            options = [str(o) for o in opts]
        return {'qid': qid, 'text': text, 'func': func, 'angle': angle, 'type': 'mcq', 'options': options, 'correct': str(correct)}

    return {'qid': qid, 'text': text, 'func': func, 'angle': angle, 'type': 'input', 'correct': str(correct)}


@app.route('/quiz_mode')
def quiz_mode():
    return render_template('quiz_mode.html')


@app.route('/exercise')
@app.route('/exercise/<level>')
def exercise(level=None):
    level = level or request.args.get('level') or 'easy'
    q = session.get('exercise')
    idx = session.get('exercise_idx', 0)
    result = session.pop('exercise_result', None)
    return render_template('exercise.html', level=level, question=q, idx=idx + 1, result=result)


@app.route('/exercise/generate/<level>', methods=['POST'])
def exercise_generate(level):
    q = gen_question_for_level(level)
    session['exercise'] = q
    session['exercise_idx'] = session.get('exercise_idx', 0) + 1
    session.pop('exercise_result', None)
    return redirect(url_for('exercise', level=level))


@app.route('/exercise/select', methods=['GET'])
def exercise_select():
    level = request.args.get('level', 'easy')
    return redirect(url_for('exercise', level=level))


@app.route('/exercise/check', methods=['POST'])
def exercise_check():
    level = request.args.get('level', 'easy')
    qid = request.form.get('qid')
    q = session.get('exercise')
    if not q or str(q.get('qid')) != str(qid):
        session['exercise_result'] = {'is_correct': False, 'message': 'Soal kedaluwarsa. Silakan mulai soal baru.', 'explanation': ''}
        return redirect(url_for('exercise', level=level))

    user_ans = request.form.get('answer', '').strip()
    correct = q.get('correct')
    is_correct = False
    try:
        if correct == "Tidak terdefinisi":
            is_correct = user_ans.lower() in ["tidak terdefinisi", "undefined"]
        else:
            is_correct = abs(float(user_ans) - float(correct)) < 0.001
    except Exception:
        is_correct = str(user_ans).lower() == str(correct).lower()

    steps = steps_for_angle(q['angle'])
    explanation = "Langkah-langkah:\n" + "\n".join(steps) + f"\n\nHasil: {q['func']}({q['angle']}°) = {correct}"
    msg = "Jawaban benar." if is_correct else f"Jawaban belum tepat. Jawaban benar: {correct}"
    session['exercise_result'] = {'is_correct': is_correct, 'message': msg, 'explanation': explanation}
    return redirect(url_for('exercise', level=level))


# ========================
# GAMES
# ========================


@app.route('/games', methods=['GET'])
def games():
    quiz = session.get('quiz')
    result = session.pop('quiz_result', None)
    return render_template('games.html', quiz=quiz, result=result)


@app.route('/generate_quiz', methods=['POST'])
def generate_quiz():
    angle = random.choice([0, 30, 45, 60, 90, 120, 135, 150, 180, 210, 225, 240, 270, 300, 315, 330])
    func = random.choice(['sin', 'cos', 'tan', 'csc', 'sec', 'cot'])
    correct = calculate_trig_values(angle).get(func)
    session['quiz'] = {'angle': angle, 'func': func, 'correct': correct}
    return redirect(url_for('games'))


@app.route('/check_answer', methods=['POST'])
def check_answer():
    user = request.form.get('answer', '').strip()
    correct = request.form.get('correct_answer')
    angle = request.form.get('angle', type=float)
    func = request.form.get('function')

    is_correct = False
    try:
        if correct == "Tidak terdefinisi":
            is_correct = user.lower() in ["tidak terdefinisi", "undefined"]
        else:
            is_correct = abs(float(user) - float(correct)) < 0.001
    except Exception:
        is_correct = str(user).lower() == str(correct).lower()

    session['quiz_result'] = {'is_correct': is_correct, 'correct': correct}
    return redirect(url_for('games'))


# ========================
# ABOUT (QR)
# ========================


@app.route('/about')
def about():
    members = [{"nama": "Ifka Aulia Maghfiroh"}, {"nama": "Aida Agustina"}, {"nama": "Ahmad Faisol Hilmi"}]
    info = {"project": "TrigonLearn (Derajat mode)", "members": members}
    qr = qrcode.make(json.dumps(info, ensure_ascii=False))
    buf = io.BytesIO()
    qr.save(buf, format='PNG')
    qr_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    return render_template('about.html', qr_img=qr_b64)


# ========================
# RUN
# ========================


if __name__ == '__main__':
    # Debug True untuk pengembangan. Matikan di produksi.
    app.run(debug=True, port=5000)
