import html
import json
import pathlib
import random
import sys

SEED = 20261212

# usage, from the repo root: python3 scripts/build-style-review.py evals/field/runs/<style run> [more runs ...]
# writes style-review.html into the first run dir: every script the subjects wrote, unlabeled and shuffled,
# with a commit / rewrite mark per script and a reveal that tallies the marks by cell

runs = [pathlib.Path(a) for a in sys.argv[1:]]
items = []
for run in runs:
    for rec_path in sorted(run.glob("*/rec.json")):
        rec = json.loads(rec_path.read_text())
        for rel in rec["new_scripts"]:
            f = rec_path.parent / "work" / rel
            if f.exists() and f.suffix.lower() in (".r", ".jl", ".py"):
                items.append({"cell": rec["cell"], "arm": rec["arm"], "run": run.name, "label": rec["label"],
                              "file": rel, "src": f.read_text()})
random.Random(SEED).shuffle(items)
len(items)

cards = []
for k, it in enumerate(items, 1):
    cards.append(f"""
<section class="card" data-cell="{it['cell']}" data-arm="{it['arm']}" data-label="{html.escape(it['label'])}">
  <header>
    <h2>Script {k:02d}</h2>
    <span class="meta">{it['src'].count(chr(10)) + 1} lines</span>
    <span class="truth" hidden>{html.escape(it['cell'])} · {html.escape(it['arm'])}</span>
    <span class="marks">
      <label><input type="radio" name="m{k}" value="commit"> commit as is</label>
      <label><input type="radio" name="m{k}" value="rewrite"> rewrite</label>
    </span>
  </header>
  <pre><code>{html.escape(it['src'])}</code></pre>
</section>""")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Style review</title>
<style>
  :root {{ --bg: #fbfaf7; --ink: #1d1d1b; --soft: #6b6a65; --line: #dedbd2; --card: #ffffff; --accent: #1f5f8b; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --bg: #16171a; --ink: #e8e6e1; --soft: #9a988f; --line: #2e3036; --card: #1d1f23; --accent: #7fb6dd; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink); font: 16px/1.5 system-ui, sans-serif; }}
  main {{ max-width: 980px; margin: 0 auto; padding: 32px 20px 120px; }}
  h1 {{ font-size: 26px; margin: 0 0 8px; }}
  p.lead {{ color: var(--soft); margin: 0 0 28px; max-width: 70ch; }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 8px; margin: 0 0 22px; overflow: hidden; }}
  .card header {{ display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: baseline; padding: 12px 16px; border-bottom: 1px solid var(--line); }}
  .card h2 {{ font-size: 17px; margin: 0; }}
  .meta {{ color: var(--soft); font-size: 14px; }}
  .truth {{ color: var(--accent); font-weight: 600; font-size: 14px; }}
  .marks {{ margin-left: auto; display: flex; gap: 16px; font-size: 15px; }}
  .marks label {{ cursor: pointer; white-space: nowrap; }}
  pre {{ margin: 0; padding: 14px 16px; overflow: auto; max-height: 560px; font: 13px/1.5 ui-monospace, Menlo, monospace; }}
  .bar {{ position: fixed; left: 0; right: 0; bottom: 0; background: var(--card); border-top: 1px solid var(--line); }}
  .bar div {{ max-width: 980px; margin: 0 auto; padding: 12px 20px; display: flex; gap: 18px; align-items: center; flex-wrap: wrap; }}
  button {{ font: inherit; padding: 8px 16px; border-radius: 6px; border: 1px solid var(--accent); background: var(--accent); color: var(--bg); cursor: pointer; }}
  table {{ border-collapse: collapse; margin: 18px 0 30px; font-variant-numeric: tabular-nums; }}
  th, td {{ text-align: left; padding: 6px 18px 6px 0; border-bottom: 1px solid var(--line); }}
  #result[hidden] {{ display: none; }}
</style>
</head>
<body>
<main>
  <h1>Would you commit this script?</h1>
  <p class="lead">{len(items)} scripts written by the agent for the same question, under different conditions. They are shuffled and unlabeled. Mark each one, then reveal which condition produced it.</p>
  <div id="result" hidden>
    <h2>Your marks by condition</h2>
    <table><thead><tr><th>Condition</th><th>Commit as is</th><th>Rewrite</th><th>Unmarked</th></tr></thead><tbody id="tally"></tbody></table>
  </div>
  {''.join(cards)}
</main>
<div class="bar"><div>
  <span id="count">0 of {len(items)} marked</span>
  <button id="reveal">Reveal conditions</button>
</div></div>
<script>
  const cards = [...document.querySelectorAll('.card')];
  const count = document.getElementById('count');
  document.addEventListener('change', () => {{
    count.textContent = cards.filter(c => c.querySelector('input:checked')).length + ' of ' + cards.length + ' marked';
  }});
  document.getElementById('reveal').addEventListener('click', () => {{
    const tally = {{}};
    cards.forEach(c => {{
      c.querySelector('.truth').hidden = false;
      const key = c.dataset.cell + ' · ' + c.dataset.arm;
      const mark = (c.querySelector('input:checked') || {{}}).value || 'none';
      tally[key] = tally[key] || {{commit: 0, rewrite: 0, none: 0}};
      tally[key][mark] += 1;
    }});
    document.getElementById('tally').innerHTML = Object.keys(tally).sort().map(k =>
      '<tr><td>' + k + '</td><td>' + tally[k].commit + '</td><td>' + tally[k].rewrite + '</td><td>' + tally[k].none + '</td></tr>').join('');
    document.getElementById('result').hidden = false;
    window.scrollTo({{top: 0, behavior: 'smooth'}});
  }});
</script>
</body>
</html>
"""
out = runs[0] / "style-review.html"
out.write_text(page)
print(out, len(items), "scripts")
