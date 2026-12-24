"""Execute the EDA notebook with the current Python environment, from repo root."""
import os
from pathlib import Path
import sys
import nbformat
from nbclient import NotebookClient
from jupyter_client.kernelspec import KernelSpecManager
import json

root = Path(__file__).resolve().parents[1]
# Use a project-local kernel spec rather than modifying a user's Jupyter installation.
kernels = root / '.venv' / 'share' / 'jupyter' / 'kernels'
spec = kernels / 'alberta-demand'
spec.mkdir(parents=True, exist_ok=True)
(spec / 'kernel.json').write_text(json.dumps({
    'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],
    'display_name':'Alberta demand', 'language':'python'}))
os.environ.setdefault('MPLCONFIGDIR',str(root / '.venv' / 'matplotlib'))
os.environ.setdefault('IPYTHONDIR',str(root / '.venv' / 'ipython'))
path = root / 'notebooks' / '01_demand_eda.ipynb'
nb = nbformat.read(path,as_version=4)
client = NotebookClient(nb,timeout=180,kernel_name='alberta-demand',resources={'metadata':{'path':str(root)}},
                        kernel_manager_class=__import__('jupyter_client').KernelManager)
client.km = __import__('jupyter_client').KernelManager(kernel_name='alberta-demand',kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(kernels)]))
client.execute()
nbformat.write(nb,path)
print(f'Executed {path.relative_to(root)}')
