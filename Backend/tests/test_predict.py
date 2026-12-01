import json
import zipfile

from predict import _load_model_compatibly


def test_load_strips_empty_quantization_config_without_changing_artifact(tmp_path):
    path = tmp_path / "model.keras"
    original_config = {"layers": [{"config": {"quantization_config": None}}]}
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("config.json", json.dumps(original_config))
        archive.writestr("model.weights.h5", b"weights")

    expected_model = object()

    def fake_load_model(compatible_path, compile):
        assert compile is False
        assert compatible_path != path
        with zipfile.ZipFile(compatible_path) as archive:
            config = json.loads(archive.read("config.json"))
        assert "quantization_config" not in config["layers"][0]["config"]
        return expected_model

    assert _load_model_compatibly(path, fake_load_model) is expected_model
    with zipfile.ZipFile(path) as archive:
        unchanged_config = json.loads(archive.read("config.json"))
    assert unchanged_config == original_config
