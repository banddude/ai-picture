"""Unprompted, on-device image captioning. No image paths or network clients."""
from io import BytesIO
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image


def words(tokens, vocabulary):
    # Keep only ordinary words from the model, never prompt-control syntax.
    raw = "".join(vocabulary.get(i, "") for i in tokens).replace("Ġ", " ")
    return " ".join(re.findall("[a-zA-Z]+", raw)[:16])


def describe(eye, data):
    sys.path.insert(0, str(eye / "python"))
    import onnxruntime as ort
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = 2
    settings.inter_op_num_threads = 1
    settings.log_severity_level = 3

    def load(name):
        return ort.InferenceSession(str(eye / name), settings, providers=["CPUExecutionProvider"])

    with Image.open(BytesIO(data)) as image:
        if image.width * image.height > 12_000_000:
            raise ValueError("Unexpected source size")
        reduced = image.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR)
    rgb = np.asarray(reduced, dtype=np.float32) / 127.5 - 1
    states = load("encoder.onnx").run(["last_hidden_state"],
                                       {"pixel_values": rgb.transpose(2, 0, 1)[None]})[0]
    decoder = load("decoder.onnx")
    ids = [50256]
    for _ in range(18):
        result = decoder.run(["logits"], {"input_ids": np.array([ids], dtype=np.int64),
                                         "encoder_hidden_states": states})[0]
        token = int(result[0, -1].argmax())
        if token == 50256:
            break
        ids.append(token)
        if len(ids) >= 7 and ids[-3:] == ids[-6:-3]:
            del ids[-3:]
            break
    vocab = {i: text for text, i in json.loads((eye / "vocab.json").read_text()).items()}
    return words(ids[1:], vocab)


if __name__ == "__main__":
    if sys.stdin.isatty() or sys.stdout.isatty():
        sys.exit("Use the private image pipe")
    print(describe(Path(sys.argv[1]), sys.stdin.buffer.read(12_000_000)))
