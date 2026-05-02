import json
from webera.storage import Store
from webera.cli import build_parser, main


def test_store_roundtrip(tmp_path):
    store=Store(tmp_path/"w.db")
    rowid=store.save("lamp", {"baseline": 50})
    rows=store.list()
    assert rowid == 1
    assert rows[0]["payload"]["baseline"] == 50

def test_parser_sample():
    args=build_parser().parse_args(["sample"])
    assert args.command == "sample"

def test_cli_sample_outputs_json(capsys):
    assert main(["sample"]) == 0
    data=json.loads(capsys.readouterr().out)
    assert "estimates" in data
