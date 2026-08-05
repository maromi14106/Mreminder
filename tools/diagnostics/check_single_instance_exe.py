import os
import subprocess
import time
import tempfile
import shutil
from pathlib import Path


def run_detached(cmd, env):
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    return subprocess.Popen(
        cmd,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        creationflags=flags,
    )


def main() -> int:
    exe_path = Path("dist/Mreminder/Mreminder.exe").resolve()
    if not exe_path.exists():
        print(f"[ERROR] Executable not found at {exe_path}")
        return 1

    print("[INFO] Starting check_single_instance_exe")

    # Use a temporary directory for LOCALAPPDATA
    temp_localappdata = tempfile.mkdtemp(prefix="mreminder_test_")
    env = os.environ.copy()
    env["LOCALAPPDATA"] = temp_localappdata

    p1 = None
    p2 = None
    p3 = None
    p4 = None
    p5 = None

    exit_code = 0

    try:
        print("[INFO] 1. Start primary instance")
        p1 = run_detached([str(exe_path)], env=env)
        time.sleep(15)

        if p1.poll() is not None:
            raise RuntimeError(
                f"Primary instance (p1) exited early with code {p1.poll()}"
            )
        print("[SUCCESS] Primary instance is running")

        print("[INFO] 2. Start second instance (normal)")
        t0 = time.time()
        p2 = run_detached([str(exe_path)], env=env)
        try:
            p2.wait(timeout=30)
            elapsed = time.time() - t0
            print(
                f"[SUCCESS] Second instance (p2) exited with code: {p2.returncode} in {elapsed:.2f}s"
            )
            if p2.returncode != 0:
                raise RuntimeError(
                    f"Second instance (p2) returned non-zero code {p2.returncode}"
                )
        except subprocess.TimeoutExpired:
            elapsed = time.time() - t0
            raise RuntimeError(
                f"Second instance (p2) timed out after {elapsed:.2f}s waiting for exit."
            )

        print("[INFO] 3. Start second instance (silent)")
        t0 = time.time()
        p3 = run_detached([str(exe_path), "--silent"], env=env)
        try:
            p3.wait(timeout=30)
            elapsed = time.time() - t0
            print(
                f"[SUCCESS] Second instance (silent, p3) exited with code: {p3.returncode} in {elapsed:.2f}s"
            )
            if p3.returncode != 0:
                raise RuntimeError(
                    f"Second instance (silent, p3) returned non-zero code {p3.returncode}"
                )
        except subprocess.TimeoutExpired:
            elapsed = time.time() - t0
            raise RuntimeError(
                f"Second instance (silent, p3) timed out after {elapsed:.2f}s waiting for exit."
            )

        # Ensure primary is still running
        if p1.poll() is not None:
            raise RuntimeError(
                f"Primary instance (p1) terminated unexpectedly with code {p1.poll()}"
            )

        print("[INFO] 4. Terminate primary instance")
        p1.terminate()
        try:
            p1.wait(timeout=10)
        except subprocess.TimeoutExpired:
            print(
                "[WARNING] Primary instance (p1) did not terminate in 10s. Using taskkill..."
            )
            subprocess.run(
                ["taskkill", "/PID", str(p1.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            p1.wait(timeout=5)
        print("[SUCCESS] Primary instance terminated")

        time.sleep(2)

        print("[INFO] 5. Start new primary instance (silent)")
        p4 = run_detached([str(exe_path), "--silent"], env=env)
        time.sleep(15)
        if p4.poll() is not None:
            raise RuntimeError(
                f"New primary instance (p4) exited early with code {p4.poll()}"
            )
        print("[SUCCESS] New primary instance is running")

        print("[INFO] 6. Start second instance (normal)")
        t0 = time.time()
        p5 = run_detached([str(exe_path)], env=env)
        try:
            p5.wait(timeout=30)
            elapsed = time.time() - t0
            print(
                f"[SUCCESS] New second instance (p5) exited with code: {p5.returncode} in {elapsed:.2f}s"
            )
            if p5.returncode != 0:
                raise RuntimeError(
                    f"New second instance (p5) returned non-zero code {p5.returncode}"
                )
        except subprocess.TimeoutExpired:
            elapsed = time.time() - t0
            raise RuntimeError(
                f"New second instance (p5) timed out after {elapsed:.2f}s waiting for exit."
            )

        # Ensure primary (silent) is still running
        if p4.poll() is not None:
            raise RuntimeError(
                f"New primary silent instance (p4) terminated unexpectedly with code {p4.poll()}"
            )

        print("[SUCCESS] All checks passed.")

    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        exit_code = 1

    finally:
        print("[INFO] Cleaning up processes and temp files...")
        for name, p in [("p1", p1), ("p2", p2), ("p3", p3), ("p4", p4), ("p5", p5)]:
            if p is not None and p.poll() is None:
                print(f"[INFO] Terminating process {name} (PID: {p.pid})...")
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    print(
                        f"[WARNING] Process {name} (PID: {p.pid}) did not terminate. Using taskkill..."
                    )
                    subprocess.run(
                        ["taskkill", "/PID", str(p.pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                    try:
                        p.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        print(
                            f"[ERROR] Process {name} (PID: {p.pid}) is still running after taskkill!"
                        )

        # Verify all processes are stopped
        for name, p in [("p1", p1), ("p2", p2), ("p3", p3), ("p4", p4), ("p5", p5)]:
            if p is not None and p.poll() is None:
                print(
                    f"[ERROR] Process {name} (PID: {p.pid}) is still alive after cleanup."
                )
                exit_code = 1

        # Print log files in temp_localappdata before cleanup
        base_app_dir = Path(temp_localappdata) / "Mreminder"
        if base_app_dir.exists():
            for log_file in base_app_dir.rglob("*.log"):
                print(f"=== Log file: {log_file} ===")
                try:
                    print(log_file.read_text(encoding="utf-8"))
                except Exception as log_e:
                    print(f"Failed to read log: {log_e}")
                print("===================================")

        # Delete temp directory
        try:
            shutil.rmtree(temp_localappdata, ignore_errors=False)
            print("[INFO] Temporary LOCALAPPDATA directory removed successfully.")
        except Exception as e:
            print(f"[ERROR] Failed to delete temporary LOCALAPPDATA directory: {e}")
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
