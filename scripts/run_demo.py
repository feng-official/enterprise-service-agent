import os, sys, subprocess, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    env = dict(os.environ, MODEL_BACKEND='demo', MODEL_API='http://127.0.0.1:18000')
    model = None
    agent = None
    try:
        # Only start on free ports: never terminate another running service.
        import socket
        for port in (18000, 18080):
            with socket.socket() as check:
                if check.connect_ex(('127.0.0.1', port)) == 0:
                    raise SystemExit(f'Port {port} is already in use. Stop that service or use the manual commands in README.')
        model = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'main:app', '--app-dir', 'model_service', '--host', '127.0.0.1', '--port', '18000'], cwd=ROOT, env=env)
        for _ in range(100):
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                opener.open('http://127.0.0.1:18000/health', timeout=1).close()
                break
            except Exception:
                if model.poll() is not None:
                    raise SystemExit('Model demo service failed to start')
                time.sleep(.1)
        else:
            raise SystemExit('Model demo service startup timed out')
        agent = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'api:app', '--app-dir', 'agent', '--host', '127.0.0.1', '--port', '18080'], cwd=ROOT, env=env)
        print('Demo: http://127.0.0.1:18080/ ; Ctrl+C stops both child services.', flush=True)
        agent.wait()
    except KeyboardInterrupt:
        pass
    finally:
        for child in (agent, model):
            if child is not None and child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()

if __name__ == '__main__':
    main()
