"""Stage the aquascape model and cold-open it before publishing."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import uuid


MODEL = '造景石与珊瑚摆位.FCStd'
DIAGRAM = '造景石与珊瑚支架.png'


def publish_aquascape(repo, source, delivery, *, mesh=None, sites=None):
    data = source.parent / '数据' / '造景'
    inputs = {'stone.obj': mesh or data / 'stone.obj', 'sites.json': sites or data / 'sites.json'}
    for name, path in inputs.items():
        if not path.is_file():
            option = '--mesh' if name == 'stone.obj' else '--sites'
            raise FileNotFoundError(f'缺少造景建模数据 {path}。可用 {option} 指定已有文件。')

    run = repo / '.work' / f'造景FreeCAD-{uuid.uuid4().hex[:10]}'
    for directory in ('build-cache', 'audit-cache', 'inputs', '发布前完整快照'):
        (run / directory).mkdir(parents=True)

    for name, path in inputs.items():
        shutil.copy2(path, run / 'inputs' / name)

    targets = [delivery / MODEL, delivery / '细节' / DIAGRAM]
    for target in targets:
        if target.is_file():
            shutil.copy2(target, run / '发布前完整快照' / target.name)

    freecad = Path.home() / 'Applications/FreeCAD.app/Contents/Resources/bin/freecad'
    macro = source / '造景石与珊瑚摆位.FCMacro'
    model = run / MODEL
    config = run / 'user.cfg'

    def execute(phase, cache, *files):
        environment = os.environ.copy()
        environment.update(
            FREECAD_USER_TEMP=str(run / cache),
            FISHPLAN_AQUASCAPE_RUN=str(run),
            FISHPLAN_AQUASCAPE_PHASE=phase,
        )
        with (run / f'{phase}.log').open('w') as log:
            subprocess.run(
                [freecad, '-u', str(config), '-l', '--log-file', str(run / f'{phase}-App.log'), *files],
                env=environment, cwd=repo, stdout=log, stderr=subprocess.STDOUT, check=True,
            )
        error = run / f'{phase}-error.log'
        if error.exists():
            raise RuntimeError(f'{run}\n{error.read_text()}')

    execute('build', 'build-cache', str(macro))
    if not model.is_file() or model.stat().st_size == 0:
        raise RuntimeError(f'FreeCAD 未保存造景模型，见 {run}')

    # Pass the staged model before the macro to exercise normal startup opening.
    execute('audit', 'audit-cache', str(model), str(macro))
    report = json.loads((run / 'audit.json').read_text())
    if not report['ok'] or report['partial']:
        raise RuntimeError(f'造景模型未通过冷启动验收，见 {run}')

    drawing_python = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'
    subprocess.run([drawing_python, source / '造景支架图.py', run], check=True)
    if any((run / target.name).stat().st_size == 0 for target in targets):
        raise RuntimeError(f'造景交付文件为空，见 {run}')

    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        pending = target.with_name(f'.{target.name}.{run.name}.pending')
        shutil.copy2(run / target.name, pending)
        pending.replace(target)
    print(json.dumps({'run': str(run), 'published': [str(path) for path in targets], 'audit': report},
                     ensure_ascii=False))
