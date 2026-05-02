import React, { useEffect, useRef, useState } from "react";

export default function NmapTerminal() {
  const [command, setCommand] = useState("nmap -sV 192.168.1.1");
  const [lines, setLines] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const termRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (termRef.current) {
      termRef.current.scrollTop = termRef.current.scrollHeight;
    }
  }, [lines]);

  const runScan = () => {
    if (running) return;
    setLines((prev) => [...prev, `$ ${command}`]);
    const host = window.location.hostname || "localhost";
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = `${proto}//${host}:9000/ws/nmap`;
    console.log("Connecting to:", wsUrl);
    
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;
    setRunning(true);

    ws.onopen = () => {
      console.log("WebSocket connected, sending command:", command);
      ws.send(command);
    };

    ws.onmessage = (event) => {
      console.log("Received:", event.data);
      setLines((prev) => [...prev, event.data]);
    };

    ws.onclose = () => {
      console.log("WebSocket closed");
      setRunning(false);
    };

    ws.onerror = (err) => {
      console.error("Nmap WS error", err);
      setLines((prev) => [...prev, "[ERROR] Connection failed. Make sure the backend is running on port 9000"]);
      setRunning(false);
    };
  };

  const stopScan = () => {
    wsRef.current?.close();
    setRunning(false);
  };

  return (
    <div className="h-screen bg-black text-green-400 flex flex-col font-mono">
      <div className="px-4 py-2 bg-zinc-950 text-cyan-400 flex items-center gap-3 border-b border-zinc-700">
        <span className="font-bold">root@packetpulse</span>
        <span className="text-zinc-500">~/nmap</span>
        <span className="ml-auto text-xs text-zinc-500">
          {running ? "SCANNING..." : "IDLE"}
        </span>
      </div>

      <div
        ref={termRef}
        className="flex-1 overflow-auto px-4 py-2 text-sm bg-black"
      >
        {lines.map((line, idx) => (
          <div key={idx} className="whitespace-pre-wrap">
            {line}
          </div>
        ))}
      </div>

      <div className="px-4 py-2 bg-zinc-950 border-t border-zinc-700 flex items-center gap-2">
        <span className="text-green-400">$</span>
        <input
          value={command}
          onChange={(e) => setCommand(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") runScan();
          }}
          className="flex-1 bg-black text-green-400 outline-none border-none text-sm"
          spellCheck={false}
        />
        <button
          onClick={runScan}
          disabled={running}
          className="px-3 py-1 bg-emerald-600 hover:bg-emerald-500 text-xs rounded disabled:bg-zinc-700"
        >
          Run
        </button>
        <button
          onClick={stopScan}
          disabled={!running}
          className="px-3 py-1 bg-red-600 hover:bg-red-500 text-xs rounded disabled:bg-zinc-700"
        >
          Stop
        </button>
      </div>
    </div>
  );
}
