import os
import platform
import sys
from pathlib import Path

from .config_manager import ConfigManager
from .dependency import DependencyValidator
from .detection import inspect_tool
from .installer import ToolInstaller
from .models import (
    ConfigValidationStatus,
    DependencyStatus,
    ToolDefinition,
    ToolStatus,
    ToolUpdateStatus,
)
from .registry import ToolRegistry
from .updater import ToolUpdater


def is_gui_available() -> tuple[bool, str]:
    """Check if graphical display and Tkinter are available in the environment."""
    if sys.platform != "win32" and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        if sys.platform == "darwin":
            # macOS WindowServer might still be available in local terminals
            pass
        else:
            return False, "No graphical display detected (DISPLAY environment variable is not set)."

    try:
        import tkinter as tk
        from tkinter import ttk  # noqa: F401
        return True, ""
    except (ImportError, ModuleNotFoundError) as exc:
        return False, f"Tkinter is not installed in the active Python environment: {exc}"


class ESimToolManagerGUI:
    """Modern Desktop GUI for eSim Automated Tool Manager."""

    def __init__(self, root, tools: dict[str, ToolDefinition], config_mgr: ConfigManager):
        import tkinter as tk
        from tkinter import messagebox, ttk

        self.tk = tk
        self.ttk = ttk
        self.messagebox = messagebox

        self.root = root
        self.tools = tools
        self.config_mgr = config_mgr
        self.updater = ToolUpdater(tools)
        self.installer = ToolInstaller(tools)

        self._cached_results = {}
        self._cached_updates = {}

        self._setup_window()
        self._setup_styles()
        self._build_header()
        self._build_metric_cards()
        self._build_notebook()
        self._build_statusbar()

        # Initial scan
        self.root.after(100, self.on_scan_tools)

    def _setup_window(self):
        self.root.title("eSim Toolchain Manager — Desktop Dashboard")
        self.root.geometry("1020x700")
        self.root.minsize(860, 560)
        self.root.configure(bg="#0f172a")

        # Force window to foreground on macOS and Windows
        self.root.lift()
        self.root.attributes("-topmost", True)
        self.root.after_idle(self.root.attributes, "-topmost", False)
        self.root.focus_force()

        if platform.system() == "Darwin":
            try:
                import subprocess
                subprocess.run(
                    ["osascript", "-e", f'tell application "System Events" to set frontmost of first process whose unix id is {os.getpid()} to true'],
                    check=False,
                    capture_output=True,
                    timeout=2,
                )
            except Exception:
                pass

    def _setup_styles(self):
        style = self.ttk.Style(master=self.root)
        try:
            style.theme_use("clam")
        except self.tk.TclError:
            pass

        # Typography & Colors
        style.configure(".", font=("Helvetica", 10), background="#f8fafc", foreground="#0f172a")
        style.configure("Header.TFrame", background="#0f172a")
        style.configure("HeaderTitle.TLabel", font=("Helvetica", 16, "bold"), background="#0f172a", foreground="#f8fafc")
        style.configure("HeaderSubtitle.TLabel", font=("Helvetica", 10), background="#0f172a", foreground="#94a3b8")
        style.configure("Badge.TLabel", font=("Helvetica", 9, "bold"), background="#1e293b", foreground="#38bdf8", padding=(8, 4))

        # Cards
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("CardVal.TLabel", font=("Helvetica", 16, "bold"), background="#ffffff", foreground="#0f172a")
        style.configure("CardTitle.TLabel", font=("Helvetica", 8, "bold"), background="#ffffff", foreground="#64748b")

        # Treeviews
        style.configure("Treeview.Heading", font=("Helvetica", 10, "bold"), background="#e2e8f0", foreground="#0f172a")
        style.configure("Treeview", rowheight=26, font=("Helvetica", 10), background="#ffffff", fieldbackground="#ffffff")

        # Action Buttons
        style.configure("Primary.TButton", font=("Helvetica", 10, "bold"), padding=6)
        style.configure("Success.TButton", font=("Helvetica", 10, "bold"), padding=6)

    def _build_header(self):
        hdr = self.ttk.Frame(self.root, style="Header.TFrame", padding=(20, 16, 20, 12))
        hdr.pack(fill="x")

        left = self.ttk.Frame(hdr, style="Header.TFrame")
        left.pack(side="left")
        self.ttk.Label(left, text="eSim EDA Toolchain Manager", style="HeaderTitle.TLabel").pack(anchor="w")
        self.ttk.Label(left, text="Cross-Platform Detection, Mixed-Signal Dependency Validation & Package Automation", style="HeaderSubtitle.TLabel").pack(anchor="w", pady=(2, 0))

        right = self.ttk.Frame(hdr, style="Header.TFrame")
        right.pack(side="right")
        plat_info = f"OS: {platform.system()} ({platform.machine()}) • v1.0.0"
        self.ttk.Label(right, text=plat_info, style="Badge.TLabel").pack()

    def _build_metric_cards(self):
        container = self.tk.Frame(self.root, bg="#0f172a", padx=20, pady=8)
        container.pack(fill="x")

        self.card_vars = {
            "total": self.tk.StringVar(master=self.root, value="7"),
            "found": self.tk.StringVar(master=self.root, value="..."),
            "missing": self.tk.StringVar(master=self.root, value="..."),
            "updates": self.tk.StringVar(master=self.root, value="0"),
        }

        cards = [
            ("TOTAL TOOLS", self.card_vars["total"], "#3b82f6"),
            ("INSTALLED", self.card_vars["found"], "#10b981"),
            ("MISSING", self.card_vars["missing"], "#ef4444"),
            ("UPDATES READY", self.card_vars["updates"], "#f59e0b"),
        ]

        for i, (title, var, accent) in enumerate(cards):
            card_f = self.tk.Frame(container, bg="#ffffff", padx=14, pady=8, highlightbackground=accent, highlightthickness=1)
            card_f.pack(side="left", fill="both", expand=True, padx=(0 if i == 0 else 8, 0))
            self.tk.Label(card_f, text=title, font=("Helvetica", 8, "bold"), fg="#64748b", bg="#ffffff").pack(anchor="w")
            self.tk.Label(card_f, textvariable=var, font=("Helvetica", 16, "bold"), fg=accent, bg="#ffffff").pack(anchor="w", pady=(2, 0))

    def _build_notebook(self):
        nb_frame = self.tk.Frame(self.root, bg="#f1f5f9", padx=20, pady=12)
        nb_frame.pack(fill="both", expand=True)

        self.notebook = self.ttk.Notebook(nb_frame)
        self.notebook.pack(fill="both", expand=True)

        self._build_tools_tab()
        self._build_deps_tab()
        self._build_config_tab()

    def _build_tools_tab(self):
        tab = self.tk.Frame(self.notebook, bg="#f8fafc", padx=14, pady=14)
        self.notebook.add(tab, text="  🛠️ Tool Inspection & Packages  ")

        # Toolbar
        tb = self.tk.Frame(tab, bg="#f8fafc")
        tb.pack(fill="x", pady=(0, 10))

        self.ttk.Button(tb, text="🔄 Scan System Tools", command=self.on_scan_tools, style="Primary.TButton").pack(side="left", padx=(0, 6))
        self.ttk.Button(tb, text="⚡ Audit Dependencies", command=self.on_check_deps).pack(side="left", padx=4)
        self.ttk.Button(tb, text="🔍 Check Upstream Updates", command=self.on_check_updates).pack(side="left", padx=4)
        self.ttk.Button(tb, text="📦 Simulate Installation", command=self.on_simulate_install).pack(side="right", padx=(4, 0))
        self.ttk.Button(tb, text="⬆️ Simulate Upgrade", command=self.on_simulate_upgrade).pack(side="right", padx=4)

        # Treeview
        columns = ("key", "name", "category", "status", "version", "candidate", "path")
        self.tool_tree = self.ttk.Treeview(tab, columns=columns, show="headings", selectmode="browse")
        self.tool_tree.heading("key", text="Tool Key")
        self.tool_tree.heading("name", text="Tool Name")
        self.tool_tree.heading("category", text="Category")
        self.tool_tree.heading("status", text="Detection Status")
        self.tool_tree.heading("version", text="Installed Version")
        self.tool_tree.heading("candidate", text="Candidate Upstream")
        self.tool_tree.heading("path", text="Path / Strategy Note")

        self.tool_tree.column("key", width=80, anchor="w")
        self.tool_tree.column("name", width=120, anchor="w")
        self.tool_tree.column("category", width=90, anchor="center")
        self.tool_tree.column("status", width=130, anchor="center")
        self.tool_tree.column("version", width=120, anchor="center")
        self.tool_tree.column("candidate", width=120, anchor="center")
        self.tool_tree.column("path", width=340, anchor="w")

        # Color tags
        self.tool_tree.tag_configure("installed", foreground="#15803d")
        self.tool_tree.tag_configure("missing", foreground="#b91c1c")
        self.tool_tree.tag_configure("update", foreground="#b45309")
        self.tool_tree.tag_configure("unsupported", foreground="#475569")

        scrollbar = self.ttk.Scrollbar(tab, orient="vertical", command=self.tool_tree.yview)
        self.tool_tree.configure(yscrollcommand=scrollbar.set)
        self.tool_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _build_deps_tab(self):
        tab = self.tk.Frame(self.notebook, bg="#f8fafc", padx=14, pady=14)
        self.notebook.add(tab, text="  🔗 Mixed-Signal Workflows  ")

        desc_frame = self.tk.Frame(tab, bg="#e2e8f0", padx=12, pady=10)
        desc_frame.pack(fill="x", pady=(0, 10))
        desc_text = (
            "eSim relies on interdependent toolchains for mixed-signal digital-analog co-simulation:\n"
            "• VHDL Mixed-Signal Flow (NGHDL): Requires GHDL (>=1.0.0) compiler and Ngspice (>=26.0) simulator.\n"
            "• Verilog Mixed-Signal Flow (NgVeri): Requires Verilator (>=4.0) compiler and Ngspice (>=26.0) simulator."
        )
        self.tk.Label(desc_frame, text=desc_text, font=("Helvetica", 9), justify="left", bg="#e2e8f0", fg="#1e293b").pack(anchor="w")

        columns = ("workflow", "component", "required", "detected", "status", "detail")
        self.deps_tree = self.ttk.Treeview(tab, columns=columns, show="headings", selectmode="browse")
        self.deps_tree.heading("workflow", text="Workflow / Tool")
        self.deps_tree.heading("component", text="Prerequisite")
        self.deps_tree.heading("required", text="Min Required")
        self.deps_tree.heading("detected", text="Detected")
        self.deps_tree.heading("status", text="Dependency Status")
        self.deps_tree.heading("detail", text="Validation Detail")

        self.deps_tree.column("workflow", width=130, anchor="w")
        self.deps_tree.column("component", width=120, anchor="w")
        self.deps_tree.column("required", width=100, anchor="center")
        self.deps_tree.column("detected", width=100, anchor="center")
        self.deps_tree.column("status", width=130, anchor="center")
        self.deps_tree.column("detail", width=340, anchor="w")

        self.deps_tree.tag_configure("satisfied", foreground="#15803d")
        self.deps_tree.tag_configure("missing", foreground="#b91c1c")
        self.deps_tree.tag_configure("mismatch", foreground="#b45309")
        self.deps_tree.tag_configure("circular", foreground="#7e22ce")

        self.deps_tree.pack(fill="both", expand=True)

    def _build_config_tab(self):
        tab = self.tk.Frame(self.notebook, bg="#f8fafc", padx=14, pady=14)
        self.notebook.add(tab, text="  ⚙️ Configuration & Paths  ")

        # Top info
        cfg_info = f"Configuration File: {self.config_mgr.config_path}"
        self.tk.Label(tab, text=cfg_info, font=("Helvetica", 9, "bold"), fg="#64748b", bg="#f8fafc").pack(anchor="w", pady=(0, 10))

        # Override form
        form_frame = self.tk.LabelFrame(tab, text=" Override Tool Executable Path ", font=("Helvetica", 10, "bold"), bg="#f8fafc", padx=14, pady=10)
        form_frame.pack(fill="x", pady=(0, 14))

        row1 = self.tk.Frame(form_frame, bg="#f8fafc")
        row1.pack(fill="x", pady=4)
        self.tk.Label(row1, text="Select Tool:", width=14, anchor="w", bg="#f8fafc").pack(side="left")
        self.cfg_tool_var = self.tk.StringVar(master=self.root, value=list(self.tools.keys())[0])
        tool_combo = self.ttk.Combobox(row1, textvariable=self.cfg_tool_var, values=list(self.tools.keys()), state="readonly", width=20)
        tool_combo.pack(side="left", padx=4)

        row2 = self.tk.Frame(form_frame, bg="#f8fafc")
        row2.pack(fill="x", pady=4)
        self.tk.Label(row2, text="Binary Path:", width=14, anchor="w", bg="#f8fafc").pack(side="left")
        self.cfg_path_var = self.tk.StringVar(master=self.root)
        self.ttk.Entry(row2, textvariable=self.cfg_path_var, width=50).pack(side="left", padx=4)
        self.ttk.Button(row2, text="Browse...", command=self.on_browse_path).pack(side="left", padx=4)

        row3 = self.tk.Frame(form_frame, bg="#f8fafc")
        row3.pack(fill="x", pady=(6, 0))
        self.ttk.Button(row3, text="Apply Custom Path", command=self.on_save_custom_path).pack(side="left", padx=(116, 6))
        self.ttk.Button(row3, text="Reset to System Default", command=self.on_reset_custom_path).pack(side="left", padx=4)
        self.ttk.Button(row3, text="Validate Custom Paths", command=self.on_validate_config).pack(side="right")

        # Current overrides display
        list_frame = self.tk.LabelFrame(tab, text=" Active Custom Overrides & Environment Variables ", font=("Helvetica", 10, "bold"), bg="#f8fafc", padx=14, pady=10)
        list_frame.pack(fill="both", expand=True)

        self.cfg_text = self.tk.Text(list_frame, height=10, font=("Courier", 10), bg="#ffffff", relief="solid", bd=1)
        self.cfg_text.pack(fill="both", expand=True)
        self._refresh_config_text()

    def _build_statusbar(self):
        sb_frame = self.tk.Frame(self.root, bg="#0f172a", padx=20, pady=8)
        sb_frame.pack(fill="x")
        self.status_var = self.tk.StringVar(master=self.root, value="Ready. Initialized eSim Tool Manager GUI.")
        self.tk.Label(sb_frame, textvariable=self.status_var, font=("Helvetica", 9), fg="#94a3b8", bg="#0f172a").pack(side="left")

    def _refresh_config_text(self):
        self.cfg_text.delete("1.0", "end")
        cfg = self.config_mgr.load()
        paths = cfg.get("custom_paths", {})
        envs = cfg.get("environment", {})

        self.cfg_text.insert("end", "[CUSTOM EXECUTABLE OVERRIDES]\n")
        if not paths:
            self.cfg_text.insert("end", "  (No custom paths configured. Tools use standard PATH & fallback discovery)\n")
        else:
            for k, v in paths.items():
                self.cfg_text.insert("end", f"  {k:14} -> {v}\n")

        self.cfg_text.insert("end", "\n[CUSTOM ENVIRONMENT VARIABLES]\n")
        if not envs:
            self.cfg_text.insert("end", "  (No custom environment variables defined)\n")
        else:
            for k, v in envs.items():
                self.cfg_text.insert("end", f"  {k:14} = {v}\n")

    def on_scan_tools(self):
        self.status_var.set("Scanning system tools...")
        self.root.update_idletasks()

        for item in self.tool_tree.get_children():
            self.tool_tree.delete(item)

        custom_paths = self.config_mgr.get_custom_paths()
        env = self.config_mgr.get_environment()

        found_count = 0
        missing_count = 0

        for key, tool in self.tools.items():
            res = inspect_tool(tool, custom_path=custom_paths.get(key), env=env)
            self._cached_results[key] = res

            if res.status == ToolStatus.INSTALLED:
                found_count += 1
                status_str = "● INSTALLED"
                tag = "installed"
                ver_str = res.version or "Unknown"
                path_str = res.executable_path or ""
            elif res.status == ToolStatus.NOT_FOUND:
                missing_count += 1
                status_str = "○ MISSING"
                tag = "missing"
                ver_str = "-"
                path_str = "Executable not found on search paths"
            else:
                missing_count += 1
                status_str = "⚠️ CHECK FAILED"
                tag = "missing"
                ver_str = "Error"
                path_str = res.detail or "Version probe failed"

            cand_str = self._cached_updates.get(key, "-")

            self.tool_tree.insert(
                "",
                "end",
                iid=key,
                values=(key, tool.name, tool.category, status_str, ver_str, cand_str, path_str),
                tags=(tag,),
            )

        self.card_vars["total"].set(str(len(self.tools)))
        self.card_vars["found"].set(str(found_count))
        self.card_vars["missing"].set(str(missing_count))
        self.status_var.set(f"Scan complete. {found_count} tools installed, {missing_count} missing.")

        # Update dependencies automatically
        self.on_check_deps()

    def on_check_deps(self):
        for item in self.deps_tree.get_children():
            self.deps_tree.delete(item)

        custom_paths = self.config_mgr.get_custom_paths()
        env = self.config_mgr.get_environment()
        inspector = lambda t: inspect_tool(t, custom_path=custom_paths.get(t.key), env=env)
        validator = DependencyValidator(self.tools, inspector=inspector)
        report = validator.validate_all()

        for check in report.checks:
            tag = {
                DependencyStatus.SATISFIED: "satisfied",
                DependencyStatus.MISSING: "missing",
                DependencyStatus.VERSION_MISMATCH: "mismatch",
                DependencyStatus.CIRCULAR: "circular",
            }.get(check.status, "missing")

            status_display = {
                DependencyStatus.SATISFIED: "✓ SATISFIED",
                DependencyStatus.MISSING: "✗ MISSING",
                DependencyStatus.VERSION_MISMATCH: "≠ MISMATCH",
                DependencyStatus.CIRCULAR: "⟳ CYCLIC",
            }.get(check.status, check.status.value)

            tool_name = self.tools[check.tool_key].name if check.tool_key in self.tools else check.tool_key
            req_name = self.tools[check.dependency_key].name if check.dependency_key in self.tools else check.dependency_key

            self.deps_tree.insert(
                "",
                "end",
                values=(
                    tool_name,
                    req_name,
                    check.required_version or "Any",
                    check.detected_version or "-",
                    status_display,
                    check.detail or "",
                ),
                tags=(tag,),
            )

    def on_check_updates(self):
        self.status_var.set("Checking upstream repositories for updates...")
        self.root.update_idletasks()

        custom_paths = self.config_mgr.get_custom_paths()
        env = self.config_mgr.get_environment()
        inspector = lambda t: inspect_tool(t, custom_path=custom_paths.get(t.key), env=env)
        updater = ToolUpdater(self.tools, inspector=inspector)

        report = updater.check_all_updates()
        avail_count = 0

        for c in report.checks:
            cand = c.candidate_version or "-"
            self._cached_updates[c.tool_key] = cand
            if c.status == ToolUpdateStatus.UPDATE_AVAILABLE:
                avail_count += 1

        self.card_vars["updates"].set(str(avail_count))
        self.status_var.set(f"Update check finished. {avail_count} update(s) available upstream.")
        self.on_scan_tools()

    def on_simulate_install(self):
        selected = self.tool_tree.selection()
        if not selected:
            self.messagebox.showinfo("Select Tool", "Please click on a tool in the table to simulate installation.")
            return

        tool_key = selected[0]
        tool = self.tools[tool_key]
        res = self.installer.install(tool_key, dry_run=True)

        if res.success and res.dry_run:
            cmd_str = " ".join(res.command) if res.command else ""
            msg = (
                f"Simulated Installation for {tool.name}:\n\n"
                f"Command: {cmd_str}\n\n"
                f"Status: Safe Simulation Succeeded (No host files modified)."
            )
            self.messagebox.showinfo("Dry-Run Simulation", msg)
        else:
            self.messagebox.showwarning("Installation Policy Warning", res.detail or "Simulation failed.")

    def on_simulate_upgrade(self):
        selected = self.tool_tree.selection()
        if not selected:
            self.messagebox.showinfo("Select Tool", "Please click on a tool in the table to simulate upgrade.")
            return

        tool_key = selected[0]
        tool = self.tools[tool_key]
        res = self.updater.update(tool_key, dry_run=True)

        if res.success and res.dry_run:
            cmd_str = " ".join(res.command) if res.command else ""
            msg = (
                f"Simulated Upgrade for {tool.name}:\n\n"
                f"Command: {cmd_str}\n\n"
                f"Status: Safe Simulation Succeeded."
            )
            self.messagebox.showinfo("Dry-Run Upgrade Simulation", msg)
        else:
            self.messagebox.showwarning("Upgrade Policy Warning", res.detail or "Simulation failed.")

    def on_browse_path(self):
        from tkinter import filedialog
        filename = filedialog.askopenfilename(title="Select Tool Executable")
        if filename:
            self.cfg_path_var.set(filename)

    def on_save_custom_path(self):
        tool_key = self.cfg_tool_var.get()
        path_str = self.cfg_path_var.get().strip()
        if not path_str:
            self.messagebox.showwarning("Input Required", "Please enter or browse to an executable path.")
            return

        self.config_mgr.set_custom_path(tool_key, path_str)
        self.messagebox.showinfo("Saved", f"Custom path override saved for '{tool_key}'.")
        self._refresh_config_text()
        self.on_scan_tools()

    def on_reset_custom_path(self):
        tool_key = self.cfg_tool_var.get()
        if self.config_mgr.remove_custom_path(tool_key):
            self.messagebox.showinfo("Reset", f"Removed custom path override for '{tool_key}'.")
            self.cfg_path_var.set("")
            self._refresh_config_text()
            self.on_scan_tools()
        else:
            self.messagebox.showinfo("Notice", f"No custom override was active for '{tool_key}'.")

    def on_validate_config(self):
        results = self.config_mgr.validate_configuration(self.tools)
        if not results:
            self.messagebox.showinfo("Configuration Audit", "No custom paths configured to audit.")
            return

        messages = []
        for r in results:
            tag = "✓ VALID" if r.status == ConfigValidationStatus.VALID else "✗ INVALID"
            messages.append(f"{tag}: {r.tool_key} -> {r.path}\n  {r.detail}")

        self.messagebox.showinfo("Configuration Audit Report", "\n\n".join(messages))


def launch_gui(tools: dict[str, ToolDefinition], config_mgr: ConfigManager) -> int:
    """Launch the eSim Tool Manager Desktop GUI application."""
    available, error_msg = is_gui_available()
    if not available:
        print(f"Error launching GUI: {error_msg}")
        print("Tip: Run CLI commands directly (e.g. 'esim-tools check', 'esim-tools deps').")
        return 1

    print("=" * 64)
    print("Launching eSim Toolchain Manager Desktop Dashboard...")
    print("• Desktop window is opening now.")
    print("• If the window is hidden, look behind your terminal or check your macOS Dock!")
    print("• Close the window or press Ctrl+C in terminal to exit.")
    print("=" * 64)

    import tkinter as tk
    root = tk.Tk()
    app = ESimToolManagerGUI(root, tools, config_mgr)
    root.mainloop()
    return 0

