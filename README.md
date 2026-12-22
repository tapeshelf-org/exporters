# Exporters for tapeshelf

> [!WARNING]
> **Do not use this yet.** tapeshelf has no version 1.0 and has never been tested with a real tape drive. Until 1.0, the contract between tapeshelf and the exporters may change without notice.

[tapeshelf](https://github.com/tapeshelf-org/tapeshelf) archives files to LTFS tapes. It knows their names, sizes and places, but not what they are. An exporter is a small web server beside it that knows: asked about a collection of files, it answers with titles, descriptions and pictures. tapeshelf shows them as the summary of the collection and writes them onto every tape beside the files.

The contract between the two is [`docs/exporters.md`](https://github.com/tapeshelf-org/tapeshelf/blob/main/docs/exporters.md) in the repository of tapeshelf. It says what an exporter receives and sends, its limits, and how to write one in any language. This repository has exporters that follow it, and the kit for writing one in Python.

| Folder | What it is |
| --- | --- |
| [`kit`](kit) | `tapeshelf_exporter.py`, with which an exporter in Python is one function, and the image that runs such an exporter. Python 3.9 or newer, only the standard library. "The kit" in `docs/exporters.md` describes it |
| [`sample`](sample/README.md) | describes files from a table that you write yourself, without programming. The example for exporters on the kit |
| [`romm`](romm/README.md) | describes the games of a [RomM](https://github.com/rommapp/romm) server, with their covers. `madeup.py` plays RomM for the tests |

## Use one

An exporter runs in a container of its own, beside tapeshelf in the same `docker-compose.yml`. Put this repository into the folder `exporters` beside that file:

```sh
git clone https://github.com/tapeshelf-org/exporters
```

The examples, "Running an exporter" in `docs/exporters.md` and the README of each exporter, then build `./exporters/kit` and mount the folder of the exporter, such as `./exporters/romm`. Before you set the address in the settings of a collection, `tapeshelf exporter check` shows what tapeshelf would get; each README says how.

## Tests

`.github/workflows/test.yml` tests the exporters against one version of tapeshelf, `TAPESHELF_REF` at its top:

1. It builds `tapeshelf` of that version and runs its `make test-exporters` with the exporters of this repository. Those are the tests of tapeshelf that run exporters: the kit, the sample exporter, the exporter for RomM against `madeup.py`, and a write job that asks both.
2. `tests/` runs the examples in the READMEs with `tapeshelf exporter check` of that version.
3. It builds the images and asks the sample exporter in its container.

The same on your computer, with a checkout of tapeshelf beside this one:

```sh
make -C ../tapeshelf build test-exporters EXPORTERS="$PWD"
TAPESHELF=../tapeshelf/bin/tapeshelf python3 -m unittest discover -s tests
```

The contract only grows, so an exporter keeps working with newer versions of tapeshelf. Raise `TAPESHELF_REF` in a commit of its own when an exporter needs something new of it.

tapeshelf keeps copies of `kit`, of `sample` without its README and of `romm` without its README in its folder `test/exporters`, for its own tests. After a change here, copy the changed files there unchanged.

## Licence

GNU Affero General Public License, version 3; see `LICENSE`.
