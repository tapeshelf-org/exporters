"""The examples in the READMEs, with `tapeshelf exporter check` of the program that the
variable TAPESHELF names. .github/workflows/test.yml builds it from the pinned version.

    TAPESHELF=../tapeshelf/bin/tapeshelf python3 -m unittest discover -s tests
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as file:
        return file.read()


def folder(test):
    """A temporary folder that goes with the test."""
    path = tempfile.mkdtemp()
    test.addCleanup(shutil.rmtree, path)
    return path


def check(*args):
    """Runs tapeshelf exporter check, and returns its output, or fails with it."""
    program = os.environ.get("TAPESHELF", "")
    if not os.path.isfile(program) or not os.access(program, os.X_OK):
        raise AssertionError("TAPESHELF has to name the program tapeshelf, such as ../tapeshelf/bin/tapeshelf after make build there")
    done = subprocess.run([program, "exporter", "check", *args], capture_output=True, text=True, timeout=60)
    if done.returncode != 0:
        raise AssertionError(f"tapeshelf exporter check {' '.join(args)}: {done.returncode}\n{done.stdout}{done.stderr}")
    return done.stdout


class Exporter:
    """An exporter on the kit, on a free port. Only the variables given here reach it."""

    def __init__(self, test, program, **environ):
        self.log = []
        environ = {"PATH": os.environ["PATH"], "PYTHONPATH": os.path.join(ROOT, "kit"), "PYTHONDONTWRITEBYTECODE": "1",
                   "TMPDIR": folder(test), "HOST": "127.0.0.1", "PORT": "0", **environ}
        self.process = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, program)], env=environ, text=True,
                                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        test.addCleanup(self.stop)
        late = threading.Timer(30, self.process.kill)
        late.start()
        port = None
        for line in self.process.stderr:
            self.log.append(line)
            found = re.search(r"on port ([0-9]+)$", line.rstrip("\n"))
            if found:
                port = found.group(1)
                break
        late.cancel()
        if port is None:
            raise AssertionError(f"{program} never said on which port it listens:\n{''.join(self.log)}")
        self.address = "http://127.0.0.1:" + port
        # The log has to be read, or the exporter waits when the pipe is full.
        self.reader = threading.Thread(target=lambda: self.log.extend(self.process.stderr), daemon=True)
        self.reader.start()

    def stop(self):
        self.process.terminate()
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stderr.close()


class TheSampleExporter(unittest.TestCase):
    def test_the_tables_in_its_readme(self):
        tables = re.findall(r"\n```csv\n(.*?)```", read("sample/README.md"), re.S)
        self.assertEqual(len(tables), 2)
        tables_at = folder(self)
        sample = Exporter(self, "sample/exporter.py", FOLDER=tables_at, CALLED="document documents")
        for table, fields in zip(tables, ["director, genre, minutes", "kind, person (filter), place, pages"]):
            # utf-8-sig, as Excel writes it
            with open(os.path.join(tables_at, "entries.csv"), "w", encoding="utf-8-sig", newline="") as file:
                file.write(table)
            out = check(sample.address)
            self.assertIn("\nfields     " + fields + "\n", "\n" + out)
            self.assertIn("one document, many documents", out)
            self.assertIn("\nview ", "\n" + out)


class TheExporterForRomM(unittest.TestCase):
    def test_the_examples_for_folders(self):
        readme = read("romm/README.md")
        self.assertIn("`ROMM_FOLDERS: roms=games`", readme)
        several = textwrap.dedent(re.search(r"\nROMM_FOLDERS: \|\n((?: +\S.*\n)+)", readme).group(1))
        token = os.path.join(folder(self), "token")
        with open(token, "w", encoding="utf-8") as file:
            file.write("rmm_madeup\n")
        romm = Exporter(self, "romm/madeup.py")
        # How many games of madeup.py are in each folder of a collection.
        for lines, games in [("roms=games", {"games": 9, "games/ps4": 2, "games/ps5": 3}),
                             (several, {"games": 6, "consoles/ps4": 2, "games/ps5": 3, "consoles/PS Vita": 1})]:
            exporter = Exporter(self, "romm/exporter.py", ROMM_URL=romm.address + "/consoles", ROMM_TOKEN_FILE=token, ROMM_FOLDERS=lines)
            for where, many in games.items():
                out = check("--folder", where, exporter.address)
                self.assertIn(f"\nentries    {many}, and 0 left out; 0 are not in the folder {where}\n", out)

    def test_the_example_for_compose_closes_it_in(self):
        found = re.search(r"\n *```yaml\n(.*?)\n *```", read("romm/README.md"), re.S)
        lines = textwrap.dedent(found.group(1)).splitlines()
        # The lines of the service, without their indentation and comments.
        service = []
        for line in lines[lines.index("  romm-exporter:") + 1:]:
            if line.strip() and not line.startswith("    "):
                break
            service.append(line.split(" #")[0].strip())
        self.assertIn("read_only: true", service)
        self.assertIn("cap_drop: [ALL]", service)
        self.assertIn("secrets: [romm_token]", service)
        self.assertFalse([line for line in service if line.startswith("ports:")])
        self.assertRegex("\n".join(lines), r"\nsecrets:\n  romm_token:\n    file: \S+")

        volumes = service[service.index("volumes:") + 1:]
        volumes = [line[2:] for line in volumes[:next((i for i, line in enumerate(volumes) if not line.startswith("- ")), len(volumes))]]
        self.assertEqual(len(volumes), 2, volumes)
        build = next(line for line in service if line.startswith("build: "))[len("build: "):]
        # The repository is in the folder exporters beside docker-compose.yml.
        for path in [build + "/Dockerfile", volumes[0].split(":/exporter:ro")[0] + "/exporter.py"]:
            self.assertTrue(path.startswith("./exporters/"), path)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, path[len("./exporters/"):])), path)


if __name__ == "__main__":
    unittest.main()
