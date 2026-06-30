import { contextBridge, ipcRenderer } from "electron";

type HostRuntimeInfo = {
  surface: "native";
  app_version: string;
  engine_status: "starting" | "ready" | "restarting" | "stopped" | "crashed";
  data_dir: string;
  logs_dir: string;
  config_path: string;
  workspace_path: string;
  python: string;
  engine_transport?: "unix_socket";
};

type HostSocketEvent =
  | { id: string; type: "open" }
  | { data: string; id: string; type: "message" }
  | { id: string; message: string; type: "error" }
  | { code?: number; id: string; reason?: string; type: "close" };

contextBridge.exposeInMainWorld("aionHost", {
  getRuntimeInfo: (): Promise<HostRuntimeInfo> =>
    ipcRenderer.invoke("aion:get-runtime-info"),
  restartEngine: (): Promise<void> => ipcRenderer.invoke("aion:restart-engine"),
  pickFolder: (): Promise<string | null> => ipcRenderer.invoke("aion:pick-folder"),
  openLogs: (): Promise<void> => ipcRenderer.invoke("aion:open-logs"),
  exportDiagnostics: (): Promise<string> =>
    ipcRenderer.invoke("aion:export-diagnostics"),
  checkForUpdates: (): Promise<{ supported: boolean; message?: string }> =>
    ipcRenderer.invoke("aion:check-for-updates"),
  openSocket: (url: string): Promise<string> =>
    ipcRenderer.invoke("aion:ws-connect", url),
  sendSocket: (id: string, data: string): Promise<void> =>
    ipcRenderer.invoke("aion:ws-send", id, data),
  closeSocket: (id: string): Promise<void> =>
    ipcRenderer.invoke("aion:ws-close", id),
  onSocketEvent: (
    listener: (event: HostSocketEvent) => void,
  ): (() => void) => {
    const handler = (_event: Electron.IpcRendererEvent, payload: HostSocketEvent) => {
      listener(payload);
    };
    ipcRenderer.on("aion:ws-event", handler);
    return () => ipcRenderer.removeListener("aion:ws-event", handler);
  },
  onRuntimeStatus: (
    listener: (status: HostRuntimeInfo["engine_status"]) => void,
  ): (() => void) => {
    const handler = (_event: Electron.IpcRendererEvent, status: HostRuntimeInfo["engine_status"]) => {
      listener(status);
    };
    ipcRenderer.on("aion:runtime-status", handler);
    return () => ipcRenderer.removeListener("aion:runtime-status", handler);
  },
});
