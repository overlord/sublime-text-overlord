# -*- coding: utf-8 -*-
# ----------------------------------!---------------------------------------------
import sublime
import sublime_plugin
# ------------------------------
import subprocess
import textwrap
# ----------------------------------!---------------------------------------------
IS_WINDOWS = sublime.platform() == "windows"
# --
if IS_WINDOWS:
	import ctypes
	user32 = ctypes.WinDLL('user32', use_last_error=True)
	user32.GetWindowLongPtrW.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]
	user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
	# --
	def is_window_topmost(hwnd):
		GWL_EXSTYLE = -20
		WS_EX_TOPMOST = 0x00000008
		if not hwnd:
			return False
		ex_style = user32.GetWindowLongPtrW(ctypes.wintypes.HWND(hwnd), GWL_EXSTYLE)
		return bool(ex_style & WS_EX_TOPMOST)
# ------------------------------
PS_SET_TOPMOST_TEMPLATE = textwrap.dedent("""\
	$code = @"
	using System;
	using System.Runtime.InteropServices;
	public class Win32 {
		[DllImport("user32.dll")]
		public static extern bool SetWindowPos(
			IntPtr hWnd,
			IntPtr hWndInsertAfter,
			int X, int Y, int cx, int cy,
			uint uFlags
		);
	}
	"@
	Add-Type -TypeDefinition $code
	[Win32]::SetWindowPos([IntPtr]%(hwnd)s, [IntPtr](%(insert_after)s), 0, 0, 0, 0, 0x0013) | Out-Null
""")

# ----------------------------------!---------------------------------------------
class overlord_toggle_always_on_top(sublime_plugin.WindowCommand):
	def description(self):
		return "Always on Top"

	def is_visible(self):
		return IS_WINDOWS

	def is_enabled(self):
		return IS_WINDOWS

	def is_checked(self):
		return is_window_topmost(self.window.hwnd())

	def run(self):
		hwnd = self.window.hwnd()
		if not hwnd:
			return

		# Читаем актуальное состояние мгновенно в Python, без лишнего C#-кода в PowerShell
		target_state = not is_window_topmost(hwnd)
		ps_script = PS_SET_TOPMOST_TEMPLATE % {
			"hwnd": hwnd,
			"insert_after": -1 if target_state else -2
		}
		sublime.set_timeout_async(lambda: self._run_ps(ps_script, target_state), 0)

	def _run_ps(self, script, target_state):
		startupinfo = subprocess.STARTUPINFO()
		startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

		subprocess.run(
			["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
			capture_output=True,
			text=True,
			startupinfo=startupinfo
		)

		status = "ON" if target_state else "OFF";
		sublime.status_message(f"Always on Top: {status}")
