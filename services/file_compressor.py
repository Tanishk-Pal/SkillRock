"""Server-side smart file compression for Tanx StudyHub before cloud upload.

Compresses PDFs (content-stream compression + duplicate object removal),
images (JPG/JPEG/PNG optimization + safe max-dimension cap), and DOCX archives
before quota reservation and Supabase Storage upload.

Safety invariant: never returns a larger or corrupted file — if compression fails
or does not reduce size, returns the original bytes unchanged.
"""
import io
import logging
import zipfile

logger = logging.getLogger(__name__)


def _compress_pdf(file_bytes):
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(io.BytesIO(file_bytes))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    for page in writer.pages:
        try:
            page.compress_content_streams(level=9)
        except Exception:
            pass
    if hasattr(writer, "compress_identical_objects"):
        try:
            writer.compress_identical_objects(remove_duplication=True, remove_orphans=True)
        except Exception:
            pass
    if reader.metadata:
        try:
            writer.add_metadata(reader.metadata)
        except Exception:
            pass
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def _compress_image(file_bytes, ext):
    from PIL import Image, ImageOps

    img = Image.open(io.BytesIO(file_bytes))
    img = ImageOps.exif_transpose(img)
    max_dim = 1800
    if max(img.size) > max_dim:
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    out = io.BytesIO()
    if ext in ("jpg", "jpeg"):
        if img.mode in ("RGBA", "P", "LA"):
            img = img.convert("RGB")
        img.save(out, format="JPEG", quality=78, optimize=True, progressive=True)
    elif ext == "png":
        img.save(out, format="PNG", optimize=True, compress_level=9)
    else:
        return file_bytes
    return out.getvalue()


def _compress_docx(file_bytes):
    src = io.BytesIO(file_bytes)
    dst = io.BytesIO()
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        for item in zin.infolist():
            zout.writestr(item, zin.read(item.filename))
    return dst.getvalue()


def compress_study_file(file_bytes, ext):
    """Attempts safe compression for PDF, JPG, JPEG, PNG, and DOCX.

    Returns (final_bytes, was_compressed, original_size, final_size).
    """
    orig_size = len(file_bytes or b"")
    if orig_size <= 0:
        return file_bytes, False, 0, 0

    ext_low = str(ext or "").lower().lstrip(".")
    candidate = file_bytes
    try:
        if ext_low == "pdf":
            candidate = _compress_pdf(file_bytes)
        elif ext_low in ("jpg", "jpeg", "png"):
            candidate = _compress_image(file_bytes, ext_low)
        elif ext_low == "docx":
            candidate = _compress_docx(file_bytes)
    except Exception as exc:
        logger.debug("Compression skipped for .%s (%s): %s", ext_low, orig_size, exc)
        return file_bytes, False, orig_size, orig_size

    if candidate and 0 < len(candidate) < orig_size:
        return candidate, True, orig_size, len(candidate)
    return file_bytes, False, orig_size, orig_size
