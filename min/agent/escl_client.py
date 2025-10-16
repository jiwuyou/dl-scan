import os
import time
from typing import Optional
import requests
from urllib.parse import urljoin


FMT_TO_MIME = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "pdf": "application/pdf",
}


def inches_to_pixels(inches: float, dpi: int) -> int:
    return int(round(inches * dpi))


def build_scan_settings_xml(mtype: str, mode: str, dpi: int, width_px: int, height_px: int) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<scan:ScanSettings xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm"
                   xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03">
  <pwg:Version>2.5</pwg:Version>
  <pwg:ScanRegion>
    <pwg:Width>{width_px}</pwg:Width>
    <pwg:Height>{height_px}</pwg:Height>
    <pwg:XOffset>0</pwg:XOffset>
    <pwg:YOffset>0</pwg:YOffset>
  </pwg:ScanRegion>
  <scan:ColorMode>{mode}</scan:ColorMode>
  <pwg:InputSource>Platen</pwg:InputSource>
  <scan:DocumentFormat>{mtype}</scan:DocumentFormat>
  <scan:XResolution>{dpi}</scan:XResolution>
  <scan:YResolution>{dpi}</scan:YResolution>
</scan:ScanSettings>
"""


def stream_to_file(resp: requests.Response, outfile: str) -> int:
    resp.raise_for_status()
    total = 0
    with open(outfile, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                total += len(chunk)
    return total


def scan_to_file(host: str, dpi: int, mode: str, fmt: str, outfile: str, retries: int = 30, delay: float = 1.0):
    """
    Call eSCL scanner and save the NextDocument to outfile.

    Raises requests.RequestException on network errors.
    """
    fmt = fmt.lower()
    mtype = FMT_TO_MIME.get(fmt)
    if not mtype:
        raise ValueError(f"Unsupported format: {fmt}")

    width_px = inches_to_pixels(8.5, dpi)
    height_px = inches_to_pixels(11.0, dpi)
    xml_body = build_scan_settings_xml(mtype, mode, dpi, width_px, height_px)

    base_url = f"http://{host}:80/"
    scan_jobs_url = urljoin(base_url, "eSCL/ScanJobs")

    r = requests.post(scan_jobs_url, data=xml_body.encode("utf-8"), headers={"Content-Type": "text/xml"}, timeout=10)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Create ScanJob failed: {r.status_code} {r.text}")

    job_url = r.headers.get("Location", "").strip()
    if not job_url:
        raise RuntimeError("Missing Location header in ScanJobs response")
    if not job_url.startswith("http"):
        job_url = urljoin(base_url, job_url)

    doc_url = job_url + ("NextDocument" if job_url.endswith("/") else "/NextDocument")

    for attempt in range(1, retries + 1):
        doc_resp = requests.get(doc_url, stream=True, timeout=20)
        if doc_resp.status_code == 503:
            time.sleep(delay)
            continue
        if not doc_resp.ok:
            if attempt < retries:
                time.sleep(delay)
                continue
            else:
                raise RuntimeError(f"Download failed: {doc_resp.status_code}")

        # success
        stream_to_file(doc_resp, outfile)
        return outfile

    raise RuntimeError("Document not ready within retries")


def fake_scan_to_file(fmt: str, outfile: str):
    """Fake scan by generating a simple image or PDF using Pillow."""
    from PIL import Image, ImageDraw
    fmt = fmt.lower()
    img = Image.new("RGB", (1024, 1440), color=(240, 240, 240))
    draw = ImageDraw.Draw(img)
    draw.text((40, 60), "Fake Scan", fill=(30, 30, 30))
    draw.text((40, 120), "This is a stub document for testing.", fill=(30, 30, 30))
    if fmt == "pdf":
        img.save(outfile, "PDF")
    elif fmt in ("jpg", "jpeg"):
        img.save(outfile, "JPEG")
    elif fmt == "png":
        img.save(outfile, "PNG")
    else:
        img.save(outfile)
    return outfile