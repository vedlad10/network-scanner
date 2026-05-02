from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import asyncio
import shlex
import subprocess
import platform
import shutil

app = FastAPI(title="PacketPulse Nmap Terminal")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SAFE_NMAP_FLAGS = {
    "-sS", "-sV", "-sC", "-O", "-Pn",
    "-p", "-T0", "-T1", "-T2", "-T3", "-T4",
    "-A", "--top-ports", "--reason", "--open"
}

def find_nmap():
    """Try to find nmap executable in common locations"""
    nmap_path = shutil.which('nmap')
    if nmap_path:
        return nmap_path
    
    common_paths = [
        r'C:\Program Files\Nmap\nmap.exe',
        r'C:\Program Files (x86)\Nmap\nmap.exe',
    ]
    
    for path in common_paths:
        try:
            from pathlib import Path
            if Path(path).exists():
                return path
        except:
            pass
    
    return None

def build_safe_command(raw: str) -> list[str]:
    """
    Parse user input like 'nmap -sV 192.168.1.1 -p 1-1000'
    and return a safe argv list
    """
    parts = shlex.split(raw)
    if not parts or parts[0] != "nmap":
        raise ValueError("Command must start with 'nmap'")

    nmap_path = find_nmap() or "nmap"
    cmd = [nmap_path]

    i = 1
    while i < len(parts):
        token = parts[i]
        if token.startswith("-"):
            if token not in SAFE_NMAP_FLAGS:
                raise ValueError(f"Flag '{token}' not allowed")
            cmd.append(token)
        else:
            cmd.append(token)
        i += 1

    return cmd

@app.websocket("/ws/nmap")
async def nmap_terminal(ws: WebSocket):
    await ws.accept()
    print("WebSocket accepted")
    try:
        # first message from client should be the raw nmap command string
        print("Waiting for command...")
        init = await ws.receive_text()
        print(f"Received command: {init}")
        
        try:
            cmd = build_safe_command(init)
            print(f"Built command: {cmd}")
        except ValueError as e:
            print(f"ValueError: {e}")
            await ws.send_text(f"[ERROR] {e}")
            await ws.close()
            return

        await ws.send_text(f"[INFO] Running: {' '.join(cmd)}\n")

        try:
            # run nmap as subprocess, stream stdout line by line
            print(f"Starting subprocess: {cmd}")
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )

            assert proc.stdout is not None
            print("Process started, reading output...")
            async for raw_line in proc.stdout:
                line = raw_line.decode(errors="ignore").rstrip("\n")
                print(f"Output line: {line}")
                await ws.send_text(line)

            rc = await proc.wait()
            print(f"Process finished with code: {rc}")
            await ws.send_text(f"\n[INFO] Nmap finished with exit code {rc}")
            await ws.close()
            
        except FileNotFoundError as e:
            print(f"FileNotFoundError: {e}")
            await ws.send_text("[ERROR] nmap not found. Install nmap to use this tool.\n")
            await ws.send_text("[INFO] Windows: Download from https://nmap.org/download.html\n")
            await ws.send_text("[INFO] Or install via: choco install nmap\n")
            await ws.close()

    except WebSocketDisconnect:
        print("WebSocket disconnected")
        # if user closes terminal, kill nmap
        try:
            if 'proc' in locals():
                proc.terminate()
        except Exception:
            pass
    except Exception as e:
        print(f"Exception: {e}")
        await ws.send_text(f"[ERROR] Unexpected backend error: {e}")
        await ws.close()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9000)