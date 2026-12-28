import base64, io, json, os, traceback
from contextlib import redirect_stdout
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
with open(os.path.join(base_dir, 'data', 'nb_cells_spec.json'), 'r', encoding='utf-8') as f:
    spec = json.load(f)

ns = {}
nb_cells = []
exec_count = 0
for ctype, src in spec:
    lines = [l + '\n' for l in src.split('\n')]
    if lines: lines[-1] = lines[-1].rstrip('\n')
    if ctype == 'markdown':
        nb_cells.append({'cell_type': 'markdown', 'metadata': {}, 'source': lines})
    else:
        exec_count += 1
        outputs = []
        buf = io.StringIO()
        plt.close('all')
        with redirect_stdout(buf):
            exec(compile(src, f'<cell-{exec_count}>', 'exec'), ns)
        out_txt = buf.getvalue()
        if out_txt:
            out_lines = [l + '\n' for l in out_txt.rstrip('\n').split('\n')]
            outputs.append({'output_type': 'stream', 'name': 'stdout', 'text': out_lines})
        for fignum in plt.get_fignums():
            fig = plt.figure(fignum)
            img_buf = io.BytesIO()
            fig.savefig(img_buf, format='png', dpi=130, bbox_inches='tight')
            img_b64 = base64.b64encode(img_buf.getvalue()).decode('ascii')
            outputs.append({'output_type': 'display_data', 'data': {'image/png': img_b64, 'text/plain': ['<Figure>']}, 'metadata': {}})
        plt.close('all')
        nb_cells.append({'cell_type': 'code', 'execution_count': exec_count, 'metadata': {}, 'outputs': outputs, 'source': lines})

nb_json = {
    'cells': nb_cells,
    'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}, 'language_info': {'name': 'python', 'version': '3.13'}},
    'nbformat': 4, 'nbformat_minor': 5
}
out_path = os.path.join(base_dir, 'presilicon_verification_analytics.ipynb')
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(nb_json, f, indent=1)
print('NOTEBOOK_OK:', out_path, 'code_cells:', exec_count, 'bytes:', os.path.getsize(out_path))