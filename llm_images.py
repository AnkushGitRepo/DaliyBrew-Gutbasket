"""Image generation for the Part A design assets (Nano Banana 3). Used only by scripts/make_assets.py, never by the bot.
Kept apart from llm.py so asset work cannot change the code the benchmark results were produced with."""
from typing import Any, Optional

from llm import load_config, make_client, redact


def generate_image(prompt: str, aspect_ratio: str = "3:4", image_size: str = "1K", transparent: bool = True,
                   config: Optional[dict] = None, client: Any = None) -> bytes:
    """One image from Nano Banana 3 as PNG bytes. Used only by scripts/make_assets.py, never by the bot."""
    import base64

    cfg = config or load_config()
    model = cfg["models"]["image"]
    client = client or make_client(model["api_version"], model.get("timeout_s"))
    response_format = {"type": "image", "mime_type": "image/png", "aspect_ratio": aspect_ratio, "image_size": image_size}
    if transparent:
        response_format["background"] = "transparent"
    try:
        interaction = client.interactions.create(model=model["id"], input=prompt, response_format=response_format, store=False)
        return base64.b64decode(interaction.output_image.data)
    except Exception as error:
        raise RuntimeError(redact(f"{type(error).__name__}: {error}")[:500]) from None


def generate_layered_svg(prompt: str, aspect_ratio: str = "3:4", image_size: str = "2K", config: Optional[dict] = None, client: Any = None) -> dict:
    """Layered, editable SVG (with a flattened PNG preview) from Nano Banana 3. Returns {mime_type: bytes}. Used only by scripts/make_assets.py."""
    import base64

    cfg = config or load_config()
    model = cfg["models"]["image"]
    client = client or make_client(model["api_version"], 300)
    try:
        interaction = client.interactions.create(
            model=model["id"], input=prompt, response_modalities=["text", "image"],
            generation_config={"image_config": {"task": "svg_layering"}, "thinking_level": "medium"},
            response_format={"type": "image", "aspect_ratio": aspect_ratio, "image_size": image_size}, store=False,
        )
        found = {}
        for step in interaction.steps:
            if getattr(step, "type", "") != "model_output":
                continue
            for item in step.content:
                if getattr(item, "type", "") == "image" and getattr(item, "data", None):
                    found[item.mime_type] = base64.b64decode(item.data)
        return found
    except Exception as error:
        raise RuntimeError(redact(f"{type(error).__name__}: {error}")[:500]) from None
