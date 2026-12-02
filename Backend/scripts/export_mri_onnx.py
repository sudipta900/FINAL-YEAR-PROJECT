"""Export the existing MRI checkpoint to CPU ONNX, including Grad-CAM outputs."""
import argparse
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import config  # Loads the local .env Torch path when present.
from mri_runtime import MRI_DIR, load_mri_model


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=MRI_DIR / "mri_inference.onnx")
    parser.add_argument("--opset", type=int, default=17)
    args = parser.parse_args()
    import onnx
    model, _ = load_mri_model()
    import torch
    from torch import nn
    from torch.nn import functional as F

    torch.set_num_threads(1)

    class ExportGraph(nn.Module):
        def __init__(self, source):
            super().__init__()
            self.source = source

        def forward(self, image):
            # The Grad-CAM activation is taken before the final VGG max-pool.
            activation = self.source.features[:30](image)
            pooled = self.source.pool(self.source.features[30:](activation)).flatten(1)
            first = F.linear(pooled, self.source.head[1].weight, self.source.head[1].bias)
            hidden = F.relu(first)
            logits = self.source.head[4](self.source.head[3](hidden))
            active = (first > 0).to(first.dtype)
            # d(logit[class])/d(global-average-pooled feature), analytically.
            head_gradient = torch.einsum(
                "oh,bh,hc->boc", self.source.head[4].weight, active,
                self.source.head[1].weight,
            )
            return activation, logits, head_gradient

    args.output.parent.mkdir(parents=True, exist_ok=True)
    wrapper = ExportGraph(model).eval()
    sample = torch.zeros((1, 3, 224, 224), dtype=torch.float32)
    torch.onnx.export(
        wrapper, sample, str(args.output), opset_version=args.opset,
        input_names=["image"],
        output_names=["last_conv_activation", "logits", "head_gradient"],
        dynamo=False, do_constant_folding=True,
    )
    graph = onnx.load(str(args.output))
    onnx.checker.check_model(graph)
    print(f"Exported {args.output} ({args.output.stat().st_size} bytes); ONNX checker passed.")


if __name__ == "__main__":
    main()
