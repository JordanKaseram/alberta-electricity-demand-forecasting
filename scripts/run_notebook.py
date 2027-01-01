"""Execute a project notebook with the active Python environment."""
import argparse
import json
import os
from pathlib import Path
import sys

import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
from jupyter_client.kernelspec import KernelSpecManager


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notebook', nargs='?', default='notebooks/01_eda.ipynb')
    args = parser.parse_args()
    path = (root / args.notebook).resolve()
    if not path.is_relative_to(root / 'notebooks') or path.suffix != '.ipynb':
        parser.error('Choose a notebook under notebooks/.')
    runtime = root / '.venv' / 'notebook_runtime'
    spec_dir = runtime / 'kernels' / 'alberta-demand'
    spec_dir.mkdir(parents=True, exist_ok=True)
    (spec_dir / 'kernel.json').write_text(json.dumps({
        'argv': [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}'],
        'display_name': 'Alberta demand', 'language': 'python',
    }))
    os.environ.setdefault('MPLCONFIGDIR', str(runtime / 'matplotlib'))
    os.environ.setdefault('IPYTHONDIR', str(runtime / 'ipython'))
    notebook = nbformat.read(path, as_version=4)
    client = NotebookClient(
        notebook, timeout=180, kernel_name='alberta-demand',
        resources={'metadata': {'path': str(path.parent)}},
    )
    client.km = KernelManager(
        kernel_name='alberta-demand',
        kernel_spec_manager=KernelSpecManager(kernel_dirs=[str(spec_dir.parent)]),
    )
    try:
        client.execute()
    finally:
        # Clean up if nbclient has not already shut down the kernel.
        if client.km is not None and client.km.has_kernel:
            client.km.shutdown_kernel(now=True)
    nbformat.write(notebook, path)
    print(f'Executed {path.relative_to(root)}')


if __name__ == '__main__':
    main()
