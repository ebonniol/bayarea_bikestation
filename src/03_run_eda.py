"""Run from the repository root with the Phase 3 requirements installed."""
from time import perf_counter
from pathlib import Path
import runpy

def main():
    import eda
    try:
        run(eda)
    finally:
        eda.db.close()


def run(eda):
    start=perf_counter()
    from check_file_accessibility import validate
    stages=sorted(Path(__file__).parent.glob('03[a-f]_*.py'))
    for stage in stages:
        print('Running',stage.name,flush=True)
        tick=perf_counter()
        try:
            runpy.run_path(str(stage))
        except Exception as exc:
            raise RuntimeError(f'Failed in {stage.name}') from exc
        print(f'{stage.stem} {perf_counter()-tick:.2f}s')
    if len(stages)!=6:
        raise RuntimeError('Expected six Phase 3 stages')
    eda.publish()
    runpy.run_path(str(eda.ROOT/'tests/test_eda.py'))['validate'](eda)
    validate(eda.OUT/name for name in eda.files)
    for name in eda.files:
        print(name,(eda.OUT/name).stat().st_size,'bytes')
    print(eda.figures,'figures',f'{perf_counter()-start:.2f}s overall')

if __name__=='__main__':
    main()
