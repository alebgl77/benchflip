"""Render the three standalone pages with headless Chrome on a Linux test runner."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "reader": "review/One-Ticket-Review.html",
    "audit": "ui/One-Ticket-Audit.html",
    "classic": "classic/index.html",
}
# Run after the production page has initialized. Only the temporary copy is instrumented.
PROBE = r"""
<script>
(() => {
  const check = (ok, why) => { if (!ok) throw new Error(why) }
  const lang = () => document.documentElement.lang
  const toggle = () => document.querySelector('#language, [data-lang]').click()
  const text = () => document.body.innerText
  const layout = () => {
    check(document.documentElement.scrollWidth <= window.innerWidth + 1, 'horizontal overflow')
    check(document.querySelector('h1').getBoundingClientRect().height > 0, 'missing title')
    check(document.querySelectorAll('button').length >= 2, 'missing controls')
  }
  try {
    if (lang() === 'fr') toggle()
    check(lang() === 'en', 'English')
    layout()
    const title = document.querySelector('h1').innerText
    toggle()
    check(lang() === 'fr' && title !== document.querySelector('h1').innerText, 'translation')
    layout()
    toggle()
    check(lang() === 'en', 'English restored')
    if (document.querySelector('#demo') && __READER__) {
      check(text().includes('Undetermined'), 'initial verdict')
      document.querySelector('#reveal').click()
      check(text().includes('Overtake possible'), 'revealed verdict')
      layout()
      document.querySelector('#restart').click()
      check(text().includes('Undetermined'), 'reset')
      if (__REVEAL__) document.querySelector('#reveal').click()
    } else check(!__READER__, 'missing demo')
    document.documentElement.dataset.check = 'passed'
  } catch (e) {
    document.documentElement.dataset.check = 'failed ' + e.message
  }
})()
</script>"""


def render(chrome, target, temp, name, width, height, reveal=False):
    source = (ROOT / PAGES[name]).read_text("utf-8")
    probe = PROBE.replace("__READER__", str(name == "reader").lower())
    probe = probe.replace("__REVEAL__", str(reveal).lower())
    page = temp / f"{name}.html"
    page.write_text(source.replace("</body>", probe + "</body>"), "utf-8")
    image = target / f"{name}-{width}{'-answer' if reveal else ''}.png"
    result = subprocess.run([
        chrome, "--headless", "--disable-gpu", "--disable-background-networking",
        "--no-first-run", f"--user-data-dir={temp / 'profile'}",
        f"--window-size={width},{height}", "--dump-dom", f"--screenshot={image}",
        page.as_uri()
    ], check=True, timeout=40, capture_output=True, encoding="utf-8")
    root = result.stdout.split("<head>", 1)[0][:400]
    if 'data-check="passed"' not in root or not image.exists() or image.stat().st_size < 5000:
        raise RuntimeError(f"{image.name} failed. {root}\n{result.stderr[-350:]}")
    print(f"PASS {image.name} ({image.stat().st_size} bytes)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Screenshot directory")
    args = parser.parse_args()
    chrome = shutil.which("google-chrome")
    if not chrome:
        raise SystemExit("Google Chrome required on PATH")
    subprocess.run([chrome, "--version"], check=True)
    args.output.mkdir(parents=True, exist_ok=True)
    for name in PAGES:
        for width, height in [(1440, 1100), (820, 1180), (390, 1000)]:
            with tempfile.TemporaryDirectory() as tmp:
                render(chrome, args.output.resolve(), Path(tmp), name, width, height)
    with tempfile.TemporaryDirectory() as tmp:
        render(chrome, args.output.resolve(), Path(tmp), "reader", 1440, 1100, True)


if __name__ == "__main__":
    main()
