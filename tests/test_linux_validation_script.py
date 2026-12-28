"""Offline shell ownership tests. Docker is a stub; no daemon is contacted."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.name == 'posix' and shutil.which('bash') and shutil.which('timeout'),
                     'Requires a POSIX shell; exercised separately on the local Linux runner')
class LinuxValidationOwnership(unittest.TestCase):
    def run_case(self, collision, cleanup_failure=False):
        script = Path(__file__).resolve().parents[1] / 'scripts/run_linux_validation.sh'
        # Docker's validation /tmp is noexec. Only this test's executable
        # Docker stub needs an executable filesystem.
        with tempfile.TemporaryDirectory(prefix='idf-shell-fixture-', dir=Path.home()) as directory:
            root = Path(directory)
            (root / 'evidence').mkdir()
            (root / 'bin').mkdir()
            docker = root / 'bin/docker'
            docker.write_text('''#!/bin/bash
printf '%s\\n' "$*" >> "$IDF_STUB_LOG"
case "$1" in
  run)
    if [[ "$IDF_STUB_COLLISION" = 1 ]]; then exit 125; fi
    while (( $# )); do
      if [[ "$1" = --cidfile ]]; then printf '%064d' 1 > "$2"; break; fi
      shift
    done
    ;;
  inspect) printf '0 false 4294967296 2000000000 128\\n';;
  rm) if [[ "$IDF_STUB_CLEANUP_FAILURE" = 1 ]]; then exit 1; fi;;
esac
''', encoding='utf-8')
            docker.chmod(0o700)
            env = dict(os.environ, PATH=str(root / 'bin') + os.pathsep + os.environ['PATH'],
                       IDF_STUB_LOG=str(root / 'calls'), IDF_STUB_COLLISION=str(int(collision)),
                       IDF_STUB_CLEANUP_FAILURE=str(int(cleanup_failure)))
            result = subprocess.run(['bash', str(script), 'production', 'smoke'], cwd=root,
                                    env=env, capture_output=True, timeout=10)
            self.assertTrue((root / 'calls').is_file(), result.stderr.decode(errors='replace'))
            calls = (root / 'calls').read_text().splitlines()
            self.assertEqual(result.returncode, 125 if collision else 1 if cleanup_failure else 0)
            self.assertEqual(bool(list((root / 'evidence').glob('*-cid.*'))), cleanup_failure)
            return calls

    def test_name_collision_never_inspects_or_removes_existing_container(self):
        calls = self.run_case(True)
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0].startswith('run '))

    def test_cleanup_targets_only_id_returned_by_this_run(self):
        calls = self.run_case(False)
        identity = '0' * 63 + '1'
        self.assertEqual(len(calls), 3)
        self.assertTrue(calls[1].startswith(f'inspect {identity} '))
        self.assertEqual(calls[2], f'rm -f {identity}')

    def test_cleanup_failure_fails_run_and_retains_owned_id_evidence(self):
        calls = self.run_case(False, cleanup_failure=True)
        self.assertTrue(calls[-1].startswith('rm -f '))


if __name__ == '__main__':
    unittest.main()
