using System;
using System.Drawing;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;

internal sealed class Tray : ApplicationContext {
    static readonly string[] Modes = { "resident", "hour", "instant", "off" };
    static readonly string State = Path.Combine(Path.GetDirectoryName(typeof(Tray).Assembly.Location), "var");
    static readonly string PidFile = Path.Combine(State,"selected.pid");
    readonly string[] labels;
    readonly NotifyIcon icon = new NotifyIcon();
    readonly ContextMenuStrip menu = new ContextMenuStrip();
    readonly Timer monitor = new Timer { Interval = 5000 };
    Process service;
    readonly Stopwatch uptime = new Stopwatch();
    int retries;
    DateTime lastSelection;
    bool recover;
    bool busy;

    [DllImport("user32.dll")] static extern bool DestroyIcon(IntPtr handle);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();

    static Icon WaveIcon(Color fill) {
        using (var bmp = new Bitmap(32,32))
        using (var g = Graphics.FromImage(bmp))
        using (var brush = new SolidBrush(fill)) {
            g.SmoothingMode = System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
            g.FillEllipse(brush,0,0,31,31);
            int[] h = { 6,14,22,12,8 };
            for(int i=0;i<5;i++) g.FillRectangle(Brushes.White,4+5*i,16-h[i]/2,3,h[i]);
            var handle = bmp.GetHicon();
            try { return (Icon)Icon.FromHandle(handle).Clone(); }
            finally { DestroyIcon(handle); }
        }
    }
    void ShowState(int selected, int error = 0) {
        for(int i=0;i<Modes.Length;i++) ((ToolStripMenuItem)menu.Items[i]).Checked = i==selected;
        var old = icon.Icon;
        icon.Icon = WaveIcon(error!=0 ? Color.Firebrick : selected==3 ? Color.DimGray : Color.Teal);
        if(old!=null) old.Dispose();
        icon.Text = "AshBill TTS · " + labels[error==0 ? selected : error];
        icon.Visible = true;
    }
    static int ReadMode() {
        var file=Path.Combine(State,"mode");
        int index=File.Exists(file)? Array.IndexOf(Modes,File.ReadAllText(file).Trim()) : 0;
        return index<0 ? 0 : index;
    }
    // A null mode probes first and keeps the current policy.
    static int SelectMode(string mode) {
        var start = new ProcessStartInfo {
            FileName=Path.Combine(Environment.SystemDirectory,@"WindowsPowerShell\v1.0\powershell.exe"),
            WorkingDirectory=Path.GetDirectoryName(typeof(Tray).Assembly.Location),
            Arguments="-NoProfile -NonInteractive -ExecutionPolicy Bypass -File .\\service.ps1 "+
                      (mode==null ? "recover" : "select -Mode "+mode),
            CreateNoWindow=true, UseShellExecute=false
        };
        using(var p=Process.Start(start)) {
            if(!p.WaitForExit(45000) || p.ExitCode!=0) throw new Exception("TTS controller failed: "+(mode??"recover"));
            return int.Parse(File.ReadAllText(PidFile));
        }
    }
    async void Apply(int selected,bool login=false) {
        if(busy) return;
        bool automatic=selected<0;
        if(!automatic) retries=0;
        busy=true;
        menu.Enabled=false;
        try {
            int pid=await Task.Run(()=>SelectMode(automatic ? null : Modes[selected]));
            var next=pid==0 ? null : Process.GetProcessById(pid);
            if(service!=null) service.Dispose();
            service=next;
            uptime.Restart();
            recover=false;
            ShowState(pid==0 ? 3 : ReadMode());
        } catch(Exception ex) {
            recover=login || automatic;
            ShowState(-1,recover?4:5);
            File.AppendAllText(Path.Combine(State,"tray.log"),DateTimeOffset.Now.ToString("o")+" "+ex.Message+Environment.NewLine);
        } finally {
            lastSelection=File.GetLastWriteTimeUtc(PidFile);
            busy=false;
            menu.Enabled=true;
        }
    }
    void MonitorService() {
        if(busy || !started) return;
        if(service!=null && service.HasExited) {
            service.Dispose();
            service=null;
            recover=true;
            return; // Allow a CLI restart to finish before probing the API.
        }
        if(service!=null && uptime.Elapsed.TotalSeconds>=60) retries=0;
        if(File.GetLastWriteTimeUtc(PidFile)!=lastSelection) {
            retries=0;
            Apply(-1); // A CLI start, stop or mode change completed.
        } else if(recover) {
            if(retries<3) {
                retries++;
                Apply(-1);
            } else {
                recover=false;
                ShowState(-1,4);
            }
        }
    }
    Tray() {
        Directory.CreateDirectory(State);
        string lang=Environment.GetEnvironmentVariable("ASHBILL_TTS_LANG");
        labels=lang=="en" ? new[]{"Always on","Warm 60m","On demand","Off","Start failed","Switch failed"} :
               lang=="ja" ? new[]{"常駐","保温","即時解放","停止","起動失敗","切替失敗"} :
                            new[]{"常驻","保温","即冷","停用","启动失败","切换失败"};
        for(int i=0;i<Modes.Length;i++) {
            int index=i;
            menu.Items.Add(labels[i],null,(s,e)=>Apply(index));
        }
        icon.ContextMenuStrip=menu;
        icon.MouseClick+=(s,e)=>{if(e.Button==MouseButtons.Left) menu.Show(Cursor.Position);};
        monitor.Tick+=(s,e)=>MonitorService();
        monitor.Start();
        int initial=ReadMode();
        ShowState(initial);
        Application.Idle+=delegate { if(!started) { started=true; Apply(initial,true); } };
    }
    bool started;
    protected override void Dispose(bool disposing) {
        if(disposing) {
            monitor.Dispose();
            if(service!=null) service.Dispose();
            icon.Visible=false;
            icon.Icon.Dispose();
            icon.Dispose();menu.Dispose();
        }
        base.Dispose(disposing);
    }
    [STAThread] static void Main() {
        bool first;
        using(var mutex=new System.Threading.Mutex(true,@"Local\AshBill.TTS.Tray",out first)) {
            if(!first) return;
            SetProcessDPIAware();
            Application.EnableVisualStyles();
            using(var tray=new Tray()) Application.Run(tray);
        }
    }
}
