#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
eSCL 扫描器 Python 实现（改进版 - 带重试机制和目录支持）
功能说明：
  1) 向 /eSCL/ScanJobs 发送 XML 扫描设置，创建扫描任务
  2) 从响应头中获取 Location（即作业 URL）
  3) 轮询等待扫描完成，从该作业 URL 拉取扫描图像
  4) 支持保存到指定文件夹（默认保存到脚本所在目录的 out 子目录）

用法示例：
  python escl_scan.py                           # 默认保存到 ./out/ 目录
  python escl_scan.py HP30138B532153.local 300 Color pdf scan.pdf
  python escl_scan.py 192.168.1.50 600 Grayscale jpg scan.jpg --dir ~/Documents/Scans
  python escl_scan.py --dir /tmp/scans          # 自定义输出目录
"""

import argparse
import os
import sys
import time
import requests
from urllib.parse import urljoin

# 默认参数
DEFAULT_HOST = "HP30138B532153.local"
DEFAULT_DPI = 300
DEFAULT_MODE = "Color"        # Color | Grayscale | Binary
DEFAULT_FMT = "pdf"           # jpg | pdf | png
DEFAULT_PORT = 80
# 默认输出目录（脚本所在目录的 out 子目录）
DEFAULT_OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")

# 重试参数
MAX_RETRIES = 30              # 最大重试次数
RETRY_DELAY = 1.0             # 重试间隔（秒）

# 文件格式对应的 MIME 类型
FMT_TO_MIME = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "pdf": "application/pdf",
}


def inches_to_pixels(inches: float, dpi: int) -> int:
    """将英寸转换为像素"""
    return int(round(inches * dpi))


def build_scan_settings_xml(mtype: str, mode: str, dpi: int, width_px: int, height_px: int) -> str:
    """构建 eSCL 扫描设置 XML"""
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


def ensure_directory(dirpath: str) -> str:
    """
    确保目录存在，如果不存在则创建
    
    Args:
        dirpath: 目录路径
        
    Returns:
        规范化后的绝对路径
    """
    if not dirpath:
        return os.getcwd()
    
    # 展开用户目录（~）和环境变量
    dirpath = os.path.expanduser(dirpath)
    dirpath = os.path.expandvars(dirpath)
    
    # 转换为绝对路径
    dirpath = os.path.abspath(dirpath)
    
    # 创建目录（如果不存在）
    try:
        os.makedirs(dirpath, exist_ok=True)
        return dirpath
    except OSError as e:
        print(f"错误: 无法创建目录 '{dirpath}': {e}")
        sys.exit(1)


def stream_to_file(resp: requests.Response, outfile: str) -> int:
    """将响应流写入文件"""
    resp.raise_for_status()
    total = 0
    with open(outfile, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
                total += len(chunk)
    return total


def download_with_retry(doc_url: str, outfile: str, max_retries: int = MAX_RETRIES, delay: float = RETRY_DELAY):
    """
    重试下载扫描文档
    
    Args:
        doc_url: 文档下载 URL
        outfile: 输出文件路径（完整路径）
        max_retries: 最大重试次数
        delay: 重试间隔（秒）
    """
    print(f"等待扫描仪准备文档...")
    
    for attempt in range(1, max_retries + 1):
        try:
            print(f"尝试下载 (第 {attempt}/{max_retries} 次)...", end=" ")
            doc_resp = requests.get(doc_url, stream=True, timeout=20)
            
            if doc_resp.status_code == 503:
                # 文档还未就绪，继续等待
                print("文档未就绪 (503)，继续等待...")
                time.sleep(delay)
                continue
            
            if doc_resp.status_code == 404:
                # 作业可能已过期或被取消
                print(f"\n作业不存在 (404)，可能已过期或被取消。")
                sys.exit(1)
            
            if not doc_resp.ok:
                print(f"失败 (状态码: {doc_resp.status_code})")
                if attempt < max_retries:
                    time.sleep(delay)
                    continue
                else:
                    print(f"\n达到最大重试次数，放弃下载。")
                    sys.exit(1)
            
            # 成功获取文档
            print("成功！正在保存...")
            bytes_written = stream_to_file(doc_resp, outfile)
            print(f"✓ 扫描完成！文件已保存: {outfile} ({bytes_written:,} 字节)")
            return
            
        except requests.Timeout:
            print(f"超时")
            if attempt < max_retries:
                print(f"  等待 {delay} 秒后重试...")
                time.sleep(delay)
                continue
            else:
                print(f"\n达到最大重试次数，放弃下载。")
                sys.exit(1)
                
        except requests.RequestException as e:
            print(f"网络错误: {e}")
            if attempt < max_retries:
                print(f"  等待 {delay} 秒后重试...")
                time.sleep(delay)
                continue
            else:
                raise
    
    print(f"\n达到最大重试次数 ({max_retries})，文档仍未就绪。")
    sys.exit(1)


def main():
    # 参数解析
    parser = argparse.ArgumentParser(description="eSCL（AirScan）扫描客户端")
    parser.add_argument("host", nargs="?", default=DEFAULT_HOST, help="扫描仪主机名或 IP")
    parser.add_argument("dpi", nargs="?", type=int, default=DEFAULT_DPI, help="扫描分辨率 DPI")
    parser.add_argument("mode", nargs="?", default=DEFAULT_MODE,
                        choices=["Color", "Grayscale", "Binary"], help="颜色模式")
    parser.add_argument("fmt", nargs="?", default=DEFAULT_FMT,
                        choices=["jpg", "jpeg", "png", "pdf"], help="输出格式")
    parser.add_argument("outfile", nargs="?", help="输出文件名，可省略")
    parser.add_argument("--dir", "--folder", dest="output_dir", 
                        help="输出目录路径（支持 ~ 和环境变量，默认: ./out/）")
    parser.add_argument("--retries", type=int, default=MAX_RETRIES, 
                        help=f"最大重试次数（默认: {MAX_RETRIES}）")
    parser.add_argument("--delay", type=float, default=RETRY_DELAY,
                        help=f"重试间隔秒数（默认: {RETRY_DELAY}）")

    args = parser.parse_args()

    host = args.host
    dpi = args.dpi
    mode = args.mode
    fmt = args.fmt.lower()
    mtype = FMT_TO_MIME.get(fmt)
    
    # 处理输出文件名和目录
    filename = args.outfile or f"scan.{fmt}"
    
    # 使用指定目录，或默认的 out 目录
    output_dir = ensure_directory(args.output_dir or DEFAULT_OUTPUT_DIR)
    outfile = os.path.join(output_dir, filename)

    if not mtype:
        print(f"错误: 不支持的文件格式 '{fmt}'")
        sys.exit(2)

    # 计算扫描区域（默认 Letter 纸张 8.5×11 英寸）
    width_px = inches_to_pixels(8.5, dpi)
    height_px = inches_to_pixels(11.0, dpi)

    # 构造 XML 内容
    xml_body = build_scan_settings_xml(mtype, mode, dpi, width_px, height_px)

    # 拼接请求 URL
    base_url = f"http://{host}:{DEFAULT_PORT}/"
    scan_jobs_url = urljoin(base_url, "eSCL/ScanJobs")

    try:
        # 1) 发送扫描作业请求
        print(f"正在创建扫描任务...")
        print(f"  扫描仪: {host}")
        print(f"  分辨率: {dpi} DPI")
        print(f"  颜色模式: {mode}")
        print(f"  输出格式: {fmt}")
        print(f"  保存目录: {output_dir}")
        print()
        
        r = requests.post(scan_jobs_url, data=xml_body.encode("utf-8"),
                          headers={"Content-Type": "text/xml"}, timeout=10)
        
        if r.status_code not in (200, 201):
            print(f"错误: 创建扫描任务失败")
            print(f"HTTP 状态码: {r.status_code}")
            print(f"响应内容:\n{r.text}")
            sys.exit(1)

        # 2) 提取 Location 头作为作业 URL
        job_url = r.headers.get("Location", "").strip()
        if not job_url:
            print("错误: 未返回 Location 头，无法确定作业 URL")
            sys.exit(1)

        # 确保 URL 完整
        if not job_url.startswith("http"):
            job_url = urljoin(base_url, job_url)

        # 拼接文档下载 URL
        if job_url.endswith("/"):
            doc_url = job_url + "NextDocument"
        else:
            doc_url = job_url + "/NextDocument"

        print(f"✓ 扫描任务已创建")
        print(f"  作业 URL: {job_url}")
        print()

        # 3) 重试下载扫描结果
        download_with_retry(doc_url, outfile, max_retries=args.retries, delay=args.delay)

    except requests.RequestException as e:
        print(f"\n网络错误: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\n操作已取消。")
        sys.exit(130)
    except Exception as e:
        print(f"\n未预期的错误: {e}")
        sys.exit(1)


if __name__ == "__main__":
       main()