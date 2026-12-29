"""Exercise the standalone pages with headless Chrome on a Linux test runner."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "demo": "docs/index.html",
    "reader": "review/BenchFlip-Review.html",
    "audit": "ui/BenchFlip-Audit.html",
    "classic": "classic/index.html",
}
DEMO_PROBE = r"""
    const byId = id => document.getElementById(id)
    const pressed = (button, value) => button.getAttribute('aria-pressed') === String(value)
    const tasks = () => [...document.querySelectorAll('button[data-task]')]
    const score = (bits, removed) =>
      [...bits].reduce((sum, bit, i) => sum + (removed.includes(i) ? 0 : Number(bit)), 0)
    const sameGroup = (i, j) => Math.floor(i / 2) === Math.floor(j / 2)
    const choices = [[]]
    // Enumerate the legal subsets independently of the page's controls.
    for (let i = 0; i < 6; i++) {
      choices.push([i])
      for (let j = i + 1; j < 6; j++) {
        if (!sameGroup(i, j)) choices.push([i, j])
      }
    }
    check(choices.length === 19, 'expected 19 legal subsets')
    check(pressed(byId('same'), true), 'expected shared passes on load')
    const counts = [...document.querySelectorAll('.fig li b')].map(el => Number(el.textContent))
    check(counts.join() === '150,66,321,69', 'HAL categories in Table 2')
    const segments = [...document.querySelectorAll('.track i')]
    check(segments.length === counts.length && segments.every((el, i) =>
          Number(el.style.flexGrow) === counts[i] && el.offsetWidth > 0), 'HAL chart weights')
    for (const [mode, b, wins] of [['same', '001011', 0], ['different', '000111', 1]]) {
      const state = removed => {
        const label = mode + ' minus ' + (removed.map(i => i + 1).join(',') || 'none')
        check(pressed(byId('same'), mode === 'same') &&
              pressed(byId('different'), mode === 'different'), label + ': mode')
        check(byId('a').textContent.trim() === String(score('101011', removed)), label + ': A')
        check(byId('b').textContent.trim() === String(score(b, removed)), label + ': B')
        check(byId('wins').textContent.trim() === String(wins), label + ': total overtakes')
        const bars = [...byId('breakdown').children]
        check(bars.length === choices.length && bars.every(bar =>
              bar.offsetWidth > 0 && bar.offsetHeight >= 16), label + ': invisible outcome')
        check(bars.filter(bar => bar.classList.contains('active')).length === 1,
              label + ': current selection')
        const buttons = tasks()
        check(buttons.length === 6, label + ': task count')
        buttons.forEach((button, i) => {
          const selected = removed.includes(i)
          const blocked = !selected && (removed.length === 2 || removed.some(j => sameGroup(i, j)))
          check(button.dataset.task === String(i + 1) && pressed(button, selected) &&
                button.disabled === blocked, label + ': task ' + (i + 1))
        })
      }
      if (mode === 'different') byId(mode).click()
      byId('reset').click()
      let overtakes = 0
      for (const removed of choices) {
        for (const i of removed) tasks()[i].click()
        state(removed)
        if (Number(byId('b').textContent) > Number(byId('a').textContent)) overtakes++
        byId('reset').click()
        state([])
      }
      check(overtakes === wins, mode + ': observed overtake count')
      byId('example').click()
      const example = tasks().flatMap((button, i) => pressed(button, true) ? [i] : [])
      check(choices.some(c => c.join() === example.join()), mode + ': illegal example')
      state(example)
      check(score(b, example) - score('101011', example) === wins, mode + ': example result')
      layout()
      toggle()
      check(lang() === 'fr', mode + ': translated example')
      state(example)
      const visited = new Set()
      for (const bar of byId('breakdown').querySelectorAll('button')) {
        bar.click()
        const selected = tasks().flatMap((button, i) => pressed(button, true) ? [i] : [])
        state(selected)
        check(bar.classList.contains('active'), mode + ': wrong active outcome')
        visited.add(selected.join())
        layout()
      }
      check(choices.every(c => visited.has(c.join())), mode + ': missing selectable outcome')
      toggle()
      byId('reset').click()
      state([])
    }
    byId('same').click()
    check(pressed(byId('same'), true), 'restore shared passes')
"""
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
    __DEMO__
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
    probe = probe.replace("__DEMO__", DEMO_PROBE if name == "demo" else "")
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
