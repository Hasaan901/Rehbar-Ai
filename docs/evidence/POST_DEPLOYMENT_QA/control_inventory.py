"""Static UI call-site inventory. Dynamic instances may differ."""
import ast,json
from pathlib import Path
root=Path.cwd()
controls={'button','download_button','selectbox','radio','text_input','number_input','text_area','checkbox','toggle','form','form_submit_button','expander','slider','multiselect','date_input','tabs','popover','link_button'}
rows=[]
for p in [root/'app.py',*sorted((root/'views').glob('*.py'))]:
 tree=ast.parse(p.read_text())
 for node in ast.walk(tree):
  if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in controls:
   rows.append({'path':str(p.relative_to(root)),'line':node.lineno,'control':node.func.attr})
rows.sort(key=lambda r:(r['path'],r['line']))
out=Path(__file__).parent
(out/'ui_control_inventory.json').write_text(json.dumps(rows,indent=2))
print(len(rows),'static interactive control call sites; dynamic instances and conditional branches vary')
