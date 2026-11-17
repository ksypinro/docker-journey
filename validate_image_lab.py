"""Verify the offline image teaching artifact, repeatability, and overwrite refusal."""
import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent


def main():
    spec = importlib.util.spec_from_file_location('image_lab', ROOT/'image-lab/image_lab.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with tempfile.TemporaryDirectory(prefix='oci-teaching-check-', dir='/private/tmp') as tmp:
        root = Path(tmp)
        first = module.build(root/'one')
        second = module.build(root/'two')
        assert first == second
        for file in (root/'one').rglob('*'):
            if file.is_file():
                assert file.read_bytes() == (root/'two'/file.relative_to(root/'one')).read_bytes()
        try:
            module.build(root/'one')
        except FileExistsError:
            pass
        else:
            raise AssertionError('Existing destination was overwritten')
        report = {'offline_lab_checks': first['checks'], 'repeat_build_identical': True,
                  'existing_destination_refused': True, 'sample': first}
        (ROOT/'image-lab-validation-report.json').write_text(json.dumps(report, indent=2))
        print(json.dumps({k:v for k,v in report.items() if k != 'sample'}, indent=2))


if __name__ == '__main__':
    main()
