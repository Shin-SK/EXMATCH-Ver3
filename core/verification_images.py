from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError


MAX_VERIFICATION_IMAGE_BYTES = 10 * 1024 * 1024


def normalize_verification_image(upload):
    payload = upload.read(MAX_VERIFICATION_IMAGE_BYTES + 1)
    if len(payload) > MAX_VERIFICATION_IMAGE_BYTES:
        raise ValueError("ファイルサイズは10MB以下にしてください")
    try:
        with Image.open(BytesIO(payload)) as source:
            if source.format not in {"JPEG", "PNG", "WEBP"} or source.width * source.height > 24_000_000:
                raise ValueError("画像の形式またはサイズをご確認ください")
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((2400, 2400))
            output = BytesIO()
            image.save(output, format="JPEG", quality=90)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("有効な画像を選択してください") from exc
