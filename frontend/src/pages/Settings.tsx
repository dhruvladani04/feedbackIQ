import { useEffect, useRef, useState } from "react";
import { Upload, Slack, HardDrive, CheckCircle2, RotateCw, FileText } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import type { ConnectionState, SourceConnection } from "@/lib/types";

const STATE_BADGE: Record<ConnectionState, { variant: "success" | "warning" | "destructive" | "secondary"; label: string }> = {
  connected: { variant: "success", label: "Connected" },
  reconnect: { variant: "warning", label: "Reconnect needed" },
  error: { variant: "destructive", label: "Error" },
  disconnected: { variant: "secondary", label: "Not connected" },
};

export function Settings() {
  const [connections, setConnections] = useState<SourceConnection[]>([]);
  const [uploadMsg, setUploadMsg] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.getConnections().then(setConnections);
  }, []);

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    // FR-01: 10MB max + format guidance.
    if (file.size > 10 * 1024 * 1024) {
      setUploadMsg("File exceeds the 10MB limit.");
      return;
    }
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setUploadMsg("Please upload a .csv file with columns: date, source, text, rating (optional).");
      return;
    }
    setUploading(true);
    setUploadMsg(null);
    try {
      const res = await api.uploadCsv(file);
      if (res.accepted === 0) {
        setUploadMsg(
          `No valid rows found in ${res.fileName}. The CSV needs columns: date, source, text (rating optional).`
        );
      } else {
        setUploadMsg(`Added ${res.accepted} rows from ${res.fileName}. Reload the dashboard to see them.`);
      }
    } catch (err) {
      setUploadMsg(err instanceof Error ? err.message : "Upload failed. Check the file and try again.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-muted-foreground">Manage feedback sources and connections.</p>
      </header>

      {/* CSV upload (FR-01) */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-4 w-4" /> CSV Upload
          </CardTitle>
          <CardDescription>
            Columns: <code className="rounded bg-muted px-1">date, source, text, rating</code> (rating
            optional) · max 10MB.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <input
            ref={fileRef}
            type="file"
            accept=".csv"
            className="hidden"
            onChange={onFile}
          />
          <Button onClick={() => fileRef.current?.click()} disabled={uploading}>
            <Upload className="h-4 w-4" />
            {uploading ? "Uploading…" : "Choose CSV file"}
          </Button>
          {uploadMsg && <p className="mt-3 text-sm text-muted-foreground">{uploadMsg}</p>}
        </CardContent>
      </Card>

      {/* Connectors (FR-02/03) */}
      <Card>
        <CardHeader>
          <CardTitle>Connectors</CardTitle>
          <CardDescription>
            Slack and Google Drive are ingested hourly via MCP connectors.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          {connections.map((c) => {
            const badge = STATE_BADGE[c.state];
            const Icon = c.kind === "slack" ? Slack : c.kind === "drive" ? HardDrive : FileText;
            return (
              <div
                key={c.kind}
                className="flex items-center justify-between rounded-lg border p-3"
              >
                <div className="flex items-center gap-3">
                  <Icon className="h-5 w-5 text-muted-foreground" />
                  <div>
                    <p className="text-sm font-medium">{c.label}</p>
                    <p className="text-xs text-muted-foreground">{c.detail}</p>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={badge.variant}>{badge.label}</Badge>
                  {c.state === "reconnect" || c.state === "error" ? (
                    // POC: reconnect is a no-op — real flow re-runs MCP OAuth (Phase 2).
                    <Button variant="outline" size="sm">
                      <RotateCw className="h-3.5 w-3.5" /> Reconnect
                    </Button>
                  ) : c.state === "connected" ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  ) : (
                    <Button variant="outline" size="sm">
                      Connect
                    </Button>
                  )}
                </div>
              </div>
            );
          })}
        </CardContent>
      </Card>
    </div>
  );
}
