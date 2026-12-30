"""Compare exact RGBA screenshots and return a bounded difference mask to Forge."""

import base64
import hashlib
import io

from PIL import Image, ImageChops

SCHEMA = {
    "type": "object",
    "required": ["forge_images"],
    "additionalProperties": False,
    "properties": {
        "forge_images": {
            "type": "object",
            "required": ["baseline", "actual"],
            "additionalProperties": False,
            "properties": {
                "baseline": {"type": "object"},
                "actual": {"type": "object"},
            },
        }
    },
}


def compare(request):
    refs = request["input"]["forge_images"]
    data = request["context"]["image_data"]
    if set(refs) != set(data) or set(data) != {"baseline", "actual"}:
        raise ValueError

    def decode(name):
        raw = base64.b64decode(data[name], validate=True)
        ref = refs[name]
        if (
            ref["plugin"] != "qa-visual"
            or hashlib.sha256(raw).hexdigest() != ref["sha256"]
        ):
            raise ValueError
        with Image.open(io.BytesIO(raw), formats=["PNG"]) as img:
            if (
                img.size != (ref["width"], ref["height"])
                or img.width * img.height > 12_000_000
            ):
                raise ValueError
            return img.convert("RGBA")

    left = decode("baseline")
    right = decode("actual")
    result = {"images": refs, "comparison": "size-changed", "changed_pixels": None}
    if left.size != right.size:
        return {"output": result}
    diff = ImageChops.difference(left, right)
    mask = diff.getchannel(0)
    for channel in (1, 2, 3):
        mask = ImageChops.lighter(mask, diff.getchannel(channel))
    mask = mask.point([0] + [255] * 255)
    count = mask.histogram()[255]
    result.update(
        changed_pixels=count,
        comparison="changed" if count else "identical",
        bounds=mask.getbbox(),
    )
    if not count:
        return {"output": result}
    # Report full-resolution counts. Bound the review image even for high-entropy input.
    mask.thumbnail((640, 640), Image.Resampling.BOX)
    buffer = io.BytesIO()
    mask.save(buffer, format="PNG")
    return {
        "output": result,
        "image_artifacts": {
            "difference": base64.b64encode(buffer.getvalue()).decode("ascii")
        },
    }
