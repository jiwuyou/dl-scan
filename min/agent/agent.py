import argparse
import os
import time
import traceback
from typing import Optional

import requests


def log(msg: str):
    print(time.strftime("[%H:%M:%S]"), msg, flush=True)


def start_job(base_url: str, job_id: str, agent_id: str):
    r = requests.post(f"{base_url}/api/scan-jobs/{job_id}/start", json={"agent_id": agent_id}, timeout=10)
    r.raise_for_status()
    return r.json()


def upload_artifact(base_url: str, job_id: str, agent_id: str, fmt: str, path: str):
    with open(path, "rb") as f:
        files = {"file": (os.path.basename(path), f)}
        data = {"agent_id": agent_id, "fmt": fmt}
        r = requests.put(f"{base_url}/api/scan-jobs/{job_id}/artifact", files=files, data=data, timeout=30)
        r.raise_for_status()
        return r.json()


def fail_job(base_url: str, job_id: str, agent_id: str, message: str):
    r = requests.post(f"{base_url}/api/scan-jobs/{job_id}/fail", json={"agent_id": agent_id, "error_message": message}, timeout=10)
    r.raise_for_status()
    return r.json()


def pull_next_job(base_url: str, agent_id: str, wait_seconds: int):
    r = requests.post(f"{base_url}/api/agents/pull", json={"agent_id": agent_id, "wait_seconds": wait_seconds}, timeout=wait_seconds + 5)
    r.raise_for_status()
    data = r.json()
    return data.get("job")


def ensure_out_dir() -> str:
    out_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "artifacts"))
    os.makedirs(out_dir, exist_ok=True)
    return out_dir


def run_agent(base_url: str, agent_id: str, poll_wait: int, fake_scan: bool):
    try:
        from .escl_client import scan_to_file, fake_scan_to_file
    except ImportError:
        from min.agent.escl_client import scan_to_file, fake_scan_to_file

    log(f"Agent {agent_id} 启动，长轮询等待任务...")
    while True:
        try:
            job = pull_next_job(base_url, agent_id, wait_seconds=poll_wait)
            if not job:
                # No job, loop again
                continue

            job_id = job["id"]
            fmt = (job.get("fmt") or "pdf").lower()
            dpi = int(job.get("dpi") or 300)
            mode = job.get("mode") or "Color"
            host = job.get("scanner_host") or "HP30138B532153.local"

            out_dir = ensure_out_dir()
            tmp_outfile = os.path.join(out_dir, f"tmp-{job_id}.{fmt}")

            log(f"领取任务 {job_id}，开始执行...")
            start_job(base_url, job_id, agent_id)

            # Perform scan
            try:
                if fake_scan or os.environ.get("FAKE_SCAN") == "1":
                    fake_scan_to_file(fmt, tmp_outfile)
                else:
                    scan_to_file(host, dpi, mode, fmt, tmp_outfile, retries=30, delay=1.0)
                # Upload
                upload_artifact(base_url, job_id, agent_id, fmt, tmp_outfile)
                log(f"任务 {job_id} 执行成功，文件已上传。")
            except Exception as e:
                log(f"任务 {job_id} 执行失败: {e}")
                fail_job(base_url, job_id, agent_id, message=str(e))
            finally:
                # Clean up temp file if exists
                try:
                    if os.path.exists(tmp_outfile):
                        os.remove(tmp_outfile)
                except Exception:
                    pass

        except requests.RequestException as e:
            log(f"网络错误: {e}")
            time.sleep(2)
        except KeyboardInterrupt:
            log("Agent 已停止。")
            break
        except Exception:
            log("未预期错误:\n" + traceback.format_exc())
            time.sleep(2)


def main():
    parser = argparse.ArgumentParser(description="dl-scan Agent")
    parser.add_argument("--agent-id", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:5100")
    parser.add_argument("--poll-wait", type=int, default=20)
    parser.add_argument("--fake", action="store_true", help="使用假扫描生成文件")
    args = parser.parse_args()

    run_agent(args.base_url, args.agent_id, args.poll_wait, fake_scan=args.fake)


if __name__ == "__main__":
    main()