"""One-time script to generate assets/lenssnip.ico (multi-resolution Windows icon)."""

from PIL import Image, ImageDraw


def make_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 120, 215, 255))  # Windows blue
    draw = ImageDraw.Draw(img)
    s = size / 64  # scale factor relative to 64px base

    # Magnifying-glass circle
    draw.ellipse(
        (int(10 * s), int(6 * s), int(38 * s), int(34 * s)),
        outline="white",
        width=max(1, int(3 * s)),
    )
    # Handle
    draw.line(
        (int(34 * s), int(30 * s), int(52 * s), int(48 * s)),
        fill="white",
        width=max(1, int(4 * s)),
    )
    return img


sizes = [16, 32, 48, 256]
images = [make_icon(s) for s in sizes]
images[0].save(
    "lenssnip.ico",
    format="ICO",
    append_images=images[1:],
)
print("Created lenssnip.ico")
