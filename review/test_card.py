"""Render a hostile label as inert text and verify that the offline card starts on the supplied report."""
import json
from pathlib import Path
import subprocess
import tempfile
import sys

from card import render

HERE = Path(__file__).resolve().parent
packet = json.loads((HERE/"after.json").read_bytes())
packet["systems"][0]='</script><script>doNotRun()</script>& "x"'
html = render(packet)
if html.count('</script>') != 1 or 'doNotRun()</script>' in html:
    raise ValueError("script boundary")
program = r"""
const vm=require('node:vm'), fs=require('node:fs'),assert=require('node:assert/strict');
const text=fs.readFileSync(process.argv[1],'utf8');
const nodes={};
const mock={document:{documentElement:{},addEventListener(){},getElementById(id){
  return nodes[id]??={textContent:'',innerHTML:'',addEventListener(){}}}}};
vm.runInNewContext(text.split('<script>')[1].split('</script>')[0],mock);
assert(nodes.body.innerHTML.includes('&lt;/script&gt;&lt;script&gt;doNotRun()'));
assert(nodes.body.innerHTML.includes('Overtake possible'));
assert(!nodes.body.innerHTML.includes('<script>'));
assert(!nodes.body.innerHTML.includes('id="reveal"'));
"""
with tempfile.TemporaryDirectory() as d:
    page=Path(d)/"report.html"
    page.write_text(html,encoding="utf8")
    subprocess.run(["node","-e",program,str(page)],check=True)
print("Standalone card: recomputation and label escaping OK.")
